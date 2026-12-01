import sys
from scripts.utils import run_command
from config import LOG_DIR, MAX_MISMATCH
#Demultiplex a pooled FASTQ file using SABRE and the provided barcode mapping.
def run_demultiplex(fastq, barcodes, out_dir):
    """Demultiplex a pooled FASTQ file using SABRE."""
    
    # Identify the sample FASTQ files from the barcode mapping
    sample_fastqs = []
    with open(barcodes) as f:
        for line in f:
            if not line.strip():
                continue  # Skip empty lines
            barcode, filename = line.split()
            sample_fastqs.append(out_dir / filename)

    if not sample_fastqs:
        sys.exit(f"ERROR: No sample FASTQ files found in barcode mapping: {barcodes}")
        
    # Preventing reruns; will cause issues if the user changes the barcode mapping and reruns demux, but this is a simple way to avoid unnecessary work.
    if all(f.exists() for f in sample_fastqs):
        print(f"Skipping demultiplexing: {len(sample_fastqs)} sample FASTQ files already exist.")
        return sample_fastqs
    
    # Build the SABRE command
    cmd = [
        "sabre",
        "se",
        "-f", str(fastq.resolve()),
        "-b", str(barcodes.resolve()),
        "-u", "unknown.fq",
        "-m", MAX_MISMATCH
    ]

    # Execute SABRE inside the demultiplexing directory
    run_command(
        cmd,
        LOG_DIR / "demultiplex.log",
        cwd=out_dir
    )

    
    # Verify that the expected files exist
    missing = [f for f in sample_fastqs if not f.exists()]
    if missing:
        sys.exit(f"ERROR: Missing demultiplexed files: {missing}")
    unknown = out_dir / "unknown.fq"
    if not unknown.exists():
        sys.exit(f"ERROR: Unknown reads file not created: {unknown}")
    print(f"Demultiplexing complete: {len(sample_fastqs)} samples.")

    return sample_fastqs

