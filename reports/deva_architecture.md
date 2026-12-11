# DEVA Architecture (reverse-engineered from source)

Repo: `deva_ai/` (SHA-256 manifest of the original files in `experiments/baseline/`). Original files are unmodified.

## Components
| Layer | File | Role |
|---|---|---|
| UI / driver | `src/deva_ai/main.py` (Streamlit) | Saves upload to `./datasets/`, calls `DevaAi().crew().kickoff(inputs)`, regex-parses agent text, shows results, asks user for a target column |
| Orchestration | `crew.py` | CrewAI `Process.sequential`; 3 agents, 3 tasks; one `LLM(model=$MODEL, key=$NVIDIA_NIM_API_KEY_1, temperature=0.5)` |
| Agents | `config/agents.yaml` | DataIngestion, DataPreprocessing, FeatureEngineering (prompt-only differences; each has exactly one tool) |
| Tasks | `config/tasks.yaml` | Ingestion → Preprocessing → FeatureEngineering. FE task has `context=[preprocessing]`; `input={"preprocessed_file_path": "preprocessed_file_path", ...}` are literal strings |
| Tools (deterministic, no LLM) | `tools/file_handling_tool.py`, `data_preprocessing_tool.py`, `feature_engineering_tool.py` | All analytical transformations happen here (pandas/sklearn) |
| Output parsing | `utils.py` | Regex/JSON salvage of the LLM's final text (`extract_*`, `parse_json_safely`, `Efile`) |
| Insights (downstream) | `streamlit_components/insight_generation_output.py`, `AI_Insights.py`, `helper.py` | EDA plots, correlations, RandomForest feature importance, LLM narrative (`nvidia/llama-3.3-nemotron-super-49b`, T=0.6) |

## Execution sequence
1. Upload CSV/XLSX → `datasets/<name>`.
2. Ingestion agent calls `FileHandlingTool` → shape, 5-row preview, dtypes, summary JSON.
3. Preprocessing agent calls `DataPreprocessingTool` → writes `datasets/preprocessed/<name>_preprocessed.<ext>`.
4. FE agent calls `FeatureEngineeringTool` on that file → writes `datasets/engineered/<name>_engineered.<ext>`.
5. UI regex-extracts the engineered path from the FE agent's text (`Efile`), user picks a target, insights page runs on the engineered file.

## Analytical transformations (all in tools)
Preprocessing, in this fixed order: numeric coercion of object columns (>80% parse) → `drop_duplicates` → drop columns (>75% missing, constant, all-unique, name contains `id/key/uuid` & >90% unique) → strip whitespace and **all** non-`\w\s` characters in object columns → datetime inference (regex sample + `to_datetime(errors='coerce')`, ≥80%) → imputation (numeric: median if |skew|>1, else group-median by first object column if n>100, else mean; datetime: ffill/bfill/median, else drop row; categorical: mode) → IQR(1.5) clipping on every numeric column with >5 unique values.

Feature engineering: split into numeric/categorical (integer cols with ≤10 unique → categorical; datetime skipped) → per-column scaler chosen by data (Robust if >1% IQR-outliers, MinMax if |skew|>1, else Standard), rounded to 4 d.p. → binary: OneHot(drop first) in place; else LabelEncoder on `astype(str)`.

Insights: `get_dummies` + RandomForest(100, seed 42) fit on the **whole** table (no hold-out) for "feature importance"; correlations / segment stats; LLM narrative from precomputed stats.

## Facts relevant to the study
- **No benchmark dataset, labels, or ground truth ship with DEVA.** There is no evaluation harness, no train/val/test split.
- **The LLM does not compute anything**; it chooses/passes arguments to tools and re-emits JSON. LLM influence is on (a) which file/args are passed, (b) what text the UI parses, (c) the narrative.
- Single-table only: no joins, no multi-file, no question-answering interface, so KramaBench/DABStep/DA-Code/InfiAgent-DABench tasks cannot be run unmodified (see `dataset_verification.csv`).
- Dependencies: crewai, crewai-tools, openai client, streamlit, pandas, sklearn. Runtime needs `MODEL` + `NVIDIA_NIM_API_KEY_1` (+ `API_KEY_2` for narrative). **None are set in this environment**, so full-crew runs are blocked.
