#import necessary modules

from utils import check_tools_installed, makefolders
from workflows import qc_trim
from align import align


# Main function to run the pipeline
def main():
    print("Starting sequencing pipeline...")

    # check dependencies
    check_tools_installed()
    print("All required tools are installed.")

    # create output directories
    makefolders()
    print("Output directories created.")

    # find reads based on sequencing mode and run the appropriate workflow
    trimmed = qc_trim()
    print("FastQC and Cutadapt steps completed successfully.")

    # Align sequences using BWA
    sams = align(files=trimmed["files"], mode=trimmed["mode"])


# Sort and index BAM files using SAMtools, clean up intermediate files and delete duplicates if necessary

# Use BCFtools to call variants and filter them based on quality, depth, and missing data thresholds

# Use SnpEff to annotate the filtered variants and generate a final VCF file with functional annotations

if __name__ == "__main__":
    main()