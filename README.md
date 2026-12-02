# Assignment2
This repo will contain all the files for BVG7003 assignment 2
The script, README.md, example input/output
files, and a log file

Purpose and functionality of the pipeline
- Input/output file formats
- Dependencies and installation steps
- How to run the pipeline
- Log file details and troubleshooting guidance

The pipeline should work with any FASTQ dataset that conforms to the
expected format, as long as the correct inputs are provided.

The script will:
1. Quality Control (QC): Use tools like FastQC to evaluate the quality of raw FASTQ files
(e.g., check read quality, GC content, and overrepresented sequences).
2. Trimming and Filtering: Use tools like Cutadapt or equivalent to remove adapter
sequences, trim low-quality bases, and filter out poor-quality reads.
3. Alignment: Use an aligner such as BWA to map reads to the reference genome,
generating a SAM or BAM file.
4. Post-processing: Use SAMtools to sort, index, and clean the BAM files. Remove
duplicates if necessary.
5. Variant Calling: Use BCFtools or a similar tool to call SNPs and indels, producing a
VCF file.
6. Optional Annotation (Bonus): Annotate variants with tools like SnpEff to add
functional insights.

Requirements:
Reproducibility: Use relative file paths to allow users to clone the repository and
run the tool without modifications.
a. Example: Instead of /home/user/project/data/input.fastq, use
data/input.fastq.
b. DO NOT hardcode test dataset-specific features (e.g., sample names, fixed file
structures).

Deliverables:
a. Pipeline Script: A single script that automates all steps from raw reads to
VCF generation.
b. VCF File: Output file generated using the provided test dataset.
c. GitHub Repository: Includes the script, README.md, example input/output
files, and a log file.
d. Wiki File: Documents each step of the pipeline with clear descriptions of
actions, errors, or warnings to facilitate troubleshooting.

Documentation:
a. This means a README.md which includes the following:
- Purpose and functionality of the pipeline
- Input/output file formats
- Dependencies and installation steps
- How to run the pipeline
- Log file details and troubleshooting guidance

Annotation:
a. Scripts must include comments explaining each step and its purpose in the
pipeline.

Flexibility:
a. The pipeline should work with any FASTQ dataset that conforms to the
expected format, as long as the correct inputs are provided.

# The Tool

File structure:
Assignment2/
├── data/
├── refgenome/
├── scripts/
├── .gitattributes
├── .gitignore
├── README.md
├── config.py
└── main.py

Dependencies:
Python, sabre, fastqc, cutadapt, bwa, samtools, snpeff

If in a fresh envirnoment:
install git, install git-lfs if downloading reference genome. If not, git will download placeholder refgenome files. Replace with your own or use git lfs pull.


Run these commands to recreate the env
```
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh -b -p $HOME/miniconda3
$HOME/miniconda3/bin/conda init bash
```
Restart shell
```
conda create -n gbs-pipeline -c conda-forge -c bioconda python=3.12 fastqc cutadapt sabre bwa samtools bcftools snpEff
conda config --add channels conda-forge
conda config --add channels bioconda
conda config --set channel_priority strict
conda activate gbs-pipeline
fastqc --version
cutadapt --version
sabre
bwa 2>&1 | head -n 3
samtools --version | head -n 1
bcftools --version | head -n 1
python --version
conda activate gbs-pipeline
```
Navigate to wherever you put the Assignment2 repo i.e. ~/Assignment2, then the script can be run using
```
python3 scripts/main.py
```
