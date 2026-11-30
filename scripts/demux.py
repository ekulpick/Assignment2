import sys
from utils import run_command
from scripts.config import LOG_DIR

#Demultiplex a pooled FASTQ file using SABRE and the provided barcode mapping.
def run_demultiplex(fastq, barcodes, out_dir):
    """Demultiplex a pooled FASTQ file using SABRE."""

    # Build the SABRE command
    cmd = [
        "sabre",
        "se",
        "-f", str(fastq.resolve()),
        "-b", str(barcodes.resolve()),
        "-u", "unknown.fq"
    ]

    # Execute SABRE inside the demultiplexing directory
    run_command(
        cmd,
        LOG_DIR / "demultiplex.log",
        cwd=out_dir
    )

    # Identify the sample FASTQ files from the barcode mapping
    sample_fastqs = []
    with open(barcodes) as f:
        for line in f:
            barcode, filename = line.split()
            sample_fastqs.append(out_dir / filename)

    # Verify that the expected files exist
    missing = [f for f in sample_fastqs if not f.exists()]
    if missing:
        sys.exit(f"ERROR: Missing demultiplexed files: {missing}")
    unknown = out_dir / "unknown.fq"
    if not unknown.exists():
        sys.exit(f"ERROR: Unknown reads file not created: {unknown}")
    print(f"Demultiplexing complete: {len(sample_fastqs)} samples.")

    return sample_fastqs