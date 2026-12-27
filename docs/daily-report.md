# Daily report — DEVA silent-failure evaluation

One file, one section per day, newest at the bottom. Plan: [Final_plan.md](Final_plan.md). Detail and commands: [implementation/09-experiments.md](implementation/09-experiments.md). Choices and reasons: [decisions.md](decisions.md).

**How to update this file:** when a day closes, add or finish its section (what was done, what came out, what is still open). Only write what was checked. Numbers from oracle v0 are first-pass numbers, not headline results, until two people have audited the oracle.

**Status at a glance (2026-12-18)**

| Day | Plan | State |
|---|---|---|
| 1 | Environment, tools on a few tables, probes | Done (caught up 12-18), owners still unnamed |
| 2 | Tracer, logs, 40 base tables, split | Done (caught up 12-18) |
| 3 | Oracle checks C1–C7 | Done, version v0 |
| 4 | Audit of flagged steps | Sheet built; **reviewers have not answered** |
| 5 | Fault injector, injected benchmark | Done: 158 copies |
| 6 | Full tool-level run, breaker off | Done and verified |
| 7 | Buffer: fix crashes and missing records | Done: nothing to repair; checksum gap fixed; `verify.py` added |
| 8–14 | Detector, metrics, trust score, breaker, ablation, agent level, write-up | Not started |

---

## Days 1–3 (planned 15–17 Dec) — caught up on 18 Dec

A check against the schedule found the harness, tracer, oracle and 40-table split already built (first pass on 17 Dec) but several planned items missing. Closed on 18 Dec:

- **Environment record.** `silentguard/deva_eval/env.py` writes `experiments/deva/env.json`: Python 3.13 and library versions, git commit, manifest hash, and a hash check of DEVA's original files (21 of 22 match; the one that differs is our own root `README.md`). DEVA asks for Python below 3.13; the tools are called directly without crewai, so this does not matter at tool level but would for the agent level.
- **Excel input.** The Online Retail `.xlsx` was on disk, but an earlier note said it was not. It is now in the base set as a 20,000-row seeded sample. The oracle reads `.xlsx` (decision D32). Base set: 38 InfiAgent-DABench CSVs, 1 DABStep payments sample, 1 Online Retail sample = 40 tables, split 20 validation / 20 held-out before any fault was injected. Drug Reviews is not on disk and is not in the set.
- **Probe F8 confirmed (controlled input).** An `.xlsx` with a real datetime column: DEVA reports `final_shape` `[60, 3]` but the saved file has 4 columns. The same mismatch also appears naturally on the Online Retail table (reported `[19994, 7]`, saved `[19994, 8]`).
- **Probe F9 found a mismatch.** The preprocessing task asks the LLM for `missing_values_handled`, `transformations_applied` and `dataset_preview`; the tool does not return them. DEVA's regex parser then fills `missing_values_handled` with 0. Feature engineering's keys all match. How an LLM rewrites the report is untested (needs Level B).
- **All-columns-dropped case reproduced** on `DES=+2006261.csv` through the harness: 6 columns become 0, DEVA still says "completed successfully", feature engineering then errors.
- **Re-run of 40 base tables:** 37 finished, 3 crashed, 32 with some harm, 14 silent failures (oracle v0).
- Not re-run: probes P01–P14 on this machine (the earlier log stands as development evidence).

## Day 4 (18 Dec) — audit sheet built, not yet answered

- `silentguard/deva_eval/audit.py` builds `experiments/deva/audit.csv` (committed) and a local evidence file with raw-versus-saved examples (not committed).
- 23 rows from **validation tables only**: 17 harmful flags (C1 10, C2 5, C5 2) and 6 clean controls. Fewer than the plan's 30 because validation has only 17 flags; held-out flags were not used so held-out results cannot shape the oracle (D33).
- Each reviewer answers: is the change harmful? does DEVA's report disclose it? Answers go in separate columns without seeing the other's.
- Seen while building it (for reviewers to judge): invented timestamps where dates were blank (base-01); durations such as `00:00:51` turned into empty numbers (base-03); continuous measurements dropped as "unique/ID" (base-04).
- **Open:** no reviewer has answered, so there is no agreement score or kappa, and the oracle is still v0. Reviewer names are not decided. Kappa code is not written.

## Day 5 (18 Dec) — fault injector and 158 injected copies

- `silentguard/deva_eval/inject.py`, 8 recipes, seeded, base tables never changed (a test checks this). Labels live only in the manifest. Decision D34.
- 158 copies, 79 validation and 79 held-out (inherited from the base table), 47 negative controls:

| Fault | Copies |
|---|---|
| numeric_tokens | 28 |
| duplicates (control) | 24 |
| heavy_tail | 23 |
| constant_col (control) | 23 |
| all_unique_floats | 20 |
| missing_rate | 20 |
| date_swap | 10 |
| date_strip | 10 |

- Only 10 of the 40 tables have a date column, so date results will have wide intervals. Recipes that did not fit a table were skipped, not forced.
- `expected_label` is what the fault was meant to cause. The oracle decides what actually happened.
- Do not re-inject, and do not run `stage.py`, after the Day 6 runs (it rewrites the manifest without the injected rows).

## Day 6 (18 Dec) — full tool-level run, breaker off

Ran DEVA's two tools on all 198 tables (40 base + 158 injected). Oracle v0, **not audited**.

**Run checks (all passed):** 158 of 158 injected tables ran with 0 harness errors; 198 of 198 have `oracle.json`; every `SHA256SUMS` verified; every input hash equals the manifest; DEVA's original files unchanged.

| Set | Runs | Finished | DEVA crashed | Some harm | Silent failure |
|---|---|---|---|---|---|
| Natural base tables | 40 | 37 | 3 | 32 | 14 |
| Injected copies | 158 | 147 | 11 | 137 | 77 |

Raw injected harm mostly reflects damage the base table already had. New harm compared with the same base table:

| Fault | Copies | New harm | New checks |
|---|---|---|---|
| date_swap | 10 | 10 | C3, plus C2/C5 in some |
| numeric_tokens | 28 | 17 | C2 |
| date_strip | 10 | 5 | C2, C5 |
| all_unique_floats | 20 | 6 | C1 |
| missing_rate | 20 | 3 | C1 |
| duplicates (control) | 24 | 1 | C1 |
| constant_col (control) | 23 | 0 | none |
| heavy_tail | 23 | 0 | none (oracle v0 has no check that counts clipping as harm, so this is an oracle limit) |

Date, token and date-strip damage can never be "disclosed": DEVA's report has no field for it (D30). The 14 crashes are DEVA's own loud errors (10 boolean-column subtraction, 4 "no columns to parse"); none are harness errors.

## Day 7 (18 Dec) — buffer day, done

- **No crashed or missing runs to repair.** All 198 runs have complete records; nothing needed re-running.
- **New `verify.py`** (`python -m silentguard.deva_eval.verify`): checks each run has its four files, every hash matches, the input matches the manifest, finished runs have both saved files. First pass: 198 of 198 fine.
- **Gap found and fixed.** `SHA256SUMS` was written before `oracle.json`, so the oracle's labels were not hash-protected. The oracle now rewrites the checksums after writing `oracle.json`, and `verify.py` requires it. The oracle was re-run over the 198 saved runs (no DEVA calls) to add the missing hashes. Totals are identical to Day 6: base 40 runs, 32 with harm, 14 silent; injected 158 runs, 137 with harm, 77 silent.
- Timing note: the slowest runs are Online Retail `.xlsx` copies (up to about 9.5 minutes for one).
- **Result:** `verify.py` after the re-run: 198 of 198 fine, with `oracle.json` now covered by every `SHA256SUMS`. 82 tests pass. No DEVA file changed. Day 7 closed; nothing was left to repair, so no run was repeated.

## Day 8 (19 Dec) — detector v1, in progress

- Audit sheet grown from 23 to 30 rows with 7 flags from injected validation copies. Reviewers have not started.
- Built `detector.py` (serious and minor rules for C1-C5, no labels) and `thresholds.yaml`; the tracer has an optional step hook. Replayed the 99 validation runs; held-out untouched.
- Validation agreement with oracle v0: C1 recall 0.98, C2 0.40, C3 1.00, C5 1.00, precision 1.00 everywhere, C4 no cases. Agreement is partly by construction because the rules mirror the oracle.
- The C2 misses (21) are time-like text turned into numbers, not empty cells: an oracle question for the audit, not tuned away (D35).
- Not done today: trust score, breaker, C6/C7 rules, threshold freeze. 90 tests pass; `verify.py` 198 of 198.

## Open items across all days

1. Name the workstream owners and the two audit reviewers (people decisions).
2. Reviewers fill in `audit.csv`; then agreement, kappa, fix oracle rules, freeze oracle version.
3. ~~Add flags from injected copies to the audit sheet~~ Done on Day 8 (30 rows). Also ask reviewers whether time-text turned into numbers counts as C2.
4. Day 8 onward: detector, metrics with confidence intervals, trust score, breaker, ablation, agent level (needs an LLM), write-up.
5. Re-run P01–P14 on this machine; Drug Reviews table is not on disk.

## 26 Dec — paper plan and first comparable result

- Professor: one journal base paper, comparable metrics and methods, wrap up quickly. Any conference is acceptable.
- Chose GIDCL as base paper (proposed) and wrote [final-paper-plan.md](final-paper-plan.md).
- Built a label-free cell error detector and its scorer. Development tables: Hospital F1 0.66, Beers F1 0.94 (tuned on these, so not test results). GIDCL reports 0.98 and 0.99.
- Flights and Rayyan are kept unopened for one final run.
- The evaluator now grades any cell-level detector and measures cost: under 0.5 s per development table, against 398 s and 876 s of detection time in GIDCL (different hardware). DEVA is now optional (D39).
- Improved and froze the detector (D40). Development F1: Hospital 0.95, Beers 0.98 (tuned on these tables). Test run not done yet.
- Single test run: Flights F1 0.65, Rayyan 0.06, against 0.96 and 0.90 for GIDCL. The rules do not carry over to unseen tables (D41).
- Built version 2, developed on those four tables, froze it, and started one run on Tax and IMDB (D42).

## 27 Dec — unseen results and two papers

- The 26 Dec unseen run had stopped before version 1 on IMDB; ran that one score with the same frozen code.
- F1 on Tax: 0.06 (version 2), 0.03 (version 1), against 0.98 for GIDCL. On IMDB: 0.17 and 0.20, against 0.88. Neither version carries over to new tables.
- Built the circuit breaker (D44). On 99 validation runs it halted 28 of 37 silent failures and no clean run (answer key unaudited; the zero is largely by construction). It stopped 68 runs in all, 40 of them for harm DEVA had already disclosed.
- Rechecked the 108 saved dev, test and seen scores: all reproduce. 107 tests pass.
- Two studies (D43): DEVA with base paper Kumar, cell detection with GIDCL. One paper or two is not decided, and the professor has not yet confirmed.
- Added breaker off/on intervals (D45): silent failures delivered fall from 6 to 2 of 20 natural runs and from 31 to 7 of 79 injected runs, but delivery falls from 85% to 35% and from 86% to 25%. Validation only, answer key unaudited.
- Fixed a bug that could have moved reviewers' audit answers to the wrong rows. No answers had been entered.
- Drafted the DEVA paper's method and results ([deva-paper-draft.md](deva-paper-draft.md)) and listed two statements to fix in the literature review ([literature-review-corrections.md](literature-review-corrections.md)).
- Timed the tools ten times per mode. With the breaker and no halt they take about 4.5 times as long (about 0.4 s more per table), mostly from tracing.
