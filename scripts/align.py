# Alignment functions for handling bwa
import sys
from pathlib import Path
from utils import run_command
from config import REF, LOG_DIR, VALID_FASTA_EXTS


# Check if refgenome is indexed
def check_index_status():
    # Check if the reference genome is indexed by looking for .bwt, .pac, .ann, .amb, and .sa files
    print("Checking for indexed reference at:", REF.resolve())
    if not REF.is_file():
        sys.exit(f"ERROR: Reference genome file not found: {REF}")

    suffixes = [s.lower() for s in REF.suffixes]
    ext = suffixes[-2] if suffixes[-1:] == [".gz"] and len(suffixes) >= 2 else (suffixes[-1] if suffixes else "")
    
    if ext not in VALID_FASTA_EXTS:
        sys.exit(f"ERROR: Unexpected reference genome file type '{''.join(REF.suffixes)}'. Expected FASTA (.fa, .fasta, .fna).")
    
    bwa_exts = [".amb", ".ann", ".bwt", ".pac", ".sa"]
    index_exists = all(Path(f"{REF}{e}").exists() for e in bwa_exts)

    if not index_exists:
        print("reference genome is unindexed. Indexing now...")
        index_reference()
        
    else:
        print("Reference genome is already indexed. Proceeding to alignment.")

# If not, index it
def index_reference():
           run_command(
               ["bwa", "index", str(REF)],
               LOG_DIR / "bwa_index.log"
           )
           print("Reference genome indexing completed successfully.")

# Align sequences using BWA
def align_sample():
    pass

# run it all together
def align(trimmed_files):
    check_index_status()