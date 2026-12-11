# DEVA Data-Flow

```
 user upload (CSV/XLSX, first sheet only)
      │  save_uploadedfile → datasets/<name>                         [ENTRY]
      ▼
 ┌─ Ingestion task ──────────────────────────────┐
 │ LLM → FileHandlingTool(file_path,file_name)   │  read_csv/read_excel; shape, head(5), dtypes, describe
 │ LLM re-emits JSON                             │  ▲ LLM text is the only thing the UI sees (regex-parsed)
 └───────────────┬───────────────────────────────┘
                 │ (no data passes; only the original path is re-used)
                 ▼
 ┌─ Preprocessing task ──────────────────────────┐
 │ LLM → DataPreprocessingTool                   │  T1 numeric coercion → T2 drop_duplicates → T3 drop columns
 │                                               │  → T4 strip punctuation → T5 datetime inference
 │                                               │  → T6 imputation → T7 IQR clipping
 │ writes datasets/preprocessed/*_preprocessed.* │  ◄── CSV round-trip: dtypes (datetime, Int64, categories) lost
 └───────────────┬───────────────────────────────┘
                 │ path string via LLM text / task context
                 ▼
 ┌─ Feature-engineering task ────────────────────┐
 │ LLM → FeatureEngineeringTool                  │  F1 type split → F2 scale(+round 4dp) → F3 encode
 │ writes datasets/engineered/*_engineered.*     │  fit_transform on all rows
 └───────────────┬───────────────────────────────┘
                 │ Efile(regex on LLM text) → engineered path
                 ▼
 target column chosen by user → Insights page: dummies + RandomForest (whole data), correlations,
 segment stats → LLM narrative                                              [EXIT: plots + text]
```

## Where data enters / changes / exits
| Point | Kind | What happens | Evidence emitted |
|---|---|---|---|
| upload | enter | bytes → file | none |
| T1–T7 | change | rows/columns/values altered | aggregate counts only (`duplicates_removed`, `outliers_handled`, `columns_dropped`); no row-level lineage, no imputed-cell flags |
| CSV write/read | change | type information dropped | none |
| F1–F3 | change | values replaced by scaled/encoded numbers | method names per column; no scaler parameters, no category→code maps |
| LLM re-emission | change | tool JSON → free text → regex | none; no check that LLM text equals tool output |
| Insights | exit | importances, correlations, narrative | none; computed on scaled/encoded/clipped values, target included in all preprocessing |

## Stage-to-stage contracts
- Ingestion → Preprocessing: none (independent re-read of file).
- Preprocessing → FE: file path only. `tasks.yaml` FE `input` values are literal strings, so the path actually arrives through LLM context.
- FE → Insights: file path extracted by regex; the original (unscaled) target is no longer available.
