# Trim and Clean with FastQC and Cutadapt
#import necessary modules
import shutil
import subprocess
import sys
from pathlib import Path
# Define input files and output directory --> check config.py for input files and output directory
from config import (
    PROJ,
    RAW_FASTQ,
    FASTQC_RAW_DIR,
    TRIMMED_DIR,
    FASTQC_TRIMMED_DIR,
    ADAPTER,
    MIN_QUALITY,
    QUAL_TRIM,
    MIN_LENGTH
)
# Check if dependencies are installed, prompt user to install if needed
def check_tools_installed():
    """Stop early, with a clear message, if a required program is missing."""
    for tool in ("fastqc", "cutadapt"):
        if shutil.which(tool) is None:
            sys.exit(f"ERROR: '{tool}' not found. Is the conda environment with it activated?")

if shutil.which("fastqc") is None:
    print("FastQC is not installed or is not in PATH.")
    sys.exit(1)
else:
    print("FastQC is installed.")

# Check if input files exist, prompt user to check file paths if not found
if not RAW_FASTQ.exists():
    print(f"Input file {RAW_FASTQ} does not exist. Please check the file path.")
    sys.exit(1)
else:
    print(f"Input file {RAW_FASTQ} found.")
# Run fastqc on input files

def run_command(cmd, log_path):
    """Run one external program and save everything it prints to a log file."""
    print("Running:", " ".join(cmd))
    with open(log_path, "w") as log:
        try:
            subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT)
        except subprocess.CalledProcessError:
            sys.exit(f"ERROR: {cmd[0]} failed. Details are in {log_path}")

# Run fastqc and ave the output to the specified directory --> check config.py for output directory
def run_fastqc(fastq_files, out_dir, log_name):
    """Run FastQC on a list of FASTQ files; reports are written to out_dir."""
    cmd = ["fastqc", "-o", str(out_dir), "-t", str(THREADS)]
    cmd += [str(f) for f in fastq_files]
    run_command(cmd, LOG_DIR / log_name)

#Find read pairs in the raw reads directory if present, otherwise exit with an error message
def find_read_pairs():
    """Return a list of (sample, read1_path, read2_path), one per sample in RAW_DIR."""
    pairs = []
    for r1 in sorted(RAW_DIR.glob(f"*{R1_SUFFIX}")):
        sample = r1.name.removesuffix(R1_SUFFIX)
        r2 = RAW_DIR / f"{sample}{R2_SUFFIX}"
        if not r2.exists():
            sys.exit(f"ERROR: found {r1.name} but not its partner {r2.name}")
        pairs.append((sample, r1, r2))
    if not pairs:
        sys.exit(f"ERROR: no files ending in {R1_SUFFIX} found in {RAW_DIR}")
    return pairs

# Main function to run the workflow
def main():
    check_tools_installed()
    pairs = find_read_pairs()
 
    for folder in (FASTQC_RAW_DIR, TRIMMED_DIR, FASTQC_TRIMMED_DIR, LOG_DIR):
        folder.mkdir(parents=True, exist_ok=True)
 
    # Step 1: QC on the raw reads
    raw_files = []
    for _, r1, r2 in pairs:
        raw_files.extend([r1, r2])
    run_fastqc(raw_files, FASTQC_RAW_DIR, "fastqc_raw.log")
# Generate a summary report of the fastqc results
# Check for any errors or warnings in the fastqc output and notify the user
# Check cutadapt is installed, prompt user to install if needed 
# Check parameters for trimming and cleaning, prompt user for confirmation
# Run trimming and cleaning using the specified parameters
# Save the trimmed and cleaned files to the specified output directory
# Generate a summary report of the trimming and cleaning results
# Check for any errors or warnings in the trimming and cleaning output and notify the user

if __name__ == "__main__":
    main()