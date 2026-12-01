# variants.py
# Handler for variant calling and annotation using BCFtools and SnpEff
import sys
import subprocess
from pathlib import Path
from scripts.utils import run_command
from config import (LOG_DIR,
                    BAM_DIR,
                    REF, THREADS,
                    VCF_DIR,
                    MAPQ_MIN,
                    BASEQ_MIN,
                    MIN_QUAL,
                    MIN_DP,
                    MAX_MISSING,
                    MIN_MAF
                    )


# Make a list of BAM files to process
def make_bam_list(bams):
    """Create a text file listing all BAM files in the BAM_DIR for variant calling."""
    
    print(f"Found {len(bams)} BAM files for variant calling.")
    
    # Print the list of BAM files one on each line
    with open(VCF_DIR / "bam_list.txt", "w") as file:
        file.writelines(f"{bam}\n" for bam in bams)


# Make sure that we have a reference .fai
def check_fai(REF):
    faidx_file = Path(f"{REF}.fai")

    # Create the .fai index using samtools faidx if needed
    if not faidx_file.exists():
        print(f"Reference index (.fai) not found for {REF}. Creating index...")
       
        # Create the .fai index using samtools faidx
        cmd = ["samtools", "faidx", str(REF)]
        run_command(cmd, Path(LOG_DIR) / "faidx.log")
        print(f"Index created: {faidx_file}")
    
    # Skip if it already exists
    else:
        print(f"Reference index (.fai) already exists: {faidx_file}")



# Call variants using BCFtools mpileup
def run_mpileup():
    bam_list_file = Path(VCF_DIR) / "bam_list.txt"
    vcf_output = Path(VCF_DIR) / "raw_variants.vcf"
    temp_vcf_output = Path(VCF_DIR) / "raw_variants.tmp.vcf"

    # Check if the BAM list file exists
    if not bam_list_file.exists():
        sys.exit(f"BAM list file not found: {bam_list_file}")

    #Check if the output VCF file already exists
    if vcf_output.exists():
        print(f"Skipping mpileup: output VCF {vcf_output} already exists. Delete the {str(VCF_DIR)} directory to rerun this step.")
        return
    
    # Run BCFtools mpileup to generate a VCF file of raw variants
    cmd = [
        "bcftools", "mpileup",
        "--threads", THREADS,
        "-f", str(REF),
        "-b", str(bam_list_file),
        "-q", str(MAPQ_MIN),
        "-Q", str(BASEQ_MIN),
        "-a", "DP,AD",
        "-o", str(temp_vcf_output),
    ]
    run_command(cmd, Path(LOG_DIR) / "mpileup.log")

    # Move the temporary VCF file to the final location
    temp_vcf_output.rename(vcf_output)

    print(f"Raw variants VCF generated: {vcf_output}")

# call variants using BCFtools call
def run_call():
    vcf_input = Path(VCF_DIR) / "raw_variants.vcf"
    vcf_output = Path(VCF_DIR) / "called_variants.vcf"
    temp_vcf_output = Path(VCF_DIR) / "called_variants.tmp.vcf"

    # Check if the input VCF file exists
    if not vcf_input.exists():
        sys.exit(f"Input VCF file not found: {vcf_input}")

    # Check if the output VCF file already exists. Changing one file requires rerunning the entire job, so delete the {str(VCF_DIR)} directory if making changes.
    if vcf_output.exists():
        print(f"Skipping variant calling: output VCF {vcf_output} already exists. Delete the {str(VCF_DIR)} directory to rerun this step.")
        return
    
    # Run BCFtools call to generate a VCF file of called variants
    cmd = [
        "bcftools", "call",
        "--threads", THREADS,
        "-mv",
        "-o", str(temp_vcf_output),
        str(vcf_input)
    ]
    run_command(cmd, Path(LOG_DIR) / "call.log")

    # Move the temporary VCF file to the final location
    temp_vcf_output.rename(vcf_output)

    print(f"Called variants VCF generated: {vcf_output}")

# Filter variants based on quality, depth, and missing data thresholds
def filter_variants_with_funnel(
    raw_vcf=Path(VCF_DIR) / "called_variants.vcf",
    out_vcf=Path(VCF_DIR) / "filtered_variants.vcf.gz",
    funnel_tsv=Path(VCF_DIR) / "variant_funnel.tsv",
    log_name="filter_variants.log",
    min_qual=MIN_QUAL,
    min_dp=MIN_DP,
    max_missing=MAX_MISSING,
    min_maf=MIN_MAF,
):
    """Filter biallelic SNPs using config thresholds and save a variant count funnel."""
    raw_vcf = Path(raw_vcf)
    out_vcf = Path(out_vcf)
    funnel_tsv = Path(funnel_tsv)
    log_path = Path(LOG_DIR) / log_name

    if not raw_vcf.exists():
        sys.exit(f"Called VCF file not found: {raw_vcf}")

    # Skip if both filtered VCF and funnel table already exist
    if out_vcf.exists() and Path(f"{out_vcf}.csi").exists() and funnel_tsv.exists():
        print(f"Skipping variant filtering: {out_vcf.name} and {funnel_tsv.name} already exist.")
        return

    # Each step: (label, variant_type_flags, filter_expression)
    steps = [
        ("Raw input", [], None),
        ("Biallelic SNPs", ["-v", "snps", "-m2", "-M2"], None),
        (f"QUAL >= {min_qual}", [], f"QUAL>={min_qual}"),
        (f"DP >= {min_dp}", [], f"INFO/DP>={min_dp}"),
        (f"F_MISSING <= {max_missing}", [], f"F_MISSING<={max_missing}"),
        (f"MAF >= {min_maf}", [], f"MAF>={min_maf}"),
    ]

    # 1. Combine all filters into ONE -i expression for bcftools view
    all_exprs = [expr for _, _, expr in steps if expr]
    filter_cmd = [
        "bcftools", "view",
        "-v", "snps",
        "-m2", "-M2",
        "-i", " && ".join(all_exprs),
        "--threads", str(THREADS),
        "-O", "z",
        "-o", str(out_vcf),
        str(raw_vcf),
    ]
    index_cmd = ["bcftools", "index", "-f", "--threads", str(THREADS), str(out_vcf)]

    print(f"Filtering variants in {raw_vcf.name}...")
    run_command(filter_cmd, log_path)
    run_command(index_cmd, Path(LOG_DIR) / "index_filtered.log")

    # 2. Count variants remaining after each cumulative step
    funnel_rows = []
    cum_vflags = []
    cum_exprs = []

    for label, vflags, expr in steps:
        cum_vflags.extend(vflags)
        if expr:
            cum_exprs.append(expr)

        cmd = ["bcftools", "view", "-H", *cum_vflags]
        if cum_exprs:
            cmd += ["-i", " && ".join(cum_exprs)]
        cmd.append(str(raw_vcf))

        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
        count = sum(1 for _ in proc.stdout)
        proc.wait()
        if proc.returncode != 0:
            sys.exit(f"ERROR: bcftools failed at funnel step '{label}'. Command: {' '.join(cmd)}")
        funnel_rows.append((label, count))
    # 3. Write the funnel summary table
    raw_total = funnel_rows[0][1] or 1
    with open(funnel_tsv, "w") as f:
        f.write("Step\tVariants\tPercent_Remaining\n")
        for label, count in funnel_rows:
            pct = (count / raw_total) * 100
            f.write(f"{label}\t{count}\t{pct:.2f}%\n")

    print(f"Saved variant funnel to {funnel_tsv}")


# Do it all together in a single function for simplicity
def call_variants(bams):
    make_bam_list(bams)
    check_fai(REF)

    # Call variants using BCFtools mpileup and call
    run_mpileup()
    run_call()

    # Filter variants and generate funnel summary
    filter_variants_with_funnel()