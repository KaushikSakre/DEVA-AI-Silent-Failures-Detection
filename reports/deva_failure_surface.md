# DEVA Failure Surface

Evidence key: **CONFIRMED** = reproduced by running the unmodified tools on a specified input (`experiments/deva_probe.py`, results in `experiments/logs/deva_probe_results.json`, seed 42, pandas 2.3.3). **CODE** = read from source, behaviour is deterministic but not yet exercised. **HYPOTHETICAL** = plausible, not observed. These are deterministic tool behaviours on synthetic probes; they are *not* a measured natural failure rate on any benchmark.

## A. Confirmed implementation defects (tools run without error, output is wrong or lossy)
| ID | Category | Defect | Source | Result |
|---|---|---|---|---|
| P01 | wrong column selection | All-distinct continuous numeric column (e.g. `price`) dropped as "unique/ID" | preprocessing `_drop_irrelevant_columns` rule 3 | CONFIRMED |
| P02 | wrong column selection | Name-substring test `'id' in col.lower()` drops `paid_amount` (also `width`, `video`, `provider`…) | same, rule 4 | CONFIRMED |
| P03 | temporal | Punctuation stripping runs *before* datetime inference, so ISO/US/EU date strings become `20200101` and are never parsed; only `DD Month YYYY` survives | `_clean_categorical_columns` before `_infer_datetime_columns` | CONFIRMED |
| P04 | schema / type | Leading-zero identifiers (ZIP `02134`) coerced to `Int64` | `_convert_numeric_columns` | CONFIRMED |
| P05 | imputation | Non-numeric tokens (`N/A`) coerced to NaN, then filled with one constant; tokens were not "missing", no flag kept | coercion + `_handle_missing_values` | CONFIRMED |
| P06 | outlier clipping | IQR clipping on every numeric column; 3% genuine large amounts clipped → column sum changed by 64.7% | `_handle_outliers` | CONFIRMED |
| P07 | duplicates | `drop_duplicates()` with no key removes identical rows that are distinct events | step 2 | CONFIRMED |
| P08 | imputation | Mean/median fill of structured-missing y: corr(x,y) true 0.969 → 0.710 after DEVA | `_handle_missing_values` | CONFIRMED |
| P09 | encoding | Punctuation stripping merges categories (`C++`,`C#`,`C`; `AT&T`,`ATT`) | `_clean_categorical_columns` | CONFIRMED |
| P10a | type / hand-off | Datetime parsed in preprocessing is lost in the CSV round-trip; FE then label-encodes it as a category | CSV write/read between tools | CONFIRMED |
| P11 | encoding | Integer ordinal 1..10 treated as categorical and label-encoded in **string** order (`10` < `2`); corr(original, encoded)=0.55 | `_identify_feature_types` + `LabelEncoder(astype(str))` | CONFIRMED |
| P14 | filtering | Constant columns dropped with no provenance | rule 2 | CONFIRMED |

Not reproduced: **P10b** (hypothesis that FE `final_shape[1]` misreports column count): reported `[300,3]` equals actual `[300,3]` on this input. Not claimed as a defect.

## B. Defects established by code reading (CODE)
- **Leakage (P12):** scalers/encoders and the insights RandomForest are fitted on the whole table; no hold-out exists, so "feature importance" is in-sample. The target is scaled/encoded/clipped like any feature (`feature_engineering_tool.py:226,234,241`; `insight_generation_output.py:761-777`).
- **No provenance (P13):** imputed/clipped/deduplicated cells are not flagged; only totals are reported.
- **Contract mismatch:** `tasks.yaml` requires keys (`transformations_applied`, `missing_values_handled`, `original_missing_values` at top level of preprocessing output) that the tool does not emit at top level; the LLM must invent/reshape them. Regex fallbacks in `utils.py` then parse whatever text results.
- **Task wiring:** FE task `input={"preprocessed_file_path": "preprocessed_file_path", ...}` passes literal strings.
- **Date handling:** `to_datetime` without `dayfirst`, coerce-to-NaT, then ffill/bfill fabricates dates (reachable only for `DD Month YYYY`-style strings because of P03).
- **Heuristic target-type switch:** `is_classification = object dtype or <10 unique values` (a 5-level numeric rating becomes classes; a scaled target loses its original meaning).
- Excel: only the first sheet is read; deprecated pandas APIs (`fillna(method=)`, `infer_datetime_format`) will break on pandas 3.

## C. Where validation exists
Only: file exists, extension ∈ {csv, xlsx}, `try/except` returning `{"error": ...}` JSON. Output shape/type presence is checked only by UI regex. 

## D. Where validation is missing
No schema contract, no invariants (row-count change reasons, value-range preservation, key uniqueness, join cardinality (no joins exist), no equality between LLM-reported and tool-reported values, no comparison of pre/post distributions, no uncertainty signal from the LLM, no stop condition, no retry/recovery logic beyond CrewAI defaults.

## E. Hypothetical risks (not demonstrated)
LLM hallucinating or paraphrasing tool JSON (statistics shown to user differ from file); LLM passing a wrong path/filename; regex extraction selecting the wrong object; narrative stating causal claims from correlations; swallowed tool errors (`{"error":...}` string is returned as a normal observation and the agent may continue). These require live LLM runs (blocked: no API key) to measure.

## F. Silent-failure taxonomy applicability for DEVA's own tools
Applicable: schema/column selection, imputation, duplicates, outliers, encoding/scaling, leakage, temporal, tool-execution/reporting, error propagation, missing provenance, statistical interpretation. Not applicable (no such code): joins/cardinality, aggregation/grouping (only in insight stats), agent planning/retry/stop (needs LLM run).
