# SAMBAMhandler.py
# Sort and index BAM files using SAMtools
from pathlib import Path
import sys
from utils import run_command
from config import LOG_DIR, THREADS

def sort_and_index_bam(sam_path):
    """Sort one SAM file into an indexed BAM and return the BAM path."""
    sample_name = Path(sam_path).stem
    final_bam = Path(sam_path.stem)
    temp_bam = Path(f"{sample_name}.unsorted.bam")
    bai_path = Path(f"{final_bam}.bai")
    # 1. If final_bam and bai_path both exist, print a skip message and return final_bam
    if final_bam.exists() and bai_path.exists():
        print(f"Skipping sorting and indexing for {sample_name}: {final_bam} and {bai_path} already exist.")
        return final_bam
    # 2. Run samtools sort, writing to temp_bam
    run_command(
        ["samtools", "sort", "-@", THREADS, "-o", str(temp_bam), str(sample_name) + ".sam"],
        LOG_DIR / f"samtools_sort_{sample_name}.log"
    )
    # 3. Rename temp_bam to final_bam
    temp_bam.rename(final_bam)
    # 4. Run samtools index on final_bam
    run_command(
        ["samtools", "index", str(final_bam)],
        LOG_DIR / f"samtools_index_{sample_name}.log"
    )
    # 5. Confirm final_bam and bai_path exist, then delete the SAM
    if final_bam.exists() and bai_path.exists():
        Path(f"{sample_name}.sam").unlink()
    return final_bam