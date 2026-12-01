# sambamhandler.py
# Sort and index BAM files using SAMtools
from pathlib import Path
import sys
from scripts.utils import run_command
from config import LOG_DIR, THREADS


def samsorter(sam_path):
    """Sort one SAM file into an indexed BAM and return the BAM path."""
    sample_name = Path(sam_path).stem
    final_bam = Path(sam_path).with_suffix(".bam")
    temp_bam = Path(sam_path).with_suffix(".tmp.bam")
    bai_path = Path(str(final_bam) + ".bai")
    # 1. If final_bam and bai_path both exist, print a skip message and return final_bam
    if final_bam.exists() and bai_path.exists():
        print(f"Skipping sorting and indexing for {sample_name}: {final_bam} and {bai_path} already exist.")
        return final_bam
    # 2. Run samtools sort, writing to temp_bam
    run_command(
        ["samtools", "sort", "-@", THREADS, "-o", str(temp_bam), str(sam_path)],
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
        Path(sam_path).unlink()
    else:
        sys.exit(f"ERROR: Sorting and indexing failed for {sample_name}. Check the log files.") 
    return final_bam

def sort_all_sams(sams):
    """Sort and index all SAM files in the list."""
    bam_list = []
    for sam_path in sams:
        bam_path = samsorter(sam_path)
        bam_list.append(bam_path)
    print(len(bam_list), "BAM files are ready for the next step.")
    return bam_list