# Dataset used by the MATLAB scripts: `Part_1.mat`

`BP_dataset_v2.m` and `BP_model_training_v2.m` read `Part_1.mat`. It is **not stored in this
repository**: it is 851 MB (GitHub's limit is 100 MB per file) and cannot be compressed
smaller without changing the data (it is a MATLAB 7.3 / HDF5 file that is already
compressed; a zlib test reached only 99 % of the original size). It is a public dataset,
so everyone can download the identical file.

| | |
|---|---|
| Name | Cuff-Less Blood Pressure Estimation |
| Source | UCI Machine Learning Repository, https://archive.ics.uci.edu/dataset/340/cuff+less+blood+pressure+estimation |
| DOI | https://doi.org/10.24432/C5B602 |
| License | CC BY 4.0 |
| Download | https://archive.ics.uci.edu/static/public/340/cuff+less+blood+pressure+estimation.zip (3.1 GB, contains Part_1 … Part_4) |
| File used here | `Part_1.mat`, 851,344,467 bytes |
| SHA-256 of our copy | `c065c97a98729c1e3426be7131d046ce48ef551a7812ad570891ed9ab9547281` |

## Setup

1. Download the zip above and extract `Part_1.mat`.
2. Put it in this folder: `BP_Project/Part_1.mat`.
3. Optional check (Windows cmd): `certutil -hashfile Part_1.mat SHA256` must print the
   SHA-256 above.

## Content (verified 2026-10-03, see `../PROJECT_HANDOFF_README.md`)

A cell array of 3000 records. Each cell is a 3 × L matrix sampled at **125 Hz**:
row 1 = PPG (fingertip), row 2 = ABP (arterial blood pressure, mmHg), row 3 = ECG.

## Citation

Kachuee, M., Kiani, M., Mohammadzade, H., & Shabany, M. (2015). *Cuff-Less Blood Pressure
Estimation* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5B602
