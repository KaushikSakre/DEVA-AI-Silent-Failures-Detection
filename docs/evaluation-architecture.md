# Evaluation system architecture

Status: **proposed design; steps 1-4 and 6 of section 8 are built**. 2026-12-11. How we grade is explained in [evaluation-design.md](evaluation-design.md); this file says what to build.

## 1. What it must answer

1. How often is the agent right?
2. How often is it wrong **without anyone being warned** (a silent error)?
3. Does our detector catch those, and how often does it raise a false alarm?

## 2. Overview

```mermaid
flowchart TD
    T["Task set<br/>question + data files"] --> R["Runner<br/>configuration A0-A4, 3 trials"]
    R --> A["Agent under test"]
    A <--> S["silentguard runtime<br/>operators, checks, monitor, breaker"]
    A --> L[("Run records<br/>one per step, one per trial")]
    S --> L
    G[("Answer keys")] --> C
    L --> C["Code scorer<br/>official benchmark scorer"]
    L --> J["AI judge<br/>comparison baseline"]
    L --> H["Human review<br/>failures and a sample of passes"]
    C --> M["Metrics and statistics"]
    J --> M
    H --> M
    M --> P["Result tables"]
    H -. "new failure" .-> T
```

## 3. One rule that matters most

**The runtime never sees the answer keys.**

The agent, checks, monitor and breaker receive only the question and files. Answer keys are read only by the graders, after the trial ends. If the detector could see a key, its results would mean nothing.

| Side | Runs | Sees answer keys |
|---|---|---|
| Online (the product) | agent, operators, checks, monitor, breaker | No |
| Offline (the study) | scorers, judges, human review, metrics | Yes |

## 4. Parts

| Part | Does | Planned file | Needs a model? |
|---|---|---|---|
| Task adapters | Turn each benchmark into one task format; keep keys apart | `silentguard/evaluation/datasets/` | No |
| Record types | Define and validate step and trial records | `silentguard/evaluation/records.py` | No |
| Runner | Run a configuration over tasks, clean state per trial, resume after a crash | `silentguard/evaluation/runner.py` | Yes |
| Code scorers | Wrap the official scorers | `silentguard/evaluation/graders/code.py` | Mostly no |
| AI judge | Baselines B1 and B2 | `silentguard/evaluation/graders/judge.py` | Yes |
| Human review | Export traces to label; import labels | `silentguard/evaluation/graders/human.py` | No |
| Metrics | Rates, intervals, tests | `silentguard/evaluation/metrics.py` | No |
| Report | Tables from saved records | `silentguard/evaluation/report.py` | No |
| Corruption track | AutoVal detection; shares the metrics | `silentguard/evaluation/corruption/` | No |
| Failure sets | Natural and injected cases, kept apart | `silentguard/evaluation/failures/` | No |

## 5. Data formats

Each run writes to `experiments/runs/<run_id>/`. This folder is ignored by git, because records can contain dataset content.

| File | Contents |
|---|---|
| `config.json` | configuration, model, prompt version, settings, reference date, code commit |
| `steps.jsonl` | one line per operator call |
| `trials.jsonl` | one line per attempt at a task |
| `grades.jsonl` | one line per grader verdict; can be rebuilt without rerunning the agent |

A task and its key are stored separately:

```json
{"task_id": "dabench-5", "benchmark": "infiagent-dabench", "question": "...", "files": ["..."], "answer_format": "..."}
{"task_id": "dabench-5", "gold": "..."}
```

A step record:

```json
{"run_id": "r1", "task_id": "dabench-5", "trial": 1, "step": 3, "operator": "Query",
 "arguments": {"code": "..."}, "input_hashes": ["..."],
 "rows_before": 891, "rows_after": 714, "columns_before": 12, "columns_after": 12,
 "type_changes": [], "ok": true, "error": null,
 "checks": [{"name": "row_loss", "result": "fail", "note": "177 rows dropped"}],
 "tokens": 0, "seconds": 0.4}
```

A trial record:

```json
{"run_id": "r1", "task_id": "dabench-5", "trial": 1, "answer": "...",
 "delivered": true, "warned": false, "breaker_action": null, "error": null, "tokens": 0, "seconds": 0}
```

## 6. How each trial is counted

| Answer | Warning or stop? | Counted as |
|---|---|---|
| Correct | No | Success |
| Correct | Warned | False alarm |
| Wrong | No | **Silent error** |
| Wrong | Warned | Caught error |
| Not delivered | Stopped | Non-delivery |

- **Silent-error rate** = silent errors ÷ all trials. Without a monitor (A0), every wrong delivered answer is silent.
- **A stopped run has no answer to grade.** To tell whether a stop was justified, run A3 (warning only) as well: it shows what the agent would have answered. A3 and A4 are separate model runs, so compare them across tasks and trials, not trial by trial.
- **pass^3** = share of tasks correct in all three trials.

## 7. What can be replayed for free

Checks are written as functions of the step records. A new or fixed check can then be scored on old runs with no model calls. The breaker is the exception: it changes what the agent does next, so it needs fresh runs.

## 8. Next steps

In order. Each step is finished only when its test passes.

| # | Step | Done when | API key |
|---|---|---|---|
| 1 | **Done.** Record types (`records.py`) | Bad records are rejected in tests | No |
| 2 | **Done.** InfiAgent-DABench adapter and official scorer | Gold answers score 100%, wrong ones do not | No |
| 3 | **Done.** Metrics | Hand-made records give hand-checked numbers | No |
| 4 | **Done** (not P12). Record DEVA's tools by wrapping them, then write checks for P01-P14 | Each defect is flagged; clean controls are not | No |
| 5 | AutoVal corruption track | Flights row gap explained; baseline reproduced or the gap written up | No |
| 6 | **Done** (50 tasks). Minimal agent and runner; pilot on 20-50 tasks | Records for every trial; cost per task known | **Yes** |
| 7 | Error analysis on at least 100 traces | Failures counted by type | **Yes** |
| 8 | Step checks, then monitor, then breaker | Developed on development tasks only | **Yes** |
| 9 | Run A0-A4 and baselines B0-B3 | All tables produced by script | **Yes** |

Steps 1-3 are the smallest useful system. Step 4 gives the first evidence that step-level checks work, on DEVA itself, without changing `deva_ai/`.

## 9. Decide before step 6

1. Providers are Groq and/or Gemini. Which model runs the agent, and which different model judges?
2. What is the budget? Three trials across several configurations multiplies cost.
3. Who labels traces, and how many?
4. Where does generated code run safely?
5. What is the exact entropy / trust signal? Liu 2026 has not yet been read.

## 10. Not in this version

Multi-turn conversations, a hosted tracing service, a live dashboard, and DeepEval metrics as headline results.
