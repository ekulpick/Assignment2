
import sys
from inputs import find_reads
from demux import run_demultiplex
from qc import run_fastqc
from trim import run_cutadapt, run_cutadapt_paired
from config import (
    DEMUX_DIR,
    DEMUX_QC_DIR,
    RAW_DIR,
    TRIM_DIR,
    ADAPTER,
    ADAPTER_R1,
    ADAPTER_R2,
)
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
    for fastq in demux_fastqs:
        run_cutadapt(fastq, TRIM_DIR, ADAPTER)

def run_paired_end(inputs):
    """Run the paired-end workflow."""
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
    for sample, r1, r2 in inputs["pairs"]:
        run_cutadapt_paired(r1, r2, TRIM_DIR, ADAPTER_R1, ADAPTER_R2)

def run_single_end(inputs):
    """Run the single-end workflow."""
    # Step 1: FastQC on raw reads
    run_fastqc(inputs["reads"], RAW_DIR, "fastqc_raw.log")

    # Step 2: Cutadapt on each read
    for fastq in inputs["reads"]:
        run_cutadapt(fastq, TRIM_DIR, ADAPTER)

def qc_trim():
    """Select and execute the appropriate sequencing workflow."""
    inputs = find_reads()
        # run the appropriate workflow based on the sequencing mode
        #demultiplexes, runs fastqc, then trims adapters and low-quality bases from reads. 
    if inputs["mode"] == "iontorrent":
        run_iontorrents(inputs)
    #Runs fastqc on R1 and R2 reads, then trims adapters and low-quality bases from each pair of reads.
    elif inputs["mode"] == "paired":
        run_paired_end(inputs)
    #Runs fastqc on single-end reads, then trims adapters and low-quality bases from each read.
    elif inputs["mode"] == "single":
        run_single_end(inputs)
    else:
        sys.exit(f"ERROR: Unknown sequencing mode: {inputs['mode']}")
