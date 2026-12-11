# 03 — Evaluation harness

Status: **core built** (records, InfiAgent-DABench, measures). Plan: [PLAN.md](../PLAN.md), phase 2. Design: [evaluation-architecture.md](../evaluation-architecture.md).

## What was done (2026-12-11)
- Record types for tasks, run settings, steps, trials, checks and grades, with strict validation.
- InfiAgent-DABench adapter. Tasks and answer keys are loaded separately.
- The official closed-form scorer, copied unchanged (Apache-2.0) and wrapped.
- Measures: outcome of each trial, accuracy, silent-error and non-delivery rates, detector precision, recall and true negative rate, pass^k, bootstrap intervals by task, exact McNemar, Holm.

## Why
Every later result depends on scoring being right, and none of it needs a model.

## Files
- `silentguard/evaluation/records.py`, `metrics.py`
- `silentguard/evaluation/datasets/dabench.py`
- `silentguard/evaluation/graders/code.py`
- `silentguard/evaluation/third_party/infiagent/`
- `tests/`

## How to check
```
python -m unittest discover -s tests -t .
```
The DABench tests are skipped if `raw/InfiAgent_DABench` is not present.

## Results
22 tests pass. On the 257 public questions, every correctly formatted gold answer passes and every deliberately wrong answer fails. These test the scoring, not any agent. The first agent pilot is in [05-analyst-agent.md](05-analyst-agent.md); it showed that the official scorer can fail a correct list answer.

## Choices worth knowing
- The official script leaves unanswered questions out of its accuracy. We count them as failures. When comparing with published numbers, state this.
- `processed/InfiAgent-DABench/*.csv` contain the answers. The adapter reads only the `id` column from them. Never give those files to an agent.
- A rate with nothing to divide by is `None`.

## Still open
- Scorers for DABStep, KramaBench and DA-Code.
- ROC AUC and confusion matrix for the AutoVal track.
- Runner, AI judge, human review export, report tables.
