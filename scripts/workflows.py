
import sys
from pathlib import Path
from scripts.inputs import find_reads
from scripts.demux import run_demultiplex
from scripts.qc import run_fastqc
from scripts.trim import run_cutadapt, run_cutadapt_paired
from config import (
    DEMUX_DIR,
    DEMUX_QC_DIR,
    RAW_DIR,
    TRIM_DIR,
    ADAPTER,
    ADAPTER_R1,
    ADAPTER_R2,
)

def trim_all(fastqs, adapter):
    """Trim every FASTQ in the list and return paths to trimmed files."""
    trimmed_fastqs = []
    for fastq in fastqs:
        trimmed_fastq = run_cutadapt(fastq, TRIM_DIR, adapter)
        trimmed_fastqs.append(trimmed_fastq)
    return trimmed_fastqs


#Functions for each sequencing mode: iontorrent, paired-end, and single-end.
def run_iontorrents(inputs):
    """Run the Ion Torrent workflow."""

    # Step 1: Demultiplex pooled reads into individual samples
    demux_fastqs = run_demultiplex(
        inputs["fastq"],
        inputs["barcodes"],
        DEMUX_DIR
    )

    # Step 2: FastQC on individual samples
    run_fastqc(
        demux_fastqs,
        DEMUX_QC_DIR,
        "fastqc_demux.log"
    )

    # Step 3: Cutadapt on each demultiplexed sample
    return trim_all(demux_fastqs, ADAPTER)

def run_paired_end(inputs):
    """Run the paired-end workflow."""

    # Do we need to run FastQC and Cutadapt? Check if trimmed files already exist.
    
    if all((TRIM_DIR / f"{Path(r1).stem}_trimmed.fq").exists() and (TRIM_DIR / f"{Path(r2).stem}_trimmed.fq").exists() for _, r1, r2 in inputs["pairs"]):
        print(f"Skipping Cutadapt for paired-end reads: trimmed files already exist.")
        return [(TRIM_DIR / f"{Path(r1).stem}_trimmed.fq", TRIM_DIR / f"{Path(r2).stem}_trimmed.fq") for _, r1, r2 in inputs["pairs"]]
    
    # Step 1: FastQC on raw reads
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

    # Step 2: Cutadapt on each pair of reads
    trimmed_pairs = []
    for sample, r1, r2 in inputs["pairs"]:
       res = run_cutadapt_paired(r1, r2, TRIM_DIR, ADAPTER_R1, ADAPTER_R2)
       trimmed_pairs.append(res)
    return trimmed_pairs

def run_single_end(inputs):
    """Run the single-end workflow."""

    # Do we need to run FastQC and Cutadapt? Check if trimmed files already exist.
    trimmed_fastqs = []
    if all((TRIM_DIR / f"{Path(fastq).stem}_trimmed.fq").exists() for fastq in inputs["reads"]):
        print(f"Skipping Cutadapt for single-end reads: trimmed files already exist.")
        return [TRIM_DIR / f"{Path(fastq).stem}_trimmed.fq" for fastq in inputs["reads"]]
    
    # Step 1: FastQC on raw reads
    run_fastqc(inputs["reads"], RAW_DIR, "fastqc_raw.log")

    # Step 2: Cutadapt on each read
    trimmed_fastqs = trim_all(inputs["reads"], ADAPTER)
    return trimmed_fastqs

def qc_trim():
    """Select and execute the appropriate sequencing workflow."""
    inputs = find_reads()
        # run the appropriate workflow based on the sequencing mode
        #demultiplexes, runs fastqc, then trims adapters and low-quality bases from reads. 
    if inputs["mode"] == "iontorrent":
       return {"mode": "single", "files": run_iontorrents(inputs)}
    #Runs fastqc on R1 and R2 reads, then trims adapters and low-quality bases from each pair of reads.
    elif inputs["mode"] == "paired":
       return {"mode": "paired", "files": run_paired_end(inputs)}
    #Runs fastqc on single-end reads, then trims adapters and low-quality bases from each read.
    elif inputs["mode"] == "single":
       return {"mode": "single", "files": run_single_end(inputs)}
    else:
        sys.exit(f"ERROR: Unknown sequencing mode: {inputs['mode']}")

