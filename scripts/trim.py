import sys
from scripts.utils import run_command
from config import (LOG_DIR,
                            PHRED_INPUT,
                            QUAL_TRIM,
                            MIN_LENGTH)


def run_cutadapt(fastq, out_dir, adapter):
    """Trim adapters and low-quality bases from one FASTQ file."""

    # Create the output filename
    output_fastq = out_dir / f"{fastq.stem}_trimmed.fq"
    temp_fastq = out_dir / f"{fastq.stem}.tmp.fq"
   
    if output_fastq.exists():
        print(f"Skipping Cutadapt for {fastq.name}: output file {output_fastq} already exists.")
        return output_fastq
    
    print(f"Running Cutadapt on {fastq.name}...")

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
        "-o", str(temp_fastq),
        # Specify input file
        str(fastq)
    ]

    # Create a separate log for each sample
    log_name = f"cutadapt_{fastq.stem}.log"

    run_command(
        cmd,
        LOG_DIR / log_name
    )
 
    temp_fastq.rename(output_fastq)

    # Verify that the output file was created
    if not output_fastq.exists():
        sys.exit(f"ERROR: Cutadapt output not found: {output_fastq}")

    print(f"Trimming complete: {fastq.name}")

    return output_fastq

#Running cutadapt on paired-end reads together instead of seperately
def run_cutadapt_paired(r1, r2, out_dir, adapter_r1, adapter_r2):

    output_r1 = out_dir / f"{r1.stem}_trimmed.fq"
    output_r2 = out_dir / f"{r2.stem}_trimmed.fq"
    temp_r1 = out_dir / f"{r1.stem}.tmp.fq"
    temp_r2 = out_dir / f"{r2.stem}.tmp.fq"

    # Preventing reruns
    if output_r1.exists():
        print(f"Skipping Cutadapt for {r1.name}: output file {output_r1} already exists.")
        return output_r1, output_r2
    
    cmd = [
        "cutadapt",
        "--quality-base", str(PHRED_INPUT),
        "-a", adapter_r1,
        "-A", adapter_r2,
        "-q", str(QUAL_TRIM),
        "-m", str(MIN_LENGTH),
        "-o", str(temp_r1),
        "-p", str(temp_r2),
        str(r1),
        str(r2)
    ]

    log_name = f"cutadapt_{r1.stem}.log"

    run_command(cmd, LOG_DIR / log_name)

    temp_r1.rename(output_r1)
    temp_r2.rename(output_r2)
    
    if not output_r1.exists() or not output_r2.exists():
        sys.exit("ERROR: Paired Cutadapt output files were not created.")

    print(f"Trimming complete: {r1.name} and {r2.name}")

    return output_r1, output_r2
