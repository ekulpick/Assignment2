# Trim and Clean with FastQC and Cutadapt
#import necessary modules
import shutil
import subprocess
import sys
from pathlib import Path
# Check if dependencies are installed, prompt user to install if needed
if shutil.which("fastqc") is None:
    print("FastQC is not installed or is not in PATH.")
    sys.exit(1)
else:
    print("FastQC is installed.")
# Define input files and output directory --> check config.py for input files and output directory
from scripts.config import RAW_FASTQ, FASTQC_RAW_DIR, TRIMMED_DIR, FASTQC_TRIMMED_DIR, ADAPTER, MIN_QUALITY, QUAL_TRIM, MIN_LENGTH
# Check if input files exist, prompt user to check file paths if not found
if not RAW_FASTQ.exists():
    print(f"Input file {RAW_FASTQ} does not exist. Please check the file path.")
    sys.exit(1)
# Check if fastqc is installed, prompt user to install if needed
# Run fastqc on input files
# Save the output to the specified directory --> check config.py for output directory
# Generate a summary report of the fastqc results
# Check for any errors or warnings in the fastqc output and notify the user
# Check cutadapt is installed, prompt user to install if needed 
# Check parameters for trimming and cleaning, prompt user for confirmation
# Run trimming and cleaning using the specified parameters
# Save the trimmed and cleaned files to the specified output directory
# Generate a summary report of the trimming and cleaning results
# Check for any errors or warnings in the trimming and cleaning output and notify the user