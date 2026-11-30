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
else:
    print(f"Input file {RAW_FASTQ} found.")
# Run fastqc on input files
# Save the output to the specified directory --> check config.py for output directory
def run_command(cmd, log_path):
    """Run one external program and save everything it prints to a log file."""
    print("Running:", " ".join(cmd))
    with open(log_path, "w") as log:
        try:
            subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT)
        except subprocess.CalledProcessError:
            sys.exit(f"ERROR: {cmd[0]} failed. Details are in {log_path}")

def run_fastqc(fastq_files, out_dir, log_name):
    """Run FastQC on a list of FASTQ files; reports are written to out_dir."""
    cmd = ["fastqc", "-o", str(out_dir), "-t", str(THREADS)]
    cmd += [str(f) for f in fastq_files]
    run_command(cmd, LOG_DIR / log_name)
# Generate a summary report of the fastqc results
# Check for any errors or warnings in the fastqc output and notify the user
# Check cutadapt is installed, prompt user to install if needed 
# Check parameters for trimming and cleaning, prompt user for confirmation
# Run trimming and cleaning using the specified parameters
# Save the trimmed and cleaned files to the specified output directory
# Generate a summary report of the trimming and cleaning results
# Check for any errors or warnings in the trimming and cleaning output and notify the user