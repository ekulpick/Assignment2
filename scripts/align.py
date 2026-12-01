# Alignment functions for handling bwa
import sys
from pathlib import Path
from scripts.utils import run_command
from config import REF, LOG_DIR, VALID_FASTA_EXTS,THREADS, BAM_DIR, PLATFORM


# Check if refgenome is indexed
def check_index_status():
    # Check if the reference genome is indexed by looking for .bwt, .pac, .ann, .amb, and .sa files
    print("Checking for indexed reference at:", REF.resolve())
    if not REF.is_file():
        sys.exit(f"ERROR: Reference genome file not found: {REF}")

    suffixes = [s.lower() for s in REF.suffixes]
    # if the last suffix is .gz, drop it; then look at the last remaining suffix.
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
def align_sample(fastq, sample_name):

    # Where to write the output BAM files
    temp_sam = BAM_DIR / f"{sample_name}.tmp.sam"
    output_sam = BAM_DIR / f"{sample_name}.sam"
    
    final_bam = output_sam.with_suffix(".bam")
    bai_path = Path(str(final_bam) + ".bai")

    # Stop if the final BAM and its index already exist
    if final_bam.exists() and bai_path.exists():
        print(f"Skipping alignment for {sample_name}: final BAM {final_bam} and index {bai_path} already exist.")
        return final_bam
    # Stop if the output SAM already exists somehow
    if output_sam.exists():
        print(f"Skipping alignment for {sample_name}: output file {output_sam} already exists.")
        return output_sam

    # Create the read group string for BWA
    read_group = f"@RG\\tID:{sample_name}\\tSM:{sample_name}\\tPL:{PLATFORM}"
    
    # Run BWA MEM to align the reads to the reference genome
    
    run_command(
        ["bwa", "mem",
         "-t", THREADS,
         "-R", read_group,
         "-o", temp_sam,
         REF,
         fastq],
         LOG_DIR / f"bwa_{sample_name}.log",
    )

    # Rename the temporary SAM to the final SAM
    temp_sam.rename(output_sam)

    if output_sam.exists():
        print(f"Alignment for sample {sample_name} completed successfully. Output SAM file: {output_sam}")
    else:
        sys.exit(f"ERROR: Alignment for sample {sample_name} failed. Check the log file: {LOG_DIR / f'bwa_{sample_name}.log'}")
    return output_sam
    

# run it all together
def align(files, mode):
    check_index_status()


    sam_list = []
    if mode == "paired":
        sys.exit("ERROR: Paired-end mode is not yet implemented. Please use single-end mode.")
    elif mode == "single":
        for fastq in files:
            sample_name = Path(fastq).stem.removesuffix("_trimmed")
            print(f"Aligning single-end reads for sample: {sample_name}")
            sam_list.append(align_sample(fastq, sample_name))
    
    else:
        sys.exit(f"ERROR: Unknown sequencing mode '{mode}'. Expected 'single' or 'paired'.")
    return sam_list