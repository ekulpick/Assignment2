#!/usr/bin/env python3
"""Run a configurable FASTQ-to-VCF variant-calling workflow."""

import argparse
import gzip
import logging
import shutil
import subprocess
import sys
from pathlib import Path


LOG = logging.getLogger("pipeline")


def run(command, *, stdout=None, stderr=None):
	"""Run a command, logging it and reporting useful failures."""
	LOG.info("Running: %s", " ".join(map(str, command)))
	try:
		subprocess.run(command, check=True, stdout=stdout, stderr=stderr)
	except subprocess.CalledProcessError as exc:
		raise RuntimeError(f"Command failed with exit status {exc.returncode}: {command[0]}") from exc


def require_tools(names):
	"""Check external dependencies before starting a potentially long run."""
	missing = [name for name in names if shutil.which(name) is None]
	if missing:
		raise RuntimeError("Missing required executable(s): " + ", ".join(missing))


def sample_name(path):
	"""Derive a default sample label without assuming a dataset-specific name."""
	name = Path(path).name
	for suffix in (".fastq.gz", ".fq.gz", ".fastq", ".fq"):
		if name.lower().endswith(suffix):
			return name[: -len(suffix)]
	return Path(name).stem


def validate_fastq(path):
	"""Check that the input exists and begins with a valid FASTQ record."""
	source = Path(path)
	if not source.is_file():
		raise ValueError(f"FASTQ file does not exist: {source}")
	opener = gzip.open if source.name.lower().endswith(".gz") else open
	try:
		with opener(source, "rt") as handle:
			lines = [handle.readline().rstrip("\r\n") for _ in range(4)]
	except (OSError, EOFError) as exc:
		raise ValueError(f"Cannot read FASTQ file {source}: {exc}") from exc
	if len(lines) != 4 or not lines[0].startswith("@") or not lines[2].startswith("+"):
		raise ValueError(f"Input does not appear to be a valid four-line FASTQ: {source}")
	if len(lines[1]) != len(lines[3]):
		raise ValueError(f"Sequence and quality lengths differ in first FASTQ record: {source}")


def run_pipeline(args):
	"""Execute QC, trimming, alignment, BAM processing, and variant calling."""
	read1 = Path(args.read1)
	read2 = Path(args.read2) if args.read2 else None
	reference = Path(args.reference)
	if not reference.is_file():
		raise ValueError(f"Reference FASTA does not exist: {reference}")
	validate_fastq(read1)
	if read2:
		validate_fastq(read2)

	tools = ["fastqc", "cutadapt", "bwa", "samtools", "bcftools"]
	if args.snpeff_db:
		tools.append("snpEff")
	require_tools(tools)

	out = Path(args.output_dir)
	qc_dir, trimmed_dir, align_dir, variant_dir = (out / n for n in ("qc", "trimmed", "alignment", "variants"))
	for directory in (qc_dir, trimmed_dir, align_dir, variant_dir):
		directory.mkdir(parents=True, exist_ok=True)

	label = args.sample or sample_name(read1)
	if not label or Path(label).name != label:
		raise ValueError("Sample label must be a non-empty filename component")

	# Evaluate raw reads so quality, GC, and overrepresented-sequence reports are retained.
	raw_reads = [str(read1)] + ([str(read2)] if read2 else [])
	run(["fastqc", "--threads", str(args.threads), "--outdir", str(qc_dir), *raw_reads])

	# Cutadapt removes optional adapters, trims low-quality ends, and filters short reads.
	trimmed1 = trimmed_dir / f"{label}_R1.trimmed.fastq.gz"
	cutadapt = ["cutadapt", "--quality-cutoff", str(args.min_quality), "--minimum-length", str(args.min_length)]
	if args.adapter:
		cutadapt.extend(["-a", args.adapter])
	if read2:
		trimmed2 = trimmed_dir / f"{label}_R2.trimmed.fastq.gz"
		if args.adapter2:
			cutadapt.extend(["-A", args.adapter2])
		cutadapt.extend(["--paired-output", str(trimmed2), "--output", str(trimmed1), str(read1), str(read2)])
	else:
		trimmed2 = None
		if args.adapter2:
			LOG.warning("--adapter2 is ignored for single-end input")
		cutadapt.extend(["--output", str(trimmed1), str(read1)])
	run(cutadapt)

	# QC of trimmed reads makes trimming outcomes easy to inspect alongside raw-read QC.
	trimmed_qc_dir = qc_dir / "trimmed"
	trimmed_qc_dir.mkdir(exist_ok=True)
	trimmed_reads = [str(trimmed1)] + ([str(trimmed2)] if trimmed2 else [])
	run(["fastqc", "--threads", str(args.threads), "--outdir", str(trimmed_qc_dir), *trimmed_reads])

	# Build reference indexes when absent; the index files are kept beside the supplied FASTA.
	if not Path(str(reference) + ".bwt").exists():
		run(["bwa", "index", str(reference)])
	if not Path(str(reference) + ".fai").exists():
		run(["samtools", "faidx", str(reference)])

	# Align reads and convert the SAM stream directly to a coordinate-sorted BAM.
	sorted_bam = align_dir / f"{label}.sorted.bam"
	bwa_command = ["bwa", "mem", "-t", str(args.threads), str(reference), str(trimmed1)]
	if trimmed2:
		bwa_command.append(str(trimmed2))
	samtools_command = ["samtools", "sort", "-@", str(args.threads), "-o", str(sorted_bam), "-"]
	LOG.info("Running alignment and coordinate sorting")
	with (align_dir / f"{label}.bwa.log").open("w") as bwa_log:
		bwa = subprocess.Popen(bwa_command, stdout=subprocess.PIPE, stderr=bwa_log)
		try:
			sort = subprocess.run(samtools_command, stdin=bwa.stdout, check=True)
		except subprocess.CalledProcessError as exc:
			bwa.terminate()
			bwa.wait()
			raise RuntimeError(f"samtools sort failed with exit status {exc.returncode}") from exc
		finally:
			if bwa.stdout:
				bwa.stdout.close()
		if bwa.wait() != 0:
			raise RuntimeError("bwa mem failed; see the alignment log")

	# Optional duplicate marking uses the required name-sort/fixmate/coordinate-sort sequence.
	final_bam = sorted_bam
	if args.deduplicate:
		name_bam = align_dir / f"{label}.name-sorted.bam"
		fixmate_bam = align_dir / f"{label}.fixmate.bam"
		coordinate_bam = align_dir / f"{label}.coordinate-sorted.bam"
		final_bam = align_dir / f"{label}.deduplicated.bam"
		run(["samtools", "sort", "-n", "-@", str(args.threads), "-o", str(name_bam), str(sorted_bam)])
		run(["samtools", "fixmate", "-m", str(name_bam), str(fixmate_bam)])
		run(["samtools", "sort", "-@", str(args.threads), "-o", str(coordinate_bam), str(fixmate_bam)])
		run(["samtools", "markdup", "-r", "-@", str(args.threads), str(coordinate_bam), str(final_bam)])
	run(["samtools", "index", "-@", str(args.threads), str(final_bam)])

	# Call SNPs and indels from the processed BAM and create a compressed, indexed VCF.
	vcf = variant_dir / f"{label}.vcf.gz"
	mpileup_command = ["bcftools", "mpileup", "-f", str(reference), "-Ou", str(final_bam)]
	call_command = ["bcftools", "call", "-mv", "-Oz", "-o", str(vcf)]
	LOG.info("Running variant calling")
	with (variant_dir / f"{label}.bcftools.log").open("w") as bcftools_log:
		mpileup = subprocess.Popen(mpileup_command, stdout=subprocess.PIPE, stderr=bcftools_log)
		try:
			caller = subprocess.run(call_command, stdin=mpileup.stdout, check=True, stderr=bcftools_log)
		except subprocess.CalledProcessError as exc:
			mpileup.terminate()
			mpileup.wait()
			raise RuntimeError(f"bcftools call failed with exit status {exc.returncode}") from exc
		finally:
			if mpileup.stdout:
				mpileup.stdout.close()
		if mpileup.wait() != 0:
			raise RuntimeError("bcftools mpileup failed; see the variant-calling log")
	run(["bcftools", "index", "--force", str(vcf)])

	# SnpEff annotation is optional and requires a locally available SnpEff database.
	if args.snpeff_db:
		plain_vcf = variant_dir / f"{label}.annotated.vcf"
		annotated_vcf = variant_dir / f"{label}.annotated.vcf.gz"
		with plain_vcf.open("w") as annotation_output:
			run(["snpEff", args.snpeff_db, str(vcf)], stdout=annotation_output)
		run(["bcftools", "view", "-Oz", "-o", str(annotated_vcf), str(plain_vcf)])
		run(["bcftools", "index", "--force", str(annotated_vcf)])
		LOG.info("Annotated VCF: %s", annotated_vcf)

	LOG.info("Pipeline completed successfully. VCF: %s", vcf)


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--read1", required=True, help="Input FASTQ (plain or gzip-compressed)")
	parser.add_argument("--read2", help="Optional mate FASTQ for paired-end data")
	parser.add_argument("--reference", required=True, help="Reference genome FASTA")
	parser.add_argument("--output-dir", default="results", help="Output directory (default: results)")
	parser.add_argument("--sample", help="Output label; defaults to a name derived from --read1")
	parser.add_argument("--threads", type=int, default=1, help="Threads for supported tools (default: 1)")
	parser.add_argument("--min-quality", type=int, default=20, help="Cutadapt end-trimming quality (default: 20)")
	parser.add_argument("--min-length", type=int, default=20, help="Discard reads shorter than this (default: 20)")
	parser.add_argument("--adapter", help="3-prime adapter sequence for read 1")
	parser.add_argument("--adapter2", help="3-prime adapter sequence for read 2")
	parser.add_argument("--deduplicate", action="store_true", help="Remove duplicate reads with samtools markdup")
	parser.add_argument("--snpeff-db", help="Optional installed SnpEff database name for VCF annotation")
	parser.add_argument("--log", default="pipeline.log", help="Log file path (default: pipeline.log)")
	args = parser.parse_args()

	if args.threads < 1:
		parser.error("--threads must be at least 1")
	if args.min_quality < 0 or args.min_length < 1:
		parser.error("--min-quality must be non-negative and --min-length must be at least 1")
	if args.adapter2 and not args.read2:
		parser.error("--adapter2 requires --read2")

	logging.basicConfig(
		level=logging.INFO,
		format="%(asctime)s %(levelname)s: %(message)s",
		handlers=[logging.FileHandler(args.log), logging.StreamHandler(sys.stderr)],
	)
	try:
		run_pipeline(args)
	except (RuntimeError, ValueError, OSError) as exc:
		LOG.error("Pipeline stopped: %s", exc)
		return 1
	return 0


if __name__ == "__main__":
	sys.exit(main())
