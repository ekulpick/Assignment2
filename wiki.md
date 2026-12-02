# Wiki File

### Installing Dependencies:
I tested this in a fresh ubuntu container using wslc but it should just work wherever.

#### If in a fresh environment:
install git, install git-lfs if downloading reference genome. If not, git will download placeholder refgenome files. Replace with your own or use git lfs pull.


Run these commands to recreate the conda environment
```
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh -b -p $HOME/miniconda3
$HOME/miniconda3/bin/conda init bash
```
Restart shell
```
conda create -n gbs-pipeline -c conda-forge -c bioconda python=3.12 fastqc cutadapt sabre bwa samtools bcftools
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
Then you can run
```bash
python3 main.py
```
Make sure to be in the root folder for the project "Assignment2" unless you've changed the PROJ value in config and edited the run command accordingly
# Pipeline and potential errors
## Step 0 is check dependencies  
The script fails here if it can't detect the dependencies in PATH using shutil. Requires user to install dependencies in PATH before continuing.
## Step 2 is make directories as needed  
The script creates results/, results/fastqc_raw/, 01_demux/, 01_demux/fastqc_demux/, 02_trimmed/, 03_bam/, 04_vcf/, and logs/ if they don't already exist. Many steps will not repeat if the output files are present so deleting the whole results folder is an easy reset to rerun the pipeline from scratch.
## Step 3 is dependent on the source of your fastq files  
Ion Torrent: Checks that RAW_FASTQ (one pooled file) and BARCODES exist. Returns {mode, fastq, barcodes}.
Paired: Globs *_R1.fastq.gz in RAW_DIR, derives the sample name, and requires the matching _R2.fastq.gz. Returns (sample, r1, r2) tuples.
Single: Takes every .fastq.gz, .fq.gz, .fastq, or .fq file in RAW_DIR.  
Errors (all stop the run):
ERROR: Input FASTQ not found: <path>: wrong RAW_FASTQ path.
ERROR: Barcode file not found: <path>: wrong BARCODES path.
ERROR: Missing R2 partner for <file>: R1 and R2 names don't match, or R1_SUFFIX/R2_SUFFIX don't fit your file names.
ERROR: No paired-end reads found / No single-end FASTQ files found: the folder is empty or the suffixes are wrong.
ERROR: Unknown sequencing mode: a typo in SEQUENCING_MODE.
## Step 4 is QC and trimming
IONTORRENT requires demultiplexing.  
Inputs: The pooled FASTQ and the barcode file. Each line must have exactly two whitespace-separated columns: barcode output_filename  
Outputs: One file per name in the barcode file, plus unknown.fq for reads with no barcode match.  
The log is logs/demultiplex.log.  
Then FastQC runs and outputs <name>_fastqc.html and <name>_fastqc.zip per file.  
Errors:  
ERROR: fastqc failed. Details are in logs/<log>: open the log. Common causes are an output folder that doesn't exist (makefolders() creates it), an unreadable input path, or running out of memory with a high THREADS. FastQC uses roughly 250 MB per thread by default, so THREADS = 16 can need about 4 GB.  
An empty input file, such as a barcode with no reads, may make FastQC fail or skip it. Check demultiplex.log and the file size.  
Finally, cutadapt runs and outputs results/02_trimmed/<stem>_trimmed.fq. The per-sample log is logs/cutadapt_<stem>.log. This is where FastQC's summaries can be found.  
## Step 5 is align with BWA  
BWA checks if the reference genome exists (hint: REF) and indexes it if not already indexed. This just checked file suffixes so delete all the files in the directory if changing reference genomes, not just the .fa.  
bwa mem then aligns the samples and outputs results/03_bam/<sample>.sam, written to a .tmp.sam file first and renamed once BWA succeeds. The log is logs/bwa_<sample>.log. It skips unknown.fq. It also skips if it detects the final .bam and .bam.bai files already.   
Errors:  
ERROR: bwa failed. Details are in logs/bwa_<sample>.log: check the log.  
ERROR: Paired-end mode is not yet implemented: align() deliberately stops for paired data. Paired mode runs QC and trimming but can't go further yet, sorry.  
ERROR: Unknown sequencing mode: align() received something other than single or paired. Ion Torrent data arrives here as single.  
samtools sort converts .sam files into sorted indexed files as results/03_bam/<sample>.bam and <sample>.bam.bai. SAM files are deleted after this step succeeds.  
Errors:  
ERROR: samtools failed. Details are in logs/samtools_sort_<sample>.log: check the log. For large data, lower THREADS if the job is killed.  
ERROR: Sorting and indexing failed: the BAM or index is missing after the commands ran.  
## Step 6 variant calling and filtering
All BAMs go into one mpileup run, so the VCF has one column per sample, named from each BAM's read group. The script re-counts the variants after each cumulative filter and writes a table with step, count, and percent remaining.  
Errors:  
BAM list file not found / Input VCF file not found / Called VCF file not found: an earlier step didn't produce its output.  
ERROR: bcftools failed...: check mpileup.log, call.log, or filter_variants.log. A common cause is a missing .fai or an unindexed BAM.  
## Step 6 annotations  
Not yet implemented but will annotate the .vcf using snpEff

## Config.py
The config file holds all the values one might like to change.  
PROJ shouldn't need to change and will probably break things if it does.  


SEQUENCING_MODE should be set to match your source, "paired", "single", or "iontorrent"  
RAW_FASTQ should be set to your input fastq data. You only need to change the file name, changing the path will cause the script to fail.  
BARCODES should be set to you barcodes data. Each barcode should be paired with an output filename on one line separated by a space i.e.  
    CTGACCGAACGAT FC20150701_1_BC09.fq  
    barcode       filename  
R1_SUFFIX should be set to whatever suffix distinguishes read 1 files from read 2 ones. default is "_R1.fastq.gz"  
R2_SUFFIX should be set to the opposite  
REF needs to be set to your reference genome. You can provide your own, but please use a different path or delete the existing files.  

VALID_FASTA_EXTS shouldn't need to change  
Directories:
OUT_DIR  
RAW_DIR  
DEMUX_DIR  
DEMUX_QC_DIR  
TRIM_DIR  
BAM_DIR  
VCF_DIR  
LOG_DIR  
These shouldn't need to change and will definitely cause issues if changed.  
Parameters:  
THREADS can be higher or lower depending on you machine. Should be lower for a laptop like 2-4.  
PHRED_INPUT shoulkd be 64 for Illumina 1.5 (Phred+64); 33 for standard Phred+33  
ADAPTER need to be set to your adapter sequence  
ADAPTER_R1 Paired-end adapter here  
ADAPTER_R2 Other paired end adapter here  
MAX_MISMATCH mismatch for sabre barcode matching. Keep at 0 for most specificity.  
QUAL_TRIM Set to your desired Phred score to trim low-quality 3' bases  
MIN_LENGTH = Set to drop a pair if either read is shorter than this after trimming  


MAPQ_MIN Set to your desired minimum mapping quality used for variant calling  
BASEQ_MIN Set to your desired minimum base quality used for variant calling  
PLATFORM Set to the correct sequencing platform to be written in the BAM read group  

(Teaching dataset is ~2,000 reads/sample, so missing data are high; with a real GBS run use e.g. MAX_MISSING = 0.5, MIN_MAF = 0.05)  
MIN_QUAL Set to your desired minimum variant QUAL  
MIN_DP Set to your desired minimum total depth (all samples) at the site  
MAX_MISSING should be set to 0.8 to keep SNPs genotyped in >= 20% of samples  
MIN_MAF should be set to your desired minor allele frequency  


snpEff not yet implemented  
snpEff parameters:  
ANNOTATION_FILE should be the path to GFF3/GTF for your reference, or None  
ANNOTATION_FORMAT should be "gff3" or "gtf"  
SNPEFF_DB should be set to your prebuilt database name, or None. Used only if ANNOTATION_FILE is None  
SNPEFF_DIR should not change it sets the project-local data folder and config  
SNPEFF_MEMORY should be set depending on your machine  
