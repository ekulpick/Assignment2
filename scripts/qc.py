from pathlib import Path
from scripts.utils import run_command
from config import (THREADS,
                     LOG_DIR
                     )
#fastq name reporter
def fastq_name(fastq):
    """Report the name fastQC uses"""

    name = Path(fastq).name

    name = name.removesuffix(".gz")
    name = name.removesuffix(".fq")
    name = name.removesuffix(".fastq")

    return name

# Run fastqc and save the output to the specified directory --> check config.py for output directory
def run_fastqc(fastq_files, out_dir, log_name):
    """Run FastQC on a list of FASTQ files; reports are written to out_dir."""

    # Check if FastQC reports already exist for all files
    missing_reports = []
    for fastq in fastq_files:
        report_html = out_dir / f"{fastq_name(fastq)}_fastqc.html"
        report_zip = out_dir / f"{fastq_name(fastq)}_fastqc.zip"
        if not report_html.exists() and not report_zip.exists():
            missing_reports.append(fastq)
    
    # Skip if all reports exist
    if not missing_reports:
        print(f"Skipping FastQC: reports already exist for {len(fastq_files)} files.")
        return
    
    # Tell the user about how many files are being processed
    print(f"Running FastQC on {len(missing_reports)} files...")
    
    # Build the FastQC command
    cmd = ["fastqc", "--outdir", str(out_dir), "-t", str(THREADS)]
    cmd += [str(f) for f in missing_reports]
    run_command(cmd, LOG_DIR / log_name)