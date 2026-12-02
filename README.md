# Assignment2
This repo contain all the files for BVG7003 Assignment 2
The script, README.md, example input/output
files, and a log file
# The Tool
The purpose of this script is to process raw fastq files into an aligned indexed .vcf file for genomics workflows.
## File Structure
```text
Assignment2/
├── data/           # raw FASTQ and barcodes files
├── refgenome/      # contains default genome, replace if desired
├── scripts/        # pipeline modules (QC, trimming, alignment, ...)
├── README.md       # project documentation
├── config.py       # set your preferences here
└── main.py         # runs the pipeline
```

## Required inputs
data - fastq files in .fastq, .fq, or .fq.gz format
       barcodes in .txt format. Each barcode should be paired with an output filename on one line separated by a space i.e.
    CTGACCGAACGAT FC20150701_1_BC09.fq
    barcode       filename

reference genome: either pre-indexed or just the .fa
    This repo contains a pre-indexed genome, but the large file needs to be handled with git lfs.

## Outputs
Automatically created in the "Results" directory
```text
01_ demux - Demultiplexed .fq files
02_trimmed - Trimmed .fq files with adapters and barcodes removed
03_bam - .bam and .bam.bai mapped files
04_vcf - .vcf files, filtered_variants.vcf has been filtered and indexed
```
## Dependencies:
Python, sabre, fastqc, cutadapt, bwa, samtools, snpeff

#### If not a fresh environment, just make sure dependencies are installed in PATH somewhere.

Navigate to wherever you put the Assignment2 repo i.e. ~/Assignment2, then the script can be run using
```
python3 scripts/main.py
```
Running main.py will...
1. check if the required tools are installed and available
2. make directories if needed
3. determine sequencing mode of input data
4. trim appropriate adapters and barcodes
5. run trimmed sequences through fastqc and output .html and .zip reports
6. check if reference genome is indexed and index it if needed
7. aligns, sorts, and indexes sequences to reference genome using bwa and samtools
8. converts .bam to .vcf bcftools mpileup
9. calls variants using bcftools call
10. filters variants using bcftools view
11. outputs a compressed filtered_variants.vcf and filtered_variants.vcf.gz.csi

The pipeline should work with any FASTQ dataset that conforms to the
expected format, as long as the correct inputs are provided.
