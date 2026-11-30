# Trim and Clean with FastQC and Cutadapt
#import necessary modules
import shutil
import subprocess
import sys
from pathlib import Path
# Define input files and output directory --> check config.py for input files and output directory
from config import (
    SEQUENCING_MODE,
    RAW_FASTQ,
    BARCODES,
    RAW_DIR,
    TRIMMED_DIR,
    LOG_DIR,
    R1_SUFFIX,
    R2_SUFFIX,
    THREADS,
    ADAPTER,
    QUAL_TRIM,
    MIN_LENGTH
)
# Check if dependencies are installed, prompt user to install if needed
def check_tools_installed():
    """Stop early, with a clear message, if a required program is missing."""
    for tool in ("fastqc", "cutadapt"):
        if shutil.which(tool) is None:
            sys.exit(f"ERROR: '{tool}' not found. Is the conda environment with it activated?")
        else:
            print(f"Found {tool} at {shutil.which(tool)}")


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

#Find reads or read pairs in the RAW_DIR and return a list
def find_reads():
    """Identify input FASTQ files based on sequencing mode."""

    if SEQUENCING_MODE == "iontorrent":
        if not RAW_FASTQ.exists():
            sys.exit(f"ERROR: Input FASTQ not found: {RAW_FASTQ}")
        if not BARCODES.exists():
            sys.exit(f"ERROR: Barcode file not found: {BARCODES}")
        print("Pooled Ion Torrent FASTQ detected.")
        return {
            "mode": "iontorrent",
            "fastq": RAW_FASTQ,
            "barcodes": BARCODES
        }

    elif SEQUENCING_MODE == "paired":
        pairs = []
        for r1 in sorted(RAW_DIR.glob(f"*{R1_SUFFIX}")):
            sample = r1.name.removesuffix(R1_SUFFIX)
            r2 = RAW_DIR / f"{sample}{R2_SUFFIX}"
            if not r2.exists():
                sys.exit(
                    f"ERROR: Missing R2 partner for {r1.name}"
                )
            pairs.append((sample, r1, r2))

        if not pairs:
            sys.exit(f"ERROR: No paired-end reads found in {RAW_DIR}")
        print(f"Found {len(pairs)} paired-end samples.")
        return {
            "mode": "paired",
            "pairs": pairs
        }

    elif SEQUENCING_MODE == "single":
        reads = sorted(
            f for f in RAW_DIR.iterdir()
            if f.is_file()
            and f.name.endswith((".fastq.gz",".fq.gz", ".fastq", ".fq"))
        )
        if not reads:
            sys.exit(f"ERROR: No single-end FASTQ files found in {RAW_DIR}")
        print(f"Found {len(reads)} single-end FASTQ files.")
        return {
            "mode": "single",
            "reads": reads
        }
    else:
        sys.exit(
            f"ERROR: Unknown sequencing mode: {SEQUENCING_MODE}"
        )

# Main function to run the workflow
def main():
    check_tools_installed()
 
    for folder in (RAW_DIR, TRIMMED_DIR, LOG_DIR):
        folder.mkdir(parents=True, exist_ok=True)

    inputs = find_reads()

    # Step 1: FastQC on the raw reads
    if inputs["mode"] == "iontorrent":
        run_fastqc([inputs["fastq"]], RAW_DIR, "fastqc_raw.log")

    elif inputs["mode"] == "paired":
        run_fastqc([r1 for _, r1, _ in inputs["pairs"]], RAW_DIR, "fastqc_raw.log")
        run_fastqc([r2 for _, _, r2 in inputs["pairs"]], RAW_DIR, "fastqc_raw.log")

    elif inputs["mode"] == "single":
        run_fastqc(inputs["reads"], RAW_DIR, "fastqc_raw.log")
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