# 02 — Datasets and preprocessing

Status: done for Assignment 3.

## What was done
- Checked each candidate's availability, licence, size and published baseline: [dataset_verification.csv](../../reports/dataset_verification.csv).
- Downloaded and preprocessed nine datasets.

## Why
The project needs task benchmarks with known answers and real corrupted data with a known clean version, comparable with the base papers.

## Files
- `preprocessing/common.py` and one `prep_<dataset>.py` per dataset; `run_all.py`
- `notebooks/BeyondTokens_Assignment3_Code_Final.ipynb` (never executed as a notebook)
- Outputs in `processed/<name>/` (not in the repository)

## Choices
- Raw files are only read.
- Nothing is removed; problems are flagged.
- Split first, then fit scalers and codes on training data only.
- Own group split, because a Windows policy blocks the scikit-learn one on this machine.

## Results (train / validation / test)

| Dataset | Split sizes | Split rule |
|---|---|---|
| KramaBench | 72 / 16 / 16 | by domain and level |
| DA-Code | 346 / 77 / 77 | by type and hardness |
| DABStep tasks | 0 / 10 / 444 | official dev and test |
| DABStep payments | 96,765 / 20,735 / 20,736 | by date |
| InfiAgent-DABench | 180 / 39 / 38 | grouped by table |
| AutoVal Flights | 519,770 / 131,412 / 124,885 | by date |
| AutoVal FBPosts | 896 / 436 / 257 | by week |
| UCI Online Retail | 379,307 / 81,312 / 81,290 | by date |
| Drug Reviews | 137,102 / 24,195 / 53,766 | official train and test |
| MAST-Data | 1,150 / 246 / 246 | grouped by run |

All nine scripts finished without error on 2026-11-14.

## Still open
- The Online Retail, Drug Reviews and MAST outputs were removed on 2026-12-11 and need a re-run.
- Flights row count (776,067) does not match the paper (147,640).
- DA-Code source data and most of the KramaBench data lake are not downloaded.
- NYC Airbnb is not downloaded.
- Licences unconfirmed: KramaBench, Flights, Drug Reviews.
- The five raw ZIPs were deleted after extraction; hashes in `reports/raw_zip_sha256.txt`.
