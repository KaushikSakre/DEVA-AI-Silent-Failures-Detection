# Project checklist

`[x]` done and verified · `[ ]` not done · **(team)** needs a person · **(key)** needs LLM access

Phase details and exit tests are in [PLAN.md](PLAN.md).

## Already done
- [x] DEVA architecture, data-flow and failure-surface reports
- [x] Original DEVA file hashes recorded (`experiments/baseline/`)
- [x] Deterministic defect probes on the unmodified tools
- [x] Verification of dataset candidates (`reports/dataset_verification.csv`)
- [x] Download and preprocessing of nine datasets
- [x] Assignment 3 document and code notebook

## Phase 0 — Close Assignment 3
- [x] Submitted (reported by the user on 2026-12-11)

Not done by an agent, and no longer needed for submission: re-running the three removed datasets, rebuilding the ZIP, executing the notebook, adding Airbnb. Re-run a dataset only when a later phase needs it.

## Phase 1 — Environment and DEVA baseline
- [x] **(team)** Choose provider: Groq and/or Gemini
- [ ] **(team)** Choose models and budget
- [x] **(team)** Provide API keys in `.env` (never commit it)
- [x] Tidy the folder and write `.gitignore`
- [x] **(team)** Create the new repository and make the first commit
- [ ] Create a virtual environment and install `requirements.txt` (tools currently run under Python 3.13 with a CrewAI stand-in)
- [ ] **(key)** Run unmodified DEVA end to end; save prompts, tool outputs, answers, cost
- [ ] **(key)** Check whether the LLM's reported statistics match the tool output

## Phase 2 — Evaluation harness (can start now)
- [x] Write the evaluation design (`docs/evaluation-design.md`)
- [x] Write the evaluation architecture (`docs/evaluation-architecture.md`)
- [x] Record types with tests
- [x] Add `experiments/runs/` to `.gitignore`
- [ ] **(team)** Approve the evaluation design (decision D13)
- [x] Define the run-record format
- [ ] **(team)** Check the answer key for every failed task before counting it
- [x] InfiAgent-DABench scorer wired in and tested with gold and wrong answers
- [x] DABStep scorer wired in and tested on the 10 dev tasks
- [ ] KramaBench metrics wired in and tested
- [ ] DA-Code evaluators wired in and tested
- [x] Detector metrics (ROC AUC, precision, recall, confusion matrix)
- [x] Silent-error, non-delivery and false-stop rates (precision, recall and tests included; ROC AUC still to do)

## Phase 3 — Corruption detection (can start now)
- [ ] Explain the Flights record-count gap (776,067 vs 147,640)
- [ ] Build per-batch statistics for Flights and FBPosts
- [ ] Reproduce AutoVal's kNN baseline with its rolling protocol
- [ ] Add our signals and compare
- [ ] Add AutoVal results to `reports/`

## Phase 4 — Baseline analyst agent
- [x] Code-running agent with code guard and step limit (not a true sandbox)
- [ ] **(key)** InfiAgent-DABench baseline
- [ ] **(key)** DABStep baseline
- [ ] Download DA-Code source data
- [ ] **(key)** DA-Code baseline
- [ ] Download the rest of the KramaBench data
- [ ] **(key)** KramaBench baseline

## Phase 5 — Failures and taxonomy
- [ ] Error analysis: read at least 100 baseline traces and count first failures
- [ ] Write the taxonomy with one example per category
- [ ] **(key)** Collect natural failures (Mode A)
- [ ] **(team)** Two people label a shared sample; compute agreement
- [ ] Build injected faults with clean twins (Mode B)

## Phase 6 — Typed operators and checks
- [ ] Evidence-record format
- [ ] Operators
- [x] First validation checks (DEVA steps; lost conversions in agent code)
- [ ] Severity levels, and checks for filtering, grouping and joins
- [x] Tests: P01–P11, P13, P14 flagged, clean controls not flagged (P12 not visible from tables)

## Phase 7 — Trust monitor and circuit breaker
- [ ] Read and verify Liu 2026; write the signal definition
- [ ] Check-count baseline monitor
- [ ] Entropy / trust-margin monitor
- [ ] Circuit breaker with bounded repair
- [ ] Fix thresholds on development data only

## Phase 8 — Experiments
- [x] Draft the [two-week DEVA paper plan](two-week-paper-plan.md)
- [x] Final plan, Day 8 (started): audit sheet now 30 rows; `detector.py` v1 (C1-C5) and `thresholds.yaml`; validation scored (D35). Trust score, breaker, C6/C7 and tuning still open
- [x] Final plan, Day 7: buffer; nothing to repair; `verify.py` added; oracle labels now covered by `SHA256SUMS`
- [x] Final plan, Day 6: all 198 tables run with breaker off (158 injected, 0 harness errors); oracle v0 on all; logs and `SHA256SUMS` verified (record 09). Oracle still unaudited
- [x] Final plan, Day 5: fault injector, 158 injected copies and manifest (D34); not yet run through DEVA
- [x] Final plan, Day 4: audit sheet built (23 rows, validation only). **Reviewers have not filled it in yet**
- [x] Final plan, Day 1-3 catch-up: `env.json`, Online Retail `.xlsx` added, F8 confirmed and F9 mismatch found on controlled inputs (record 09)
- [x] Final plan, Level A first pass: 40 base tables staged, tracer, harness and oracle v0 built, run with breaker off (record 09)
- [ ] **(team)** Two people audit 30 flagged steps; fix the oracle (Final_plan day 4)
- [x] Fault injector and 158 injected copies; negative controls (D34)
- [ ] Detector severity levels, entropy trust score evaluation, circuit breaker on vs off, metrics and `verify.py`
- [ ] Level B agent-level run (needs an LLM)
- [x] **(key)** Pilot on a small task sample (20 DABench tasks, about 2,000 tokens each)
- [ ] **(team)** Fill in verdicts for the 9 failures in `experiments/runs/pilot-a0/review.md`
- [x] Batch 2: 50 tasks (41/50 official; 1 clear agent error found)
- [ ] **(key)** Run configurations A0–A4 with repeats
- [ ] Statistical tests and confidence intervals
- [ ] Result tables and figures generated by script

## Paper: comparison with GIDCL ([final-paper-plan.md](final-paper-plan.md))
- [x] Journal base paper found and final paper plan written
- [ ] **(team)** Professor approves base paper, extra tables and narrower title (D36-D38)
- [x] Data, scorer and detector v0 on Hospital and Beers
- [x] Cost measurement, ablation and a common interface for any cell-level detector
- [ ] Grade a detector that is not ours through the same interface
- [x] Improve accuracy on Hospital and Beers, then freeze the detector
- [x] Single test run on Flights and Rayyan (F1 0.65 and 0.06)
- [x] Version 2 frozen and both versions run on unseen Tax and IMDB (F1 0.06 and 0.17 for version 2)
- [ ] Write the cell-detection paper
- [ ] Run DEVA on the four dirty tables (E3)

## Paper: DEVA silent damage and circuit breaker (D43)
- [ ] **(team)** Professor confirms Kumar as base paper; team decides one paper or two
- [ ] **(team)** Two reviewers fill in `experiments/deva/audit.csv` independently
- [ ] Freeze the answer-key rules and thresholds after the review
- [x] Build the circuit breaker; test on validation tables (28 of 37 silent failures halted, 68 of 99 runs halted; answer key unaudited)
- [x] Breaker off/on tables with intervals (`metrics.py`, validation only)
- [x] Timing: ten repetitions, paired tests (about 4.5 times the time when not halted)
- [x] Draft of method, validation results and limits ([deva-paper-draft.md](deva-paper-draft.md)); not ready to submit
- [ ] One run on the held-out tables, then write up

## Phase 9 — Integration and write-up
- [x] Prepare a presenter guide for the eight menu options and final evaluation plan
- [x] Prepare the live presentation menu with optional fresh Groq answers and separate logs
- [x] Add Windows demo launcher, offline evidence report and saved/live text logs
- [x] Prepare a one-page class progress draft from saved results
- [x] Add screenshots of saved evidence and verify the date loss on question 450
- [x] Capture actual console commands and outputs for the class PDF
- [x] Verify all training table warnings and capture the original preprocessing success message
- [x] Include the preliminary review of all nine pilot misses in the terminal appendix
- [x] Separate reproduced DEVA defects, code findings and untested risks in the terminal appendix
- [x] Capture implemented modules, all nine test groups and offline verification in the full class appendix
- [ ] Evidence log and breaker status in the Streamlit app
- [ ] Reproduction instructions, tested by a second person
- [ ] Final report or paper
- [ ] Licence check before sharing anything

## Log
| Date | What changed |
|---|---|
| 2026-11-14 | Analysis, dataset verification, preprocessing and Assignment 3 document completed |
| 2026-12-11 | Cleanup: removed raw ZIPs, submission ZIP, three processed datasets, old report builder, paper copies |
| 2026-12-11 | Added `docs/` with agent notes, plan and checklist |
| 2026-12-11 | Tidied for the new repository: `coursework/`, `notebooks/`, new README and `.gitignore`, removed DEVA snapshot copy; added decisions, literature and implementation records |
| 2026-12-11 | Merged the two `AGENTS.md` files into one at the project root; added project structure |
| 2026-12-11 | Assignment 3 submitted; phase 0 closed |
| 2026-12-11 | Created `silentguard/` (folder descriptions only, no code) |
| 2026-12-11 | Reviewed four evaluation videos; added the proposed evaluation design |
| 2026-12-11 | Added findings from the evals FAQ, Anthropic's article and arXiv:2601.08778 |
| 2026-12-11 | Added findings from the waku-agent video and code |
| 2026-12-11 | Added the proposed evaluation architecture and next steps |
| 2026-12-11 | Built the evaluation core: records, DABench adapter and official scorer, measures, 22 tests |
| 2026-12-11 | Built the plain agent and runner; 20-task pilot: 17/20 by the official scorer, none of the 3 failures a clear agent mistake |
| 2026-12-11 | Batch 1 review of the 20 answers: added second score and review file; found unchecked values and two doubtful passes |
| 2026-12-11 | Batch 2: 50 tasks run; first verified natural silent error (dabench-450) |
| 2026-12-11 | First checks: DEVA defects flagged; DEVA emptied one real table; replay caught dabench-450 with 2 false alarms |
| 2026-12-11 | Added the DABStep scorer, confusion matrix and ROC AUC; live DEVA app moved to the last step |
| 2026-12-15 | Planned the DEVA study and checked split sizes and pilot record counts. Experiment runs remain open. |
| 2026-12-16 | Prepared class evidence as a local PDF and PNG using the pilot and DEVA tool records. |
| 2026-12-16 | Added a three-page evidence appendix and reproduced the loss of 5,280 dates. |
| 2026-12-16 | Replaced formatted excerpts in the preferred draft with four Windows console captures. Reproduced six-column loss and passed 14 DEVA checks. |
| 2026-12-16 | Rechecked 30 training tables and added the 29 warnings and file-level success message to page 4. |
| 2026-12-16 | Matched all nine official misses to the preliminary review and captured the terminal breakdown for page 5. |
| 2026-12-16 | Checked all 15 probe IDs against the report and added two terminal captures to page 6. |
| 2026-12-16 | Verified 60 tests, 20 baseline hashes and 50 pilot grades. Packaged 28 terminal captures in a 15-page PDF and a separate PNG archive. |
| 2026-12-16 | Added a local class demo with 28 embedded screenshots, detailed saved results and separate live checks for date and column loss. |
| 2026-12-16 | Made the live demonstration the first menu choice. The presenter will run the updated version in class. |
| 2026-12-17 | Prepared the 13-page presenter guide with live output explanations, questions and final-plan terminology. |
| 2026-12-17 | Read Final_plan.md and all records. Wrote `docs/presentation-summary.md`: what is done, why, where to look, how to show it, logs. No experiment run. |
| 2026-12-17 | Checked the presentation numbers against saved files (60 tests, 41/50 pilot, 14/15 probes, 29 WARN + 1 STOP tables, 3 warned answers). All matched. No experiment rerun. |
| 2026-12-17 | Added plain-language comments to six core files in `silentguard/` (checks, evidence, DEVA tools, analyst, replay, runner). Comments only, no logic change; 60 tests pass. |
| 2026-12-17 | Added plain-language comments to the remaining own code (records, metrics, graders, datasets, agent client and code runner, `show_progress.py`, `deva_probe.py`). Comments only; 60 tests pass. `third_party/` and `deva_ai/` untouched. |
| 2026-12-17 | Final plan started: `silentguard/deva_eval/` (stage, tracer, harness, oracle), manifest of 40 base tables, 12 tests. First pass on 40 tables, oracle v0 unaudited: 37 finished, 3 crashed, 13 silent failures. Decisions D28-D31. |
| 2026-12-18 | Day 1-3 catch-up: added `env.py`, `probes.py` (F8, F9), Online Retail `.xlsx` to the base set (D32), `.xlsx` support in the oracle; reran 40 tables; 74 tests pass. Audit and owners still open. |
| 2026-12-18 | Day 4: `audit.py` builds `audit.csv` (17 flags + 6 clean controls on validation tables) and a local evidence file. Awaiting two reviewers (D33). |
| 2026-12-18 | Day 5: `inject.py`, 158 injected copies (8 recipes, 47 negative controls), manifest with `base_id`; 81 tests pass. Not yet run through DEVA. |
| 2026-12-18 | Day 6: ran the 158 injected tables and the oracle on all 198 runs. 147 finished, 11 crashed (copies of tables that already crashed). New harm vs base: date_swap 10/10, numeric_tokens 17/28. Checksums and input hashes verified. Oracle v0 unaudited. |
| 2026-12-18 | Day 7: all 198 runs inspected, none missing. Added `verify.py` (198 of 198 fine) and put `oracle.json` under `SHA256SUMS`; oracle re-run totals unchanged; 82 tests pass. |
| 2026-12-19 | Day 8: audit sheet grown to 30 rows; `detector.py` v1 with step hook in the tracer; validation-only replay: C1 recall 0.98, C2 0.40 (time-text conversion, an oracle question), C3 and C5 1.00, no false alarms; 90 tests pass. Decision D35. |
| 2026-12-26 | Base paper changed to GIDCL (proposed); wrote `final-paper-plan.md`; built cell-level detector and scorer. Development only: F1 0.66 Hospital, 0.94 Beers; 98 tests pass. |
| 2026-12-26 | Evaluator now grades any cell-level detector and reports cost and ablation (D39). 99 tests pass. |
| 2026-12-26 | Detector improved and frozen (D40). Development F1: Hospital 0.95, Beers 0.98. Test tables not run. |
| 2026-12-26 | Test run of the frozen detector: F1 0.65 Flights, 0.06 Rayyan, no better than flagging blank cells (D41). |
| 2026-12-26 | Version 2 frozen (D42) and run on unseen Tax and IMDB; the run stopped before version 1 on IMDB. |
| 2026-12-27 | Built the tool-level breaker and ran it on validation tables (D44). Ran the missing score and recorded the unseen results: neither version carries over. Two studies (D43); one paper or two not decided. |
| 2026-12-27 | Added breaker off/on intervals (D45), timing script, DEVA paper draft, literature-review corrections; fixed how `audit.py` keeps reviewers' answers. |
