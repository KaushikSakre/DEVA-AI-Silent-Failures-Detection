# 04 — Corruption detection

Status: **cell-level detection started on 2026-12-26 (end of file); AutoVal work not started**. Plan: [PLAN.md](../PLAN.md), phase 3. Needs: no model access.

## Why
Answers research question 2 and gives our first measured numbers. AutoVal is the published method to compare with.

## Planned work
- Explain the Flights row-count gap (776,067 here, 147,640 in the paper)
- Compute statistics for each batch of Flights and FBPosts
- Reproduce AutoVal's nearest-neighbour detector, training on earlier batches only
- Add our own signals and compare with the reproduced baseline

## Planned files
- `silentguard/evaluation/corruption/`

## How we will know it works
ROC AUC close to the published 95% on both datasets, or a written explanation of the gap.

## What was done
Nothing yet.

## Results
None yet.

## Still open
- The Assignment 3 train/validation/test split differs from AutoVal's batch-by-batch protocol; use AutoVal's for comparison
- Flights licence is unconfirmed

## 2026-12-26: cell-level detection for the paper comparison (D36-D38)

**Why.** The professor asked for a journal base paper with comparable results. GIDCL reports cell-level precision, recall and F1 on public dirty/clean tables, so we detect wrong cells on the same tables without labels, a model or a GPU. Plan: [final-paper-plan.md](../final-paper-plan.md).

**Files.** `silentguard/checks/cell_errors.py` (six rules, reads only the dirty table), `silentguard/evaluation/cell_detection.py` (scorer), `tests/test_cell_detection.py`. Data in `raw/Raha_benchmarks/` (local, from the Raha repository).

**Check.** `python -m unittest tests.test_cell_detection`, then `python -m silentguard.evaluation.cell_detection dev`. Report: `experiments/deva/reports/cell_detection_dev.json`.

**Results, development tables only. The rules were adjusted after looking at these tables, so these are not test scores.**

| Table | Precision | Recall | F1 | First version F1 |
|---|---|---|---|---|
| Hospital | 0.50 | 0.98 | 0.66 | 0.28 |
| Beers | 0.89 | 0.99 | 0.94 | 0.41 |

Two changes made the difference: blanks in a column that is at least 90% blank are not errors, and a new rule flags numbers written with mixed units. Hospital precision is held down partly by 227 blank cells that are blank in the clean table too.

**Still open.** Ablation table; freeze the rules; single run on Flights and Rayyan (not opened or scored so far).

### Cost measurement and common interface (D39)

**Why.** Our scores are below the base paper, so cost is the advantage to measure first. The evaluator must work for systems other than ours.

**What.** `cell_detection.py` now grades any `System` (a function from table to cells, with its labelled rows, model and GPU), or a CSV of cells from another program. It reports seconds (median of 3), peak memory (separate run), and each rule alone and taken away. No detector rule changed.

| Table | Ours, detection | GIDCL, detection (training + inference) |
|---|---|---|
| Hospital | 0.39 s | 388 s + 16 s |
| Beers | 0.47 s | 866 s + 10 s |

Ours: median of 3 runs on a laptop CPU, peak Python memory at most 2.1 MB. GIDCL: its Table 9, on a server with four RTX3090 GPUs. The machines differ, so compare the order of size only.

**Ablation on development tables.** `dependency` carries Hospital (F1 0.66 to 0.50 without it) and `unit` carries Beers (0.94 to 0.41). Removing `empty` raises Hospital to 0.78 and removing `shape` raises Beers to 0.98: candidates for the accuracy work, not changed yet.

**Still open.** No detector other than our own variants has been run through the evaluator.

### Accuracy work and freeze (D40)

**Why.** False alarms came from three places: `516 patients` against `514 patients` counted as a typo, free text such as beer names judged by shape, and the word `empty`, which is Hospital's normal "no value".

**What.** Four changes in `cell_errors.py` (D40). Variants were compared on Hospital and Beers only.

| Table | Precision | Recall | F1 | F1 before |
|---|---|---|---|---|
| Hospital | 0.93 | 0.97 | 0.95 | 0.66 |
| Beers | 0.97 | 0.99 | 0.98 | 0.94 |

**Read with care.** These are tuned development scores. Removing `empty` and the thresholds were picked by looking at these two tables, so Flights and Rayyan may score much lower. On Beers the shape and typo rules add nothing; on Hospital `dependency` does most of the work (F1 0.66 without it).

**Frozen.** Hash in `experiments/deva/cell_detector_frozen.json`; a test checks it and the scorer refuses the test tables if it differs. Flights and Rayyan have not been opened or scored.

### Single test run on Flights and Rayyan (D41)

`python -m silentguard.evaluation.cell_detection test`, run once with the frozen detector. Report: `experiments/deva/reports/cell_detection_test.json`.

| Table | Precision | Recall | F1 | Blank cells only, F1 | GIDCL F1 | Raha F1 (in GIDCL) |
|---|---|---|---|---|---|---|
| Flights | 0.97 | 0.49 | 0.65 | 0.64 | 0.96 | 0.89 |
| Rayyan | 0.04 | 0.08 | 0.06 | 0.06 | 0.90 | 0.88 |

**The detector does not generalise.** Development F1 was 0.95 and 0.98.

Looked at only after the run, with no change to the detector (headers match and rows line up, so the scorer is not the cause):
- **Rayyan.** 722 of 948 errors are dates with their parts reordered (`4/2/15` should be `2/15/04`); none was found. Most false alarms are cells blank in the clean table too, in `jounral_abbreviation`, `article_language` and `journal_issn`.
- **Flights.** Recall is low on actual times: 390 of 1,558 and 415 of 1,351 found. These are mostly times that look valid but differ from the true one. The `dependency` rule, which should compare sources for one flight, contributes nothing (precision 0.00 alone). A likely reason is that too many values disagree to reach its 90% agreement level; this was not tested.

### Version 2 (D42)

**Why.** Version 1 scored 0.65 and 0.06 on unseen tables.

**What.** `silentguard/checks/cell_errors_v2.py`: blanks judged by how common they are in the column; a plurality can outvote when sources disagree a lot; typo search through an index. Settings chosen on Hospital, Beers, Flights and Rayyan. Frozen in `experiments/deva/cell_detector_v2_frozen.json`.

Development F1 (all four tables are now development tables): Hospital 0.95, Beers 0.98, Flights 0.75, Rayyan 0.13.

**Data check.** The base paper's repository copies of these four tables are identical in text to the ones we used, so those comparisons are on the same data.

### Unseen test on Tax and IMDB (D42), 2026-12-26 and 27

`python -m silentguard.evaluation.cell_detection unseen`. Report: `experiments/deva/reports/cell_detection_unseen.json`. Data in `raw/GIDCL_data/` (local). One run per method, seconds from a single repeat, peak memory not measured.

The run stopped on 26 December before version 1 on IMDB had finished; the cause is not known. On 27 December only that missing score was run, with the same frozen code (both hashes checked), and appended to the report. Do not rerun the `unseen` command: it starts over and overwrites the report. Between the two, the error types in Tax and IMDB were looked at; no detector changed.

| Table | Method | Precision | Recall | F1 | Seconds | GIDCL F1 | Raha F1 (in GIDCL) |
|---|---|---|---|---|---|---|---|
| Tax | version 2 | 0.07 | 0.05 | 0.06 | 373 | 0.98 | 0.80 |
| Tax | version 1 | 0.77 | 0.02 | 0.03 | 411 | | |
| IMDB | version 2 | 0.10 | 0.75 | 0.17 | 473 | 0.88 | 0.32 |
| IMDB | version 1 | 0.12 | 0.67 | 0.20 | 505 | | |

Flagging only blank cells finds no error on either table.

**Neither version carries over to the new tables.**

- About 98% of the Tax errors are in `rate` and `zip` (for example `0.0` against `0`, `01907` against `1907`). In the zip example the "dirty" value looks like the right one. We score the benchmark as published.
- GIDCL's Table 9 gives detection training plus inference of 496 + 477 s on Tax and 1425 + 535 s on IMDB. Ours is slower on these large tables than on the small ones, and the machines differ.
