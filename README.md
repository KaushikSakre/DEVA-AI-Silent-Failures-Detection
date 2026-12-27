# DEVA — detecting silent errors in agentic data analytics

**Research project:** Real-Time Detection of Fail-Plausible Silent Errors Using Evidence-Preserving Typed Operators and Entropy-Driven Circuit Breaking in Autonomous Agentic Data Analytics Pipelines.

An AI data-analysis agent can run without any error and still return a believable but wrong result. This project builds on DEVA to detect that while it happens.

## Status

| Part | State |
|---|---|
| DEVA application | Existing starting system; not yet run during this research |
| DEVA analysis and defect tests | Done |
| Dataset verification and preprocessing | Done |
| Evaluation code | Core built and tested; one of four benchmark scorers |
| Plain analyst agent and 50-task pilot | Done |
| First validation checks | Done |
| Circuit breaker for DEVA's tools | First version, run on validation tables only; answer key not yet audited |
| Trust signal and full experiments | Trust score computed but not evaluated |

## DEVA: the starting system

DEVA (Data Explore, Visualize & Analyze) is a Streamlit app that automates a data analytics workflow with CrewAI agents and an NVIDIA-hosted LLaMA 3.3 model.

1. You upload a CSV or Excel file.
2. The **ingestion agent** summarises it.
3. The **preprocessing agent** cleans it (duplicates, missing values, outliers).
4. The **feature-engineering agent** scales and encodes it.
5. You pick a target column and get plots, correlations, Random Forest feature importance and a written summary.

All data transformations are done by pandas and scikit-learn tools; the model only chooses and reports them. Our tests found cases where these steps change data without any warning: see [the failure surface report](reports/deva_failure_surface.md).

### Run the app

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```
MODEL=<model name>
NVIDIA_NIM_API_KEY_1=<key for the agents>
API_KEY_2=<key for the written summary>
```

```bash
streamlit run deva_ai/src/deva_ai/main.py
```

## How it will work

```
question + data → agent → typed operator → checks → trust monitor → circuit breaker → answer or "cannot answer"
```

The code for this goes in [silentguard/](silentguard/).

## Project structure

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

## Datasets

Data is not stored in the repository. Download links, versions and licences are in [dataset_verification.csv](reports/dataset_verification.csv). Some licences are unconfirmed, so do not redistribute the data.

The six datasets for the final experiments: KramaBench, DABStep, DA-Code, InfiAgent-DABench, AutoVal Flights, AutoVal FBPosts.

To preprocess, put the downloads in `raw/`, install `openpyxl` as well, and run (PowerShell):

```powershell
$env:PYTHONUTF8='1'; $env:PYTHONPATH='preprocessing'
python preprocessing\run_all.py
```

## Where to read next

- [docs/PLAN.md](docs/PLAN.md): the end-to-end plan
- [docs/CHECKLIST.md](docs/CHECKLIST.md): what is done and what is next
- [docs/literature.md](docs/literature.md): the papers we build on
- [AGENTS.md](AGENTS.md): rules for AI agents working here
