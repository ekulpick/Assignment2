import sys
from scripts.config import (SEQUENCING_MODE,
                            RAW_FASTQ,
                            BARCODES,
                            RAW_DIR,
                            R1_SUFFIX,
                            R2_SUFFIX
                            )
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
            and f.name.endswith((".fastq.gz",
                                 ".fq.gz",
                                 ".fastq",
                                 ".fq"))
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
