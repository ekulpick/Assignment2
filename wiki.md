# Wiki File

### Installing Dependencies:
I tested this in a fresh ubuntu container using wslc but it should just work wherever.

#### If in a fresh environment:
install git, install git-lfs if downloading reference genome. If not, git will download placeholder refgenome files. Replace with your own or use git lfs pull.


Run these commands to recreate the conda environment
```
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh -b -p $HOME/miniconda3
$HOME/miniconda3/bin/conda init bash
```
Restart shell
```
conda create -n gbs-pipeline -c conda-forge -c bioconda python=3.12 fastqc cutadapt sabre bwa samtools bcftools
conda config --add channels conda-forge
conda config --add channels bioconda
conda config --set channel_priority strict
conda activate gbs-pipeline
fastqc --version
cutadapt --version
sabre
bwa 2>&1 | head -n 3
samtools --version | head -n 1
bcftools --version | head -n 1
python --version
conda activate gbs-pipeline
```