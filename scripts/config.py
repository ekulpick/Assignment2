import os
from pathlib import Path

# Project root
PROJ = Path(__file__).resolve().parent.parent

# Add .local/bin to PATH
local_bin = str(Path.home() / ".local" / "bin")
if local_bin not in os.environ.get("PATH", ""):
    os.environ["PATH"] = f"{local_bin}:{os.environ.get('PATH', '')}"

# Inputs
RAW_DIR = PROJ / "raw_reads"                             # folder holding raw FASTQ files
RAW_FASTQ = PROJ / "data" / "FC20150701_1.fq.gz"         # pooled (multiplexed) Ion Torrent reads
BARCODES = PROJ / "data" / "FC20150701_1_barcodes.txt"   # barcode <TAB/space> output-file-name

R1_SUFFIX = "_R1.fastq.gz"                               # how read 1 file names end
R2_SUFFIX = "_R2.fastq.gz"                               # how read 2 file names

# Reference genome Soybean Williams 82, assembly Wm82.a2.v1
REF = PROJ / "refgenome" / "Gmax_275_v2.0.fa"

# Ouputs
OUT_DIR = PROJ / "results"
FASTQC_RAW_DIR = OUT_DIR / "fastqc_raw"
TRIMMED_DIR = OUT_DIR / "trimmed"
FASTQC_TRIMMED_DIR = OUT_DIR / "fastqc_trimmed"

# GBS / Ion Torrent workflow sub-folders
DEMUX_DIR = OUT_DIR / "01_demux"
TRIM_DIR = OUT_DIR / "02_trimmed"
BAM_DIR = OUT_DIR / "03_bam"
VCF_DIR = OUT_DIR / "04_vcf"
LOG_DIR = OUT_DIR / "logs"
# Parameters
THREADS = 4                 # CPU threads; lower it (e.g., 2) on a small laptop
PHRED_INPUT = 64            # 64 for Illumina 1.5 (Phred+64); 33 for standard Phred+33

ADAPTER = "AGATCGGAAGAGC"
ADAPTER_R1 = "Paired-end adapter here"
ADAPTER_R2 = "Other paired end adapter here"

MIN_QUALITY = 20            # trim 3' bases with Phred quality below this
QUAL_TRIM = 20              # trim low-quality 3' bases (Phred < 20)
MIN_LENGTH = 50             # drop a pair if either read is shorter than this after trimming
MIN_LEN = 50                # discard reads shorter than this after trimming

MAPQ_MIN = 20               # minimum mapping quality used for variant calling
BASEQ_MIN = 20              # minimum base quality used for variant calling
PLATFORM = "IONTORRENT"     # sequencing platform written in the BAM read group

# Filtering SNP Parameters
# (Teaching dataset is ~2,000 reads/sample, so missing data are high;
#  with a real GBS run use e.g. MAX_MISSING = 0.5, MIN_MAF = 0.05)
MIN_QUAL = 30               # minimum variant QUAL
MIN_DP = 10                 # minimum total depth (all samples) at the site
MAX_MISSING = 0.8           # keep SNPs genotyped in >= 20% of samples
MIN_MAF = 0                 # minor allele frequency (0 = no MAF filter; try 0.05)