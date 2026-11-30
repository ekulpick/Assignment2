import sys
from scripts.config import (LOG_DIR,
                            PHRED_INPUT,
                            QUAL_TRIM,
                            MIN_LENGTH)
from utils import run_command

def run_cutadapt(fastq, out_dir, adapter):
    """Trim adapters and low-quality bases from one FASTQ file."""

    # Create the output filename
    output_fastq = out_dir / f"{fastq.stem}_trimmed.fq"

    # Build the Cutadapt command
    cmd = [
        "cutadapt",

        # Interpret input quality scores as Phred+64
        "--quality-base", str(PHRED_INPUT),

        # Remove the 3' adapter
        "-a", adapter,

        # Trim low-quality 3' bases
        "-q", str(QUAL_TRIM),

        # Discard reads shorter than the minimum length
        "-m", str(MIN_LENGTH),

        # Specify output file
        "-o", str(output_fastq),

        # Specify input file
        str(fastq)
    ]

    # Create a separate log for each sample
    log_name = f"cutadapt_{fastq.stem}.log"

    run_command(
        cmd,
        LOG_DIR / log_name
    )

    # Verify that the output file was created
    if not output_fastq.exists():
        sys.exit(f"ERROR: Cutadapt output not found: {output_fastq}")

    print(f"Trimming complete: {fastq.name}")

    return output_fastq