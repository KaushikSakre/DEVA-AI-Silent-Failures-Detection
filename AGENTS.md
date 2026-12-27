# AGENTS.md — start here

Handover notes for any AI agent working in this repository. Last updated 2026-12-27.

## 0. Required reading and record keeping

**Every AI agent working in this repository must do this.**

Before working, read:
1. this file
2. [CHECKLIST.md](docs/CHECKLIST.md): what is done and what is next
3. [decisions.md](docs/decisions.md): choices already made, and why
4. the record in [implementation/](docs/implementation/) for the part you are touching

[PLAN.md](docs/PLAN.md) explains the whole project; [literature.md](docs/literature.md) covers the papers. Read [evaluation-design.md](docs/evaluation-design.md) before any evaluation, failure-labelling or experiment work, and [evaluation-architecture.md](docs/evaluation-architecture.md) before writing code in `silentguard/`. **The runtime must never see answer keys.**

Before finishing:
1. update that implementation record: what was done, why, which files, how to check it, results, what is still open
2. tick the checklist and add a line to its log, and update the day's section in [daily-report.md](docs/daily-report.md) (one file, all days)
3. add any new choice to `decisions.md`

**A task is not done until its record says what was done and why.**

| Record | Part |
|---|---|
| `01-deva-analysis.md` | DEVA analysis and baseline |
| `02-datasets.md` | Datasets and preprocessing |
| `03-evaluation.md` | Scorers and metrics |
| `04-corruption-detection.md` | AutoVal reproduction and our signals |
| `05-analyst-agent.md` | Question-answering agent |
| `06-failure-taxonomy.md` | Failure collection and labels |
| `07-operators-and-checks.md` | Typed operators and validation |
| `08-trust-and-breaker.md` | Trust signal and circuit breaker |
| `09-experiments.md` | Experiment runs |
| `10-app-integration.md` | App changes and write-up |

## 1. What the project is

Group "Beyond Tokens". Research title:

> Real-Time Detection of Fail-Plausible Silent Errors Using Evidence-Preserving Typed Operators and Entropy-Driven Circuit Breaking in Autonomous Agentic Data Analytics Pipelines

A **silent (fail-plausible) error** is a run that finishes without any exception and returns a believable but wrong result.

The starting system is **DEVA** (`deva_ai/`): a Streamlit app with a three-agent CrewAI pipeline (ingestion → preprocessing → feature engineering) followed by an insights page. The LLM computes nothing; pandas/scikit-learn tools do all transforms. DEVA handles one table, has no question-answering interface, no labels and no evaluation code.

The project's contribution (typed operators, validation checks, entropy-based trust signal, circuit breaker) is **not built yet**.

## 2. Current state

| Area | State |
|---|---|
| DEVA reverse-engineering | Done: `reports/deva_architecture.md`, `deva_dataflow.md`, `deva_failure_surface.md` |
| Deterministic defect probes | Done: 12 defects reproduced by running the unmodified tools, 2 more established by code reading, 1 hypothesis (P10b) not reproduced. Synthetic inputs, **not** a failure rate |
| Dataset verification | Done: `reports/dataset_verification.csv` |
| Preprocessing (Assignment 3) | Run for 9 datasets; document written (`coursework/BeyondTokens_Assignment3_Final.docx`) |
| Assignment 3 | **Submitted** (reported by the user on 2026-12-11). The local ZIP copy was deleted earlier |
| Live DEVA / any LLM run | Live DEVA never run (`crewai`, `openai`, `streamlit` not installed). Our own agent has run on Groq |
| Evaluation harness | Core built: records, InfiAgent-DABench scorer, measures. Test: `python -m unittest discover -s tests -t .` |
| Agent | Plain agent (A0) and runner built; 50-task DABench pilot (records 05, 06) |
| Checks | First version: DEVA steps and lost conversions (record 07) |
| DEVA tool-level evaluation | `silentguard/deva_eval/` built: stage, tracer, harness, oracle v0 (unaudited). First pass on 40 base tables done, now including Online Retail `.xlsx` (record 09, D32); `env.json` and probes F8/F9 added 2026-12-18. Injector built (D34). Detector v1 built for C1-C5 and scored on validation (D35, 2026-12-19). Breaker v1 built and run on validation only (D44, record 08), with intervals and timing (D45). Draft: `docs/deva-paper-draft.md`. Trust score not evaluated, held-out not run |
| Conference papers | Two studies (D43), one paper or two not decided; neither base paper confirmed by the professor. (1) DEVA silent damage and circuit breaker, base paper Kumar (*Information*, 2026); needs the two-person audit and the breaker. (2) Cell detection, base paper GIDCL, plan in `docs/final-paper-plan.md`; write-up open |
| Cell detector | Versions 1 (D40) and 2 (D42) frozen. Version 1 test: F1 0.65 Flights, 0.06 Rayyan (D41). Unseen Tax and IMDB, version 2: 0.06 and 0.17. **All six tables are now seen; an improved detector needs new test tables. Do not rerun `cell_detection unseen`, it overwrites the report** |
| Agent-level monitor, full experiments | Not started |
| Model providers | Groq and/or Gemini (user, 2026-12-11). Groq key is in `.env` (name `groq_api`); no Gemini key |

Our only model result is the 50-task pilot, which is not a benchmark score. All other performance numbers in the documents are quoted from papers.

## 3. Rules

These were stated by the user. Follow them.

1. Never fabricate downloads, licences, labels or baseline scores.
2. If a key, GPU or dataset is unavailable, say so. Do not present an experiment as run.
3. Do not blindly remove duplicates, outliers, rare events, corrupted rows or failure traces.
4. Fit preprocessing on training data only; split before scaling.
5. Keep **natural** failures (Mode A) and **injected** failures (Mode B) separate in data and in reporting.
6. Keep raw data unchanged.
7. The final six datasets are decided: KramaBench, DABStep, DA-Code, InfiAgent-DABench, AutoVal Flights, AutoVal FBPosts.
8. Write documents for the team in plain, easy language. The user asked for the style of `coursework/BeyondTokens_Assignment3_Dataset_Selection.docx`.

Working practice (follows from the above):

- Do not edit `deva_ai/` until a live baseline has been captured (phase 1). New code goes in new folders. Hashes of the original files are in `experiments/baseline/`.
- Do not tune anything on a test split.
- **Git: one commit per file.** Commit each changed file separately, with a message about that file. Push only when the user asks. Do not add AI co-author or "generated by" lines to commit messages.

## 4. Project structure

```
DEVA-main/
├── README.md                 project overview
├── AGENTS.md                 rules and handover notes for AI agents
├── requirements.txt
├── .devcontainer/            container setup for the app
├── deva_ai/src/deva_ai/      STARTING SYSTEM: the original DEVA application
│   ├── main.py               Streamlit app
│   ├── crew.py               the three CrewAI agents and tasks
│   ├── config/               agent and task prompts
│   ├── tools/                data reading, cleaning, feature engineering
│   └── streamlit_components/ result and insight pages
├── silentguard/              OUR PROJECT: silent-error detection (evaluation core built)
│   ├── agent/                answers questions over data files
│   ├── operators/            typed operators and evidence log
│   ├── checks/               validation checks
│   ├── monitor/              entropy / trust signal
│   ├── breaker/              stop, repair or refuse
│   └── evaluation/           scorers, metrics, corruption detection
├── tests/                    unit tests for silentguard
├── preprocessing/            common.py, one prep_<dataset>.py each, run_all.py
├── notebooks/                notebook that runs the preprocessing
├── experiments/              deva_probe.py, baseline/ (hashes), logs/
├── reports/                  DEVA analysis, dataset verification
├── docs/
│   ├── PLAN.md               end-to-end plan
│   ├── CHECKLIST.md          done and next
│   ├── daily-report.md       one report for all days of the final plan
│   ├── decisions.md          choices and reasons
│   ├── literature.md         papers we build on
│   ├── evaluation-design.md  how runs are recorded and graded
│   ├── evaluation-architecture.md  what to build, formats, next steps
│   └── implementation/       01-10, one record per part
│
│   Local only, not committed:
├── raw/                      downloaded datasets
├── processed/                preprocessed outputs
└── coursework/               assignment documents
```

`processed/` currently holds data files for KramaBench, DA-Code, DABStep, DABStep_payments, InfiAgent-DABench, AutoVal_Flights, AutoVal_FBPosts. For AutoVal_DrugReviews, UCI_OnlineRetail and MAST_Data only the JSON and log remain.

`raw/`, `processed/` and `coursework/` are ignored by git, so a fresh clone will not have them. On 2026-12-11 the folder was **not yet a git repository**; the user is creating one. Until files are committed, deletions are permanent.

## 5. Environment (Windows 11, Python 3.13)

pandas 2.3.3, numpy 2.5.3, scikit-learn 1.9.1, scipy and python-docx available.

- Run scripts like this (PowerShell):
  ```powershell
  $env:PYTHONUTF8='1'; $env:PYTHONPATH='preprocessing'
  python preprocessing\prep_kramabench.py
  ```
- A Windows Application Control policy blocks some DLLs (pyarrow `_compute`, some scikit-learn modules). `common.py` works around pyarrow and implements its own group split. **Do not try to bypass the policy**; work around it in code or run on another machine.
- Windows Python does not understand `/d/...` paths.
- `deva_probe.py` is run with `python -P`.
- `prep_autoval_flights.py` takes about 34 minutes.

### Scripts that overwrite things

| Script | Overwrites | Note |
|---|---|---|
| `coursework/build_report_final.py` | `coursework/BeyondTokens_Assignment3_Final.docx` | Any hand edits in Word are lost. Fails if Word has the file open |
| `make_verification.py` | `reports/dataset_verification.csv` | The raw ZIPs are deleted, so their hashes would drop out of the CSV |
| `prep_*.py` | that dataset's `processed/` folder | JSON reports will no longer list the raw ZIP hashes (see `reports/raw_zip_sha256.txt`) |

## 6. Things that are easy to get wrong

| Topic | Fact |
|---|---|
| DA-Code citation | DA-Code is arXiv:2410.07331. arXiv:2609.32528 is RADAR, not DA-Code |
| DABStep size | The context folder is about 24 MB. The "5.92 GB" in the selection document is probably the whole repository (unverified) |
| DABStep labels | Only 10 dev answers are public. The 444 other tasks in our split have no local ground truth. 4 of the 10 dev ids are not in `all.jsonl` |
| DA-Code data | Task configs and gold outputs are downloaded. The **source data needed to execute tasks is not** |
| KramaBench data | Only part of the data lake is downloaded. 104 tasks, 631 sub-tasks observed (the selection document says 633). One sub-task id is duplicated |
| AutoVal Flights | We have 776,067 source-level rows; the paper reports 147,640. **Unresolved.** Do not compare scores until it is explained |
| Pathak trajectory datasets | Not publicly released. MAST-Data is the replacement |
| MAST labels | Produced by an LLM judge. 4 traces are unannotated; 90 keys repeat |
| NYC Airbnb | The CSV is not in the project, although the selection document says it is |
| Paper PDFs | The selection document mentions local copies; there are none. Use the links |
| Licences | Unconfirmed for KramaBench, AutoVal Flights and Drug Reviews. Do not redistribute them |
| Liu 2026 (entropy principle) | arXiv:2606.08162 has **not** been read or checked by any agent here. Read it before implementing a "Trust Margin" |

## 7. Base papers and published numbers

Checked against the papers on 2026-11-14.

| Paper | Dataset | Published result |
|---|---|---|
| RADAR, arXiv:2609.32528 | KramaBench | 0.723 full / 0.747 gold sources (best baseline 0.532 / 0.580) |
| RADAR | DA-Code | 52.9 (DS-STAR 46.4) |
| RADAR | DABStep | 52.4; Easy 80.6, Hard 47.1 (DS-STAR 32.9, Hard 22.8) |
| Data Interpreter, arXiv:2402.18679 | InfiAgent-DABench | 94.9% (from 75.9%) |
| AutoVal, EDBT 2021 | Flights, FBPosts | ROC AUC 95% (hand-tuned Deequ: 100% / 92%) |

RADAR's setting: DeepSeek-V4-Flash (Preview), temperature 0, 25 decision rounds.

## 8. Keeping this file current

Follow section 0. Also update sections 2 and 6 here if the state changed. Record only what you verified.
