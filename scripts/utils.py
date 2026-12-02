
import shutil
import subprocess
import sys
from config import (OUT_DIR,
                    RAW_DIR,
                    DEMUX_DIR,
                    DEMUX_QC_DIR,
                    TRIM_DIR,
                    LOG_DIR,
                    BAM_DIR,
                    VCF_DIR
                    )

# Check if dependencies are installed, prompt user to install if needed
def check_tools_installed():
    """Stop early, with a clear message, if a required program is missing."""
    for tool in ("fastqc",
                 "cutadapt",
                 "sabre",
                 "bwa",
                 "samtools",
                 "bcftools",
                 #"snpEff"
                 ):
        if shutil.which(tool) is None:
            sys.exit(
                f"ERROR: '{tool}' not found. Is the conda environment with it activated?"
                )
        else:
            print(f"Found {tool} at {shutil.which(tool)}")

# Run an external command and log its output
def run_command(cmd, log_path, cwd=None):
    """Run one external program and save everything it prints to a log file."""
    cmd = [str(c) for c in cmd]
    print(f"Running: {cmd[0]} with {len(cmd) - 1} arguments. Log: {log_path}")
    with open(log_path, "w") as log:
        try:
            subprocess.run(
                cmd,
                check=True,
                stdout=log,
                stderr=subprocess.STDOUT,
                cwd=cwd)
        except subprocess.CalledProcessError:
            sys.exit(f"ERROR: {cmd[0]} failed. Details are in {log_path}")
def makefolders():
    """Create output directories if they don't exist."""
    for folder in (OUT_DIR,
                   RAW_DIR,
                   DEMUX_DIR,
                   DEMUX_QC_DIR,
                   TRIM_DIR,
                   LOG_DIR,
                   BAM_DIR,
                   VCF_DIR
                   ):
        folder.mkdir(parents=True, exist_ok=True)
