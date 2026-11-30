from utils import run_command

from scripts.config import (THREADS,
                            LOG_DIR,
                            )

# Run fastqc and save the output to the specified directory --> check config.py for output directory
def run_fastqc(fastq_files, out_dir, log_name):
    """Run FastQC on a list of FASTQ files; reports are written to out_dir."""
    cmd = ["fastqc", "-o", str(out_dir), "-t", str(THREADS)]
    cmd += [str(f) for f in fastq_files]
    run_command(cmd, LOG_DIR / log_name)