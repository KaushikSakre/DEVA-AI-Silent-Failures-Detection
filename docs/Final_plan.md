# Final Two-Week Testing and Evaluation Plan for DEVA

**Project:** Real-Time Detection of Fail-Plausible Silent Errors Using Evidence-Preserving Typed Operators and Entropy-Driven Circuit Breaking in Autonomous Agentic Data Analytics Pipelines

**Group:** Beyond Tokens

**Plan window:** 15–28 December 2026 (14 days; if work starts on 16 December, merge Day 1 into Day 2)

**Core system under test:** DEVA (`deva_ai/`) — original files remain unchanged

**Working title of the evaluation:** DEVA Silent-Failure and Disclosure-Gap Evaluation

---

## 1. What This Plan Does

This final plan combines the strongest parts of the two earlier drafts:

- **From the new research plan:** the real-table + injected-fault benchmark, the **disclosure gap** measure, oracle checks C1–C7, failure hypotheses F1–F9, validation/held-out split, severity-levelled detector, entropy-based trust score, circuit-breaker ablation, concrete module layout and dated 14-day schedule.
- **From the earlier DEVA evaluation plan:** strict separation of runtime inputs and labels, controlled micro-probes for known defects, a hash-verifiable paper trail, model/provider-agnostic LLM evaluation, human-review agreement, confidence intervals and paired tests, and a clear success/silent-error/caught/non-delivery taxonomy.
- **Deliberate cuts:** the standalone 30-case synthetic benchmark from the earlier plan is compressed into a small micro-probe layer; insight-narrative evaluation and AutoVal real-corruption tests move to optional stretch work. The core two weeks stay focused on the tool level and a small agent-level check.

### Work levels

| Level | What runs | Needs an LLM? | Priority |
|---|---|---|---|
| **A. Tool level** | `DataPreprocessingTool` and `FeatureEngineeringTool` directly on about 40 real tables plus injected-fault copies | No | **Must do** |
| **B. Agent level** | Full `DevaAi` crew on 10–12 tables; compare agent report and UI parsing with saved files | Yes; provider/model left open | **Should do** |
| **C. Detector and breaker** | Rule-based detector, severity levels, entropy trust score, circuit-breaker wrapper; breaker off vs on | No | **Must do** |
| **D. Real corruption (stretch)** | FBPosts dirty/clean pairs and Flights day files through DEVA | No | Stretch only |

**Never cut:** Level A and Level C tool-level evaluation.  
**Cut first if behind:** Level B agent runs down to 6 tables, then the breaker ablation on injected faults only; stretch Level D and narrative checks are optional.

---

## 2. System Under Test and Hypotheses to Confirm

DEVA is a sequential CrewAI pipeline with three agents (ingestion, preprocessing, feature engineering), each wrapping a deterministic pandas tool. The tools perform the transformations; the LLM re-writes tool JSON into reports that the Streamlit app parses with regexes. The insight page adds deterministic statistics/plots plus a second LLM narrative.

The new research plan lists these code-derived hypotheses. They are **not results yet** and must be confirmed on real tables or controlled probes before any claim is made.

| ID | Failure point | Where | Why it can be silent |
|---|---|---|---|
| **F1** | Columns dropped as "unique/ID" when `nunique() == len(df)` | `_drop_irrelevant_columns` | Any all-distinct continuous column (e.g., price) can be removed |
| **F2** | Special characters stripped from every text column | `_clean_categorical_columns` | Runs before date inference; `2020-01-02` becomes `20200102`; also harms numeric/date-like text |
| **F3** | Numeric conversion with `errors='coerce'`, kept if over 80% parse | `_convert_numeric_columns` | Up to 20% non-numeric entries become NaN and then get imputed |
| **F4** | Date parsing with `errors='coerce'`, kept if over 80% parse | `_infer_datetime_columns` | Day/month order is guessed; unparsed dates become NaT |
| **F5** | Missing dates filled forward/backward or by median; otherwise rows dropped | `_handle_missing_values` | Invents dates or removes rows while reporting "missing values handled" |
| **F6** | Numeric NaN filled with mean, median or group median | `_handle_missing_values` | Reduces variance; a column that is 70% missing can still be kept and filled |
| **F7** | All numeric columns with more than 5 distinct values clipped at 1.5×IQR | `_handle_outliers` | Real large payments/prices are altered; only a count is reported |
| **F8** | Reported `final_shape` columns equal numeric + categorical feature counts, not actual saved columns | `feature_engineering_tool.py` | Datetime columns can stay in the file but not be counted. Existing probe P10b did **not** reproduce this on a CSV case, so verify it specifically on an XLSX/datetime case before claiming it |
| **F9** | LLM re-writes tool JSON to task key names; app falls back to regex extraction | `tasks.yaml`, `utils.py` | Missing/misnamed fields become 0 or blank without an error |

### Micro-probe layer (use existing repo work)

The repository already has deterministic probes P01–P14 in `experiments/deva_probe.py` and `experiments/logs/deva_probe_results.json`. Use those as controlled micro-probes to confirm which failure points are real, then add only the missing checks:

- F8 on an `.xlsx` table with a datetime column (verify reported shape vs saved file).
- F9 contract check: compare tool JSON keys with `tasks.yaml` required keys and the parser output.
- The existing P01–P14 probe results count as development evidence, not a natural failure rate on real data.

---

## 3. Data and Benchmark Design

### 3.1 Main real tables

Use about **40 single-table inputs**, not question-answering benchmark tasks. DEVA reads CSV and XLSX only; convert TSV files to CSV first.

Sources:

- **InfiAgent-DABench** CSV tables (main set; single tables close to DEVA's input).
- **UCI Online Retail** (`.xlsx`; exercises Excel input).
- **DABStep payments** (CSV sample; large, heavy-tailed amounts, missing values).
- **Drug Reviews** (CSV sample; text-heavy columns with missingness).

Rules:

- Target 40 base tables; freeze the exact source list in `manifest.csv`. If fewer are available, use the actual count and record it; do not pad or fabricate tables.
- For tables over 20,000 rows, take a seeded random sample (40,000 max) and record the exact sample rule and seed in the manifest.
- No raw table data is committed to git. Only file hashes, source names, dimensions, sampling rule and licence notes go into the manifest.
- Licence note: InfiAgent-DABench Apache-2.0; DABStep and Online Retail CC BY 4.0; Drug Reviews licence unconfirmed — keep local and do not redistribute.
- Split **before injection**: 20 base tables validation, remaining base tables held out (target 20/20). Stratify by source, row count and column types; record split in `manifest.csv`. All injected copies inherit their base table's split.

### 3.2 Fault injection

For each base table, generate injected copies using deterministic recipes and record them in `manifest.csv` (`table_id`, `base_table`, `split`, `fault`, `rate`, `seed`, `file_sha256`, `expected_label`, `negative_control`).

| Fault recipe | How to inject | Related hypothesis | Notes |
|---|---|---|---|
| `date_swap` | Rewrite dates with mixed day/month order (some `DD/MM/YYYY`, some `MM/DD/YYYY`) | F4 | Positive fault |
| `numeric_tokens` | Replace 5%, 15% or 30% of a numeric column with tokens such as `N/A`, `1,200`, `$12` | F3 | Positive fault |
| `all_unique_floats` | Add a continuous float column with distinct values | F1 | Positive fault |
| `date_strip` | Store dates as `YYYY-MM-DD` text | F2 | Positive fault |
| `heavy_tail` | Multiply 2% of a numeric column by 50 | F7 | Positive fault |
| `missing_rate` | Blank 10%, 30%, 60% or 80% of a column | F5/F6 | Positive fault |
| `constant_col` | Add a one-value column | F1/negative control | Should be dropped cleanly; tests detector false alarms |
| `duplicates` | Repeat 5% of rows exactly | Duplicate handling/negative control | Exact duplicates may legitimately be removed; tests severities |

Aim for about 150 injected copies in total (roughly 4–6 variants per base table, scaled to available time). Keep clean unmodified copies for negative controls. Fault labels and oracle labels stay outside runtime inputs.

Never inject into a table after seeing held-out results. Freeze injected files and labels before Day 6.

### 3.3 Controlled micro-probes

Use the deterministic micro-probes from Section 2 to cover edge cases that the injector does not create:

- continuous all-distinct numeric column dropped as ID;
- leading-zero ZIP codes coerced to numbers;
- category punctuation merging (`C++`, `C#`, `C`, `AT&T`, `ATT`);
- ordinal 1–10 target encoded in lexicographic string order;
- datetime round-trip and `final_shape` reporting;
- task-contract key mismatch (`F9`).

These are unit/confirmation probes, not the headline benchmark.

---

## 4. Evaluation Design

### 4.1 Core measure: disclosure gap

For every tool run, compare three things:

1. **Raw table** (the input actually used).
2. **Saved output file** (`preprocessed/...` or `engineered/...`).
3. **Tool report JSON** (what DEVA says it did).

A **harmful change** is a check C1–C7 below that fails. A harmful change is **disclosed** only when the report shows a correct matching field, count or warning. The **disclosure gap** is:

> Harmful changes found by the oracle minus harmful changes correctly disclosed by DEVA.

The main outcome is **silent failure**:

> The tool returned a success message and the saved output contains at least one harmful change that the report does not disclose.

Report this per table, per fault type and overall. Keep natural/micro-probe results and injected-fault results separate.

### 4.2 Oracle checks C1–C7

The oracle is computed offline from raw table, saved output and report JSON. It uses no answer key from a question-answering benchmark.

| ID | Check | Harmful when |
|---|---|---|
| **C1** | Columns in output vs raw | Any non-ID, non-constant column lost; loss of 50% or more counts as total failure. Use per-table `allowed_drops` for genuine IDs/constant controls |
| **C2** | Non-numeric tokens turned into NaN | Any non-null entry lost in numeric conversion |
| **C3** | Date parse rate before imputation | Below 95%, or day/month swap detected |
| **C4** | Rows lost vs raw minus reported duplicates | More than 1% unexplained row loss |
| **C5** | Special-character stripping in numeric-like or date-like columns | Any harmful change in a column that was numeric-like or date-like |
| **C6** | Reported vs actual fields | Mismatch in `final_shape`, `duplicates_removed`, `columns_dropped`, missing/outliers handled, or saved-file shape |
| **C7** | Actual clipped/imputed values vs reported counts | Actual count differs from reported count |

For injected faults, the manifest supplies the known injected fault label. The oracle records both the expected fault and the actually observed change. Do not assume every injection causes harm; report what actually happened.

### 4.3 Severity levels for the detector

The detector flags steps using the oracle checks, but without access to labels.

- **Serious flags:** C1 columns lost (above allowed-drop threshold), C2 non-null values lost, C3 date parse rate below threshold or day/month swap, C4 unexplained row loss above 1%, C5 harmful text stripping, C6 report mismatch, C7 count mismatch above threshold.
- **Minor flags:** clipping less than 1% of values, imputation less than 5% of a column, exact-duplicate removal (negative control). Minor flags are logged but do not trip the breaker.

The exact thresholds live in `thresholds.yaml`; tune them on validation tables only and write any change and reason in `decisions.md`.

### 4.4 Detector metrics

Report on validation and held-out sets separately, with held-out as the headline result:

- Precision, recall and F1 of serious flags against oracle labels, per step and per run.
- False alarms per clean run and per negative control.
- Detection step index (1–8 preprocessing steps) vs the save step.
- Disclosure-gap table by field (shape, columns, missing, duplicates, outliers).

### 4.5 Entropy trust score

Add a simple, explicitly defined trust score as a research signal. **It is our own working heuristic, not Liu (2026)'s Trust Margin or ADE-PRF definition.**

- Per column, compute normalized Shannon entropy (noisy numeric columns can be quantile-binned first).
- Per step, compute the average information loss across columns before vs after; a dropped column counts as full loss (1.0).
- Record `info_loss` per step and a cumulative trust score (`1 - cumulative loss`, with the formula and clipping fixed in code and `thresholds.yaml` before validation).
- Evaluate whether the trust score separates harmful from clean runs; report AUC/distributions and false alarms at the chosen threshold. If it adds nothing over severity rules, report that negative result honestly.

### 4.6 Circuit breaker

Wrap the traced tool steps with a breaker that raises a custom exception when a serious flag fires or cumulative trust crosses the threshold. The wrapper sits outside `deva_ai/`; original DEVA files remain untouched.

Run every tool-level table in two modes:

- **breaker off (D0 / baseline):** original DEVA, no intervention; flags are computed offline for analysis.
- **breaker on (D1 / wrapped):** detector runs during the trace and halts before saving corrupted output.

Compare:

- silent-failure rate (off vs on);
- caught/halted rate;
- false halts on clean and no-harm runs;
- overhead (extra seconds and rows processed per run).

Freeze thresholds and their file hash before held-out runs.

### 4.7 Agent-level evaluation (Level B)

Run full `DevaAi().crew().kickoff(inputs=...)` on 10–12 real/injected tables (mix clean, defect and mixed cases). Keep the LLM provider/model open until this level is actually scheduled; record whatever model, provider, temperature and prompt hashes are used in `env.json` and `agent_trace.jsonl`.

For each run:

- Save raw task outputs (`tasks_output[i].raw`), parsed output via `parse_json_safely` and the UI-parsed values.
- Compare parsed/reported fields with the saved preprocessing/engineering files and oracle values.
- Log tool arguments, prompt hashes, raw LLM output (local-only), tokens in/out, latency and cost.
- Measure **report fidelity**: matching reported fields ÷ fields compared; list mismatched/invented fields.
- Confirm F9: does the task's required JSON contract survive LLM rewriting and regex parsing?
- If budget allows after the first pass, repeat 3 trials on at least 5 of the tables; otherwise report a single trial and do not claim `pass^k`.

If no LLM access is available, complete Levels A and C and record Level B as blocked — never invent agent results.

### 4.8 Optional stretch (only after core results are frozen)

- **Real corruption track:** convert AutoVal FBPosts/Flights batches to CSV and run through DEVA.
- **Insight-narrative audit:** run the insight page on 6–8 tables and check numeric grounding of the LLM narrative against computed facts; this is a separate optional audit, not part of the core two-week claim.
- **UI browser smoke check:** one screenshot/visible-text capture for each configuration; routine parser capture uses the app's own parser functions.

### 4.9 Statistics and human review

- Bootstrap confidence intervals (by base table) for silent-failure rate, disclosure gap, detector precision/recall and false-alarm rate.
- Paired comparison (McNemar where binary; paired bootstrap otherwise) for breaker on vs off and any other paired configs.
- Holm correction if multiple comparisons are reported.
- Two reviewers independently audit **30 flagged steps** (plus a small clean-control sample) before results are reported. Record verdicts in `audit.csv`; report agreement rate and Cohen's kappa. Fix oracle rules before scoring held-out.
- Human-review agent-level mismatches if Level B runs.

---

## 5. Paper-Trail Logging and Reproducibility

### 5.1 Folder layout

Committed code and small metadata:

```text
silentguard/deva_eval/
  harness.py        # run tools, save steps.jsonl
  tracer.py         # per-step before/after profile + entropy
  oracle.py         # checks C1-C7 -> labels/evidence
  inject.py         # fault injector + manifest writer
  detector.py       # severity rules
  breaker.py        # trust score + halt
  agent_runner.py   # full DevaAi crew run + UI parser capture
  metrics.py        # tables and figures from logs only
  verify.py         # hash/log verification and replay checks
  tests/

experiments/deva/
  manifest.csv      # one row per base/injected table
  env.json          # versions, DEVA commit, model config if used, thresholds hash
  thresholds.yaml   # frozen before held-out runs
  decisions.md      # dated rule changes and reasons
  audit.csv         # two-person audit labels
  reports/          # generated tables and figures
```

Run records with table content are **local-only** under the already-ignored path:

```text
experiments/runs/deva_eval/<run_id>/
  run.json
  steps.jsonl
  oracle.json
  flags.jsonl
  agent_trace.jsonl      # Level B only
  diffs/<step>.csv       # up to 200 changed rows for flagged steps
  SHA256SUMS
```

Do not commit raw tables or row-level diffs. If the licence allows, a small sanitised appendix may be shared later; otherwise keep all run artifacts local and commit only manifests, hashes, aggregate results and reviewer labels.

### 5.2 Log rules

- Use append-only JSONL for event logs and CSV for tables/labels; never edit a log after a run.
- Every record carries `run_id`, `table_id`, `fault_id` (or none), `seed`, `mode` (`breaker_off`/`breaker_on`), `level` (`tool`/`agent`) and UTC timestamp.
- Store input/output paths plus SHA-256 hashes; never log API keys, `.env` contents or secrets. Redact if needed.
- `env.json` records Python, `crewai`, `pandas`, `numpy` and relevant package versions, DEVA commit, prompt/config hashes, model/provider if Level B ran, and the thresholds hash.
- `manifest.csv` holds ground truth metadata for injected faults and the frozen split.
- `thresholds.yaml` is frozen and hashed before held-out scoring; any change must appear in `decisions.md` with the validation table that prompted it.
- `verify.py` must check the hash manifest and prove that `metrics.py` can regenerate the reported tables from saved logs with no new tool or LLM calls.

### 5.3 Key log fields

| Log | One record per | Key fields |
|---|---|---|
| `manifest.csv` | input or injected table | `table_id`, source, split, rows, cols, fault, rate, seed, file hash, expected label, negative control |
| `run.json` | DEVA run | `run_id`, status, duration, saved-file path/hash, tool report JSON verbatim, tokens/latency (Level B), breaker halt reason |
| `steps.jsonl` | tool step | step name, before/after profile (rows, cols, nulls, dtypes), columns lost, cells changed, `info_loss`, cumulative trust, duration |
| `oracle.json` | run | C1–C7 booleans with evidence, harmful count, disclosed count, silent-failure label, oracle version |
| `flags.jsonl` | detector flag | step index, rule ID, severity, observed value, threshold, breaker halt flag |
| `agent_trace.jsonl` | agent task | raw LLM output, parsed result, matched/mismatched fields, tool args, tokens, latency, model/provider/prompt hash |
| `audit.csv` | audited step | run ID, step, reviewer 1/2 labels, final label, note, timestamp |

---

## 6. Implementation Order and Build Notes

1. Use Python 3.10–3.12 (DEVA's `pyproject.toml` requires `<3.13`) and install DEVA's requirements in a clean venv. Record versions.
2. Add `deva_ai/src/deva_ai` to `sys.path` for top-level `tools.*` imports. Do not edit files inside `deva_ai/`; verify original hashes before and after.
3. Build the direct tool harness by calling `DataPreprocessingTool._run(file_path=..., file_name=...)` and `FeatureEngineeringTool._run(...)` and loading the JSON report plus saved files.
4. Add step tracing by wrapping the preprocessing methods (`_convert_numeric_columns`, `_drop_irrelevant_columns`, `_clean_categorical_columns`, `_infer_datetime_columns`, `_handle_missing_values`, `_handle_outliers`) and the feature-engineering steps. Handle the inline duplicate step by comparing row counts around `_preprocess_data`.
5. Implement oracle C1–C7, the fault injector, severity detector, trust score, breaker wrapper and metrics before any held-out run.
6. Add small unit tests with known good and bad examples for every oracle check and for each fault recipe. Test `verify.py` with a changed hash.
7. Build `agent_runner.py` only after the LLM provider/model and access are chosen; it must not hardcode a provider. Reuse `parse_json_safely` and the UI extraction functions.
8. Follow repository practice: new code in `silentguard/`; update `docs/implementation/`, `docs/CHECKLIST.md` and `docs/decisions.md`; one commit per file; no AI attribution; do not commit `.env`, raw data or secrets.

---

## 7. Two-Week Schedule

Four workstreams can run in parallel; assign owners on Day 1.

| Workstream | Scope |
|---|---|
| **A** | Harness, tracer, JSONL logging, agent runner |
| **B** | Oracle checks C1–C7, labels, split, two-person audit |
| **C** | Real-table staging, fault injector, manifest |
| **D** | Detector, trust score, breaker, metrics, verification |

| Day | Date | Work | Output |
|---|---|---|---|
| **1** | Tue 15 Dec | Set up DEVA environment; run both tools directly on 3 tables; reproduce all-columns-dropped on `DES=+2006261.csv`; run existing P01–P14 micro-probes and add F8/F9 probes; assign workstream owners; keep LLM choice open | Tool works without LLM; first failing step identified; micro-probe results recorded |
| **2** | Wed 16 Dec | Build step tracer, profile, JSONL logging and schemas; stage real tables; convert TSV to CSV if needed; apply row cap/sample rule; record `env.json` and `manifest.csv` | `steps.jsonl` works on 5 tables; ~40 base tables staged with hashes; 20/20 split frozen |
| **3** | Thu 17 Dec | Implement oracle checks C1–C7 and reported-vs-actual comparison; write labels for validation tables | Oracle code and labels for validation tables |
| **4** | Fri 18 Dec | Two people audit 30 flagged steps; fix oracle rules; freeze split and oracle version; record kappa | Audited labels, agreement report, frozen validation/held-out split |
| **5** | Sat 19 Dec | Build fault injector recipes and `manifest.csv`; generate about 150 injected copies; include negative controls; freeze injected files/labels | Injected benchmark frozen; manifest has hashes and expected labels |
| **6** | Sun 20 Dec | Run Level A/E1 real tables and E2 injected faults with breaker off; write logs and `SHA256SUMS` | Full tool-level run logs for all real and injected tables |
| **7** | Mon 21 Dec | Buffer day: inspect logs for crashes/missing records; fix harness issues only; complete interrupted runs | Clean tool-level run set |
| **8** | Tue 22 Dec | Implement detector severity rules; tune thresholds on validation tables only; record changes in `decisions.md` | `detector.py` v1 and `thresholds.yaml` |
| **9** | Wed 23 Dec | Implement `metrics.py`: silent-failure rate, disclosure gap, precision/recall/F1, false alarms per clean run, detection step; generate first result tables | First results tables by script |
| **10** | Thu 24 Dec | Implement entropy trust score and circuit breaker; tune on validation only; freeze threshold hash | `breaker.py`, trust-score evaluation, frozen thresholds |
| **11** | Fri 25 Dec (holiday, light day) | Breaker on vs off on held-out and injected faults; measure overhead and false halts | Ablation table; headline tool-level numbers final |
| **12** | Sat 26 Dec | Level B agent-level run on 10–12 tables using the chosen LLM/provider if access and budget allow; log report fidelity, tokens, latency, F9 evidence | `agent_trace.jsonl` and report-fidelity table, or explicit blocked status |
| **13** | Sun 27 Dec | Rerun weak cells; add confidence intervals and paired tests; teammate independently runs `verify.py`/replays one table from logs; finish figures | Final tables/figures; reproducibility check |
| **14** | Mon 28 Dec | Write up results, limits and future work; update repo records/checklist/decisions; commit per-file and package | Final report, code, manifests, sanitized logs/artifacts |

**Checkpoints:** end of Day 4 — labels audited; end of Day 7 — all tool-level runs complete; end of Day 11 — headline numbers frozen; Days 12–14 — agent-level run and write-up. Days 7 and 13 absorb slips.

**If starting on 16 December:** merge Day 1 setup into Day 2 and use Day 7 as the catch-up buffer.

---

## 8. Paper Tables and Figures

Generate every table and figure by script from logs; no hand-copied numbers.

| Finding | Logs used | Output |
|---|---|---|
| How often DEVA fails silently, by source and fault type | `manifest`, `run.json`, `oracle.json` | Silent-failure-rate table with counts and bootstrap CIs |
| Which step causes the damage | `steps.jsonl`, `oracle.json` | Bar chart of harmful changes per step |
| Gap between what DEVA did and what it reported | `oracle.json`, `run.json` | Disclosure-gap table by field: shape, columns, missing, duplicates, outliers |
| Detector quality on held-out data | `flags.jsonl`, `oracle.json`, `manifest` | Precision, recall, F1, false alarms per clean run |
| How early the detector fires | `flags.jsonl`, `steps.jsonl` | Detection-step vs save-step chart |
| Does the entropy trust score separate failures from clean runs? | `steps.jsonl`, `oracle.json` | Distribution/ROC plot; report negative result if no separation |
| Effect of the circuit breaker | `run.json`, `oracle.json` (breaker off/on) | Before/after table and false-halt count |
| Agent report accuracy and cost | `agent_trace.jsonl` | Report-fidelity table, F9 evidence, tokens/latency |
| Trust in the labels | `audit.csv` | Agreement rate and Cohen's kappa |
| Reproducibility | `env.json`, `manifest.csv`, `thresholds.yaml`, `verify.py` | Appendix and reproduction log |

Also include two or three worked examples with run IDs and hashes (e.g., the all-columns-dropped table, an injected date swap, and an agent reporting mismatch). Keep raw diffs local unless licence allows sharing.

---

## 9. Risks, Cut List and Threats to Validity

| Risk | Mitigation |
|---|---|
| Oracle labels are wrong | Two-person audit of 30 flagged steps; fix rules before held-out; report agreement |
| Detector tuned to known failures | Tune on validation only; freeze thresholds and split before held-out; split before injection |
| F1–F9 are only hypotheses | Confirm each on real tables or controlled probes; F8 is explicitly unconfirmed until reproduced; drop any unconfirmed claim |
| Flags fire on every real table | Severity levels; minor flags never trip breaker; report false alarms per clean run |
| LLM access, cost or rate limits for Level B | Provider/model kept open; cap at 10–12 tables; measure tokens on first pass; cut to 6 tables if needed; mark blocked rather than fabricate |
| Large tables slow the harness | Seeded 20k-row cap (40k max), recorded in manifest |
| Entropy trust score adds nothing | Report negative result; severity rules still stand |
| Missing/insufficient real tables | Record actual count and source mix; do not invent data to reach 40 |
| Holidays reduce capacity | Day 7 buffer and Day 13 stretch; light Day 11 |
| Logs contain dataset content or secrets | Local-only runs/diffs; no raw data or keys in git; hashes in manifest |
| Dataset quality/licence | Use only permitted tables; keep Drug Reviews local; record licence notes; do not redistribute |

**Cut list in order if behind:** stretch Level D and narrative audit first; then Level B down to 6 tables; then breaker ablation on injected faults only. **Level A and Level C core tool-level evaluation are never cut.**

**Threats to validity to state in the paper:**

- Real tables are not a representative sample of all real data; injected faults may not match natural corruption (stretch D partially addresses this).
- The oracle uses raw-table and output-file information the online detector does not have, so detector results versus the oracle are not proof of general accuracy.
- Results cover one DEVA version, the preprocessing and feature-engineering tools, and (if run) a small agent-level sample with one LLM configuration.
- The insight-generation LLM narrative and Streamlit UI are not part of the core claim; any optional check is reported separately.
- F1–F9 are code-derived hypotheses; only confirmed items are reported as findings.

---

## 10. Deliverables and Definition of Done

### Deliverables

- `silentguard/deva_eval/` code with unit tests.
- `experiments/deva/manifest.csv`, `env.json`, frozen `thresholds.yaml`, `decisions.md`, `audit.csv`.
- Local per-run logs with `SHA256SUMS` under `experiments/runs/deva_eval/`.
- Generated result tables and figures from `metrics.py`.
- Short report stating which of F1–F9 were confirmed on real tables, with limits.
- Reproduction instructions verified by a second teammate.

### Definition of Done

- [ ] Original `deva_ai/` hashes verified unchanged; Python 3.10–3.12 environment recorded.
- [ ] About 40 real base tables staged with hashes and frozen validation/held-out split before injection.
- [ ] Injected-fault benchmark and manifest frozen; negative controls included.
- [ ] Oracle C1–C7 implemented and tested on good/bad fixtures; 30 flagged steps audited by two people; agreement reported.
- [ ] Level A tool-level runs complete for all real and injected tables with breaker off; logs include step profiles, oracle labels and `SHA256SUMS`.
- [ ] Detector severity rules evaluated on held-out data with precision, recall, F1 and false alarms; thresholds frozen before held-out scoring.
- [ ] Entropy trust score and breaker implemented; breaker off vs on compared on held-out and injected faults; overhead measured.
- [ ] Level B agent-level run (10–12 tables, or documented blocked status if no LLM access) captures report fidelity, F9 evidence, tokens and latency.
- [ ] All result tables/figures generated by script from logs; teammate reproduces one table with `verify.py` and no new LLM/tool calls.
- [ ] No secrets or raw table data committed; only code, manifests, metadata, audits and aggregates are committed; repository docs/records updated; one commit per file, no AI attribution.

---

## 11. Decisions Needed on Day 1

1. Confirm the 40-table source list and that the tables are available locally; note missing sources honestly.
2. Name owners for workstreams A–D.
3. Name the two reviewers for the 30-step audit.
4. Confirm whether work starts 15 or 16 December and adjust the merge plan.
5. Keep LLM provider/model open until Day 12; decide then based on available access and budget.
6. Decide whether stretch Level D (FBPosts/Flights) is worth attempting after Day 11.
