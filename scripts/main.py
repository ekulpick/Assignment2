# Trim and Clean with FastQC and Cutadapt
#import necessary modules
import shutil
import subprocess
import sys
from pathlib import Path
# Define input files and output directory --> check config.py for input files and output directory
from config import (
    SEQUENCING_MODE,
    RAW_FASTQ,
    BARCODES,
    DEMUX_DIR,
    DEMUX_QC_DIR,
    RAW_DIR,
    TRIMMED_DIR,
    LOG_DIR,
    R1_SUFFIX,
    R2_SUFFIX,
    THREADS,
    PHRED_INPUT,
    ADAPTER,
    ADAPTER_R1,
    ADAPTER_R2,
    QUAL_TRIM,
    MIN_LENGTH,
    MAPQ_MIN,
    BASEQ_MIN,
    PLATFORM,
    MIN_QUAL,
    MIN_DP,
    MAX_MISSING,
    MIN_MAF,
    PROJ
)
# Check if dependencies are installed, prompt user to install if needed
def check_tools_installed():
    """Stop early, with a clear message, if a required program is missing."""
    for tool in ("fastqc",
                 "cutadapt",
                 "sabre"):
        if shutil.which(tool) is None:
            sys.exit(
                f"ERROR: '{tool}' not found. Is the conda environment with it activated?"
                )
        else:
            print(f"Found {tool} at {shutil.which(tool)}")


# Run fastqc on input files

def run_command(cmd, log_path, cwd=None):
    """Run one external program and save everything it prints to a log file."""
    print("Running:", " ".join(cmd))
    with open(log_path, "w") as log:
        try:
            subprocess.run(
                cmd,
                check=True,
                stdout=log,
                stderr=subprocess.STDOUT,
                cwd=cwd)
        except subprocess.CalledProcessError:
            sys.exit(f"ERROR: {cmd[0]} failed. Details are in {log_path}")

# Run fastqc and ave the output to the specified directory --> check config.py for output directory
def run_fastqc(fastq_files, out_dir, log_name):
    """Run FastQC on a list of FASTQ files; reports are written to out_dir."""
    cmd = ["fastqc", "-o", str(out_dir), "-t", str(THREADS)]
    cmd += [str(f) for f in fastq_files]
    run_command(cmd, LOG_DIR / log_name)

#Find reads or read pairs in the RAW_DIR and return a list
def find_reads():
    """Identify input FASTQ files based on sequencing mode."""

    if SEQUENCING_MODE == "iontorrent":
        if not RAW_FASTQ.exists():
            sys.exit(f"ERROR: Input FASTQ not found: {RAW_FASTQ}")
        if not BARCODES.exists():
            sys.exit(f"ERROR: Barcode file not found: {BARCODES}")
        print("Pooled Ion Torrent FASTQ detected.")
        return {
            "mode": "iontorrent",
            "fastq": RAW_FASTQ,
            "barcodes": BARCODES
        }

    elif SEQUENCING_MODE == "paired":
        pairs = []
        for r1 in sorted(RAW_DIR.glob(f"*{R1_SUFFIX}")):
            sample = r1.name.removesuffix(R1_SUFFIX)
            r2 = RAW_DIR / f"{sample}{R2_SUFFIX}"
            if not r2.exists():
                sys.exit(
                    f"ERROR: Missing R2 partner for {r1.name}"
                )
            pairs.append((sample, r1, r2))

        if not pairs:
            sys.exit(f"ERROR: No paired-end reads found in {RAW_DIR}")
        print(f"Found {len(pairs)} paired-end samples.")
        return {
            "mode": "paired",
            "pairs": pairs
        }

    elif SEQUENCING_MODE == "single":
        reads = sorted(
            f for f in RAW_DIR.iterdir()
            if f.is_file()
            and f.name.endswith((".fastq.gz",
                                 ".fq.gz",
                                 ".fastq",
                                 ".fq"))
        )
        if not reads:
            sys.exit(f"ERROR: No single-end FASTQ files found in {RAW_DIR}")
        print(f"Found {len(reads)} single-end FASTQ files.")
        return {
            "mode": "single",
            "reads": reads
        }
    else:
        sys.exit(
            f"ERROR: Unknown sequencing mode: {SEQUENCING_MODE}"
        )
def run_demultiplex(fastq, barcodes, out_dir):
    """Demultiplex a pooled FASTQ file using SABRE."""

    # Build the SABRE command
    cmd = [
        "sabre",
        "se",
        "-f", str(fastq.resolve()),
        "-b", str(barcodes.resolve()),
        "-u", "unknown.fq"
    ]

    # Execute SABRE inside the demultiplexing directory
    run_command(
        cmd,
        LOG_DIR / "demultiplex.log",
        cwd=out_dir
    )

    # Identify the sample FASTQ files from the barcode mapping
    sample_fastqs = []
    with open(barcodes) as f:
        for line in f:
            barcode, filename = line.split()
            sample_fastqs.append(out_dir / filename)

    # Verify that the expected files exist
    missing = [f for f in sample_fastqs if not f.exists()]
    if missing:
        sys.exit(f"ERROR: Missing demultiplexed files: {missing}")
    unknown = out_dir / "unknown.fq"
    if not unknown.exists():
        sys.exit(f"ERROR: Unknown reads file not created: {unknown}")
    print(f"Demultiplexing complete: {len(sample_fastqs)} samples.")

    return sample_fastqs

def run_cutadapt(fastq, out_dir, adapter):
    """Trim adapters and low-quality bases from one FASTQ file."""

    # Create the output filename
    output_fastq = out_dir / f"{fastq.stem}_trimmed.fq"

    # Build the Cutadapt command
    cmd = [
        "cutadapt",

        # Interpret input quality scores as Phred+64
        "--quality-base", str(PHRED_INPUT),

        # Remove the 3' adapter
        "-a", adapter,

        # Trim low-quality 3' bases
        "-q", str(QUAL_TRIM),

        # Discard reads shorter than the minimum length
        "-m", str(MIN_LENGTH),

        # Specify output file
        "-o", str(output_fastq),

        # Specify input file
        str(fastq)
    ]

    # Create a separate log for each sample
    log_name = f"cutadapt_{fastq.stem}.log"

    run_command(
        cmd,
        LOG_DIR / log_name
    )

    # Verify that the output file was created
    if not output_fastq.exists():
        sys.exit(f"ERROR: Cutadapt output not found: {output_fastq}")

    print(f"Trimming complete: {fastq.name}")

    return output_fastq

# Main function to run the workflow
def main():
    check_tools_installed()
 
    for folder in (RAW_DIR,
                   DEMUX_DIR,
                   DEMUX_QC_DIR,
                   TRIMMED_DIR,
                   LOG_DIR
                   ):
        folder.mkdir(parents=True, exist_ok=True)

    inputs = find_reads()
   
    # Step 1: FastQC on the raw reads
    if inputs["mode"] == "iontorrent":

        # Demultiplex pooled reads into individual samples
        demux_fastqs = run_demultiplex(
            inputs["fastq"],
            inputs["barcodes"],
            DEMUX_DIR
        )

        # FastQC on individual samples
        run_fastqc(
            demux_fastqs,
            DEMUX_QC_DIR,
            "fastqc_demux.log"
        )
        for fastq in demux_fastqs:
                    run_cutadapt(fastq, TRIMMED_DIR, ADAPTER)

    elif inputs["mode"] == "paired":
        run_fastqc(
            [r1 for _, r1, _ in inputs["pairs"]],
            RAW_DIR,
            "fastqc_raw_R1.log"
        )

        run_fastqc(
            [r2 for _, _, r2 in inputs["pairs"]],
            RAW_DIR,
            "fastqc_raw_R2.log"
        )
        # Step 2: Cutadapt
        for sample, r1, r2 in inputs["pairs"]:

            run_cutadapt(r1, TRIMMED_DIR, ADAPTER_R1)
            run_cutadapt(r2, TRIMMED_DIR, ADAPTER_R2)

    elif inputs["mode"] == "single":
        run_fastqc(inputs["reads"], RAW_DIR, "fastqc_raw.log")
         # Step 2: Cutadapt
        for fastq in inputs["reads"]:
            run_cutadapt(fastq, TRIMMED_DIR, ADAPTER)
# Generate a summary report of the fastqc results
# Check for any errors or warnings in the fastqc output and notify the user
# Check cutadapt is installed, prompt user to install if needed 
# Check parameters for trimming and cleaning, prompt user for confirmation
# Run trimming and cleaning using the specified parameters
# Trim adapters and low-quality bases from each sample
# Save the trimmed and cleaned files to the specified output directory
# Generate a summary report of the trimming and cleaning results
# Check for any errors or warnings in the trimming and cleaning output and notify the user

if __name__ == "__main__":
    main()