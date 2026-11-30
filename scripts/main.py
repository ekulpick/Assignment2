#import necessary modules

import sys
from utils import (run_command, check_tools_installed)
from demux import (find_reads, run_demultiplex)
from qc import run_fastqc
from trim import run_cutadapt
from config import (
    OUT_DIR,
    DEMUX_DIR,
    DEMUX_QC_DIR,
    RAW_DIR,
    TRIMMED_DIR,
    LOG_DIR,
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

# Main function to run the workflow
def main():
    check_tools_installed()
 
    for folder in (OUT_DIR,
                   RAW_DIR,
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
        for r1, r2 in inputs["pairs"]:

            run_cutadapt(r1, TRIMMED_DIR, ADAPTER_R1)
            run_cutadapt(r2, TRIMMED_DIR, ADAPTER_R2)

    elif inputs["mode"] == "single":
        run_fastqc(inputs["reads"], RAW_DIR, "fastqc_raw.log")
         # Step 2: Cutadapt
        for fastq in inputs["reads"]:
            run_cutadapt(fastq, TRIMMED_DIR, ADAPTER)

# Align sequences using BWA

# Sort and index BAM files using SAMtools, clean up intermediate files and delete duplicates if necessary

# Use BCFtools to call variants and filter them based on quality, depth, and missing data thresholds

# Use SnpEff to annotate the filtered variants and generate a final VCF file with functional annotations

if __name__ == "__main__":
    main()