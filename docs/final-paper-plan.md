# Final paper plan

Written 2026-12-26. Replaces the scope of [Final_plan.md](Final_plan.md) for the conference paper. **Professor's approval is still needed** (base paper, two new datasets sources, narrower title).

**Since 2026-12-27 (D43) there are two studies; one paper or two is not decided.** This plan is for cell detection. E2 and E3 below belong to the DEVA study, which has base paper Kumar (*Information*, 2026).

## 1. The paper in one line

Silent data errors in automated data preprocessing: detect them without a GPU, an LLM or labelled rows, and measure how much a preprocessing tool (DEVA) adds or hides.

Working title: **Detecting Silent Data Errors in Automated Data Preprocessing Pipelines**. Any conference is acceptable (user, 2026-12-26).

## 2. Base paper

M. Yan, Y. Wang, Y. Wang, X. Miao, J. Li, "GIDCL: A Graph-Enhanced Interpretable Data Cleaning Framework with Large Language Models", *Proceedings of the ACM on Management of Data* 2(6), 2024. DOI [10.1145/3698811](https://doi.org/10.1145/3698811). A journal; venue checked in Crossref on 2026-12-26.

| Comparable in | GIDCL | Ours |
|---|---|---|
| Task | Find the wrong cells in a table | Same |
| Data | Hospital, Flights, Beers, Rayyan (also Tax, IMDB) | The same four |
| Metrics | Precision, recall, F1 per cell; runtime | Same |
| Method | LLM + language model + graph network, 20 labelled rows, 4 RTX3090 GPUs | Plain rules and table statistics, no labels, CPU |

## 3. Published numbers we compare against

Error detection, precision / recall / F1, copied from GIDCL Table 3. We did not rerun them.

| Method | Hospital | Flights | Beers | Rayyan |
|---|---|---|---|---|
| GIDCL | 1.00 / 0.95 / 0.98 | 0.96 / 0.95 / 0.96 | 0.99 / 0.99 / 0.99 | 0.84 / 0.98 / 0.90 |
| GIDCL offline model | 0.96 / 0.90 / 0.93 | 0.96 / 0.95 / 0.96 | 0.99 / 0.97 / 0.98 | 0.76 / 0.94 / 0.84 |
| Raha (as reported there) | 0.96 / 0.67 / 0.79 | 0.85 / 0.93 / 0.89 | 1.00 / 1.00 / 1.00 | 0.88 / 0.88 / 0.88 |

**Expect to score lower than GIDCL.** The claim is what can be reached with no labels, no model and no GPU, and where that fails. Other papers report different Raha numbers, so always name the source.

Differences to state in the paper: GIDCL uses 20 labelled rows and we use none; we have not confirmed whether it scores those rows; our numbers count every cell.

### Our development scores (frozen detector, tuned on these tables, not test results)

| Table | Precision | Recall | F1 |
|---|---|---|---|
| Hospital | 0.93 | 0.97 | 0.95 |
| Beers | 0.97 | 0.99 | 0.98 |

### Our test scores (single run, 2026-12-26)

| Table | Precision | Recall | F1 | Blank cells only, F1 | GIDCL F1 | Raha F1 (in GIDCL) |
|---|---|---|---|---|---|---|
| Flights | 0.97 | 0.49 | 0.65 | 0.64 | 0.96 | 0.89 |
| Rayyan | 0.04 | 0.08 | 0.06 | 0.06 | 0.90 | 0.88 |

The detector does not carry over to unseen tables: it is no better than flagging blank cells. Report this as it is.

### Unseen scores (Tax and IMDB, both versions frozen, one run each)

| Table | Version 2, P / R / F1 | Version 1, P / R / F1 | GIDCL F1 | Raha F1 (in GIDCL) |
|---|---|---|---|---|
| Tax | 0.07 / 0.05 / 0.06 | 0.77 / 0.02 / 0.03 | 0.98 | 0.80 |
| IMDB | 0.10 / 0.75 / 0.17 | 0.12 / 0.67 / 0.20 | 0.88 | 0.32 |

Version 2 was developed on Hospital, Beers, Flights and Rayyan (F1 0.95, 0.98, 0.75, 0.13 there, so not test scores). Neither version carries over. Run details: record 04.

### Cost (measured 2026-12-26, development tables)

| Table | Ours, detection | GIDCL, detection (training + inference) |
|---|---|---|
| Hospital | 0.39 s | 388 s + 16 s |
| Beers | 0.47 s | 866 s + 10 s |

Ours: median of 3 runs on a laptop CPU, peak Python memory at most 2.1 MB. GIDCL: its Table 9, on a server with four RTX3090 GPUs. The machines differ, so compare the order of size only.

## 4. Data and rules

Files: the `dirty.csv` / `clean.csv` pairs in the [Raha repository](https://github.com/BigDaMa/raha/tree/master/datasets) (Apache-2.0 repository; rights to the underlying data not checked). Local in `raw/Raha_benchmarks/`.

- A cell is an error when dirty and clean differ after Raha's text normalisation (unescape, collapse spaces, trim).
- **Version 1:** developed on Hospital and Beers, tested on Flights and Rayyan. **Version 2:** developed on those four. **Unseen test for both:** Tax and IMDB, from the GIDCL repository, local in `raw/GIDCL_data/`.
- The detector reads only the dirty table. `clean.csv` is read only by the scorer.
- Do not open the Flights or Rayyan files by hand or score them until the detector is frozen. Run them once.
- This Flights table (2,376 rows) is not our AutoVal Flights data.

## 4a. The evaluator

The evaluator does not depend on the system it grades (D39). A system takes a dirty table and returns the cells it thinks are wrong. It reports precision, recall, F1, seconds, peak memory, labelled rows, model and GPU. A program in any language can be graded from a `row,column` CSV file. We may say "any cell-level error detector", not "any system". Before claiming even that, run at least one detector that is not ours through it.

## 5. Experiments

| | Question | Compared with | State |
|---|---|---|---|
| **E1** | How well do label-free rules find wrong cells? | GIDCL, Raha (published); empty-cells-only (ours) | Run on all six tables; write-up open |
| **E2** | How often does DEVA damage a table and report success? | Step detector vs audited oracle | Built, unaudited (record 09) |
| **E3** | Given the four dirty tables, how many errors does DEVA fix, leave unreported, or make worse? | Clean tables | Not started |

E1 is now the main experiment (D39). E2 and E3 are optional: DEVA is one possible test subject, not the centre of the paper.

## 6. Order of work

| # | Task | Who | Done when |
|---|---|---|---|
| 1 | Professor approves base paper and scope | Team | Answer recorded in decisions.md |
| 2 | Data, scorer, detector v0 on development tables | Agent | Tests pass, development scores saved |
| 3 | Improve the detector on Hospital and Beers; record each rule's effect (ablation) | Agent | Rules frozen with file hash |
| 4 | Single run on Flights and Rayyan | Agent | Table of section 3 filled in |
| 5 | E3: run DEVA on the four dirty tables | Agent | Counts per table |
| 6 | Two people fill in `experiments/deva/audit.csv` | Team | Agreement and kappa reported |
| 7 | E2 held-out run with frozen thresholds | Agent | Precision, recall, F1, confidence intervals |
| 8 | Write the paper | Team and agent | Every number traced to a saved file |

Steps 2-5 need no one else. Step 6 cannot be done by an agent.

## 7. Dropped from this paper

KramaBench, DABStep, DA-Code, AutoVal experiments; the LLM-agent level; the circuit breaker and entropy trust score (kept as future work). The earlier title must not be used without them.

## 8. What we may and may not claim

- May: "evaluated on the same public datasets and metrics as GIDCL".
- May: the measured scores, including where they are far below.
- May not: "outperforms" unless the number is higher on that dataset.
- May not: "real-time", "agentic" or "circuit breaker" results, since none are measured here.
