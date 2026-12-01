#import necessary modules

from scripts.utils import check_tools_installed, makefolders
from scripts.workflows import qc_trim
from scripts.align import align
from scripts.sambamhandler import sort_all_sams
from scripts.variants import call_variants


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
    bams = sort_all_sams(sams)

    #variant calling and annotation using BCFtools and SnpEff
    call_variants(bams)
    # Implement for bonus points
    # Use SnpEff to annotate the filtered variants and generate a final VCF file with functional annotations
    # annotate_variants()


if __name__ == "__main__":
    main()