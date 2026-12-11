# 05 — Analyst agent

Status: **plain agent (A0) built; first pilot of 20 tasks run**. Plan: [PLAN.md](../PLAN.md), phase 4.

## Why
DEVA cannot answer questions about data, so it cannot run the four task benchmarks. We also need a plain agent without checks to compare against.

## What was done (2026-12-11)
- Groq chat client (`silentguard/agent/llm.py`). The key is read from `.env` (`GROQ_API_KEY` or `groq_api`).
- Agent (`analyst.py`): the model may run Python on one loaded table, up to 8 turns. No checks, no breaker.
- Guard for model-written code (`sandbox.py`): allowed imports only; no file, network or system access; separate process; 60 s limit; our environment variables are not passed on. **This is a guard, not a true sandbox.**
- Runner (`silentguard/evaluation/runner.py`): saves records, resumes after a stop, grades afterwards. Only the grading step reads answer keys.

## How to run and check
```
python -m unittest discover -s tests -t .
python -m silentguard.evaluation.runner --run-id <new-id> --split train --limit 20
```
Records go to `experiments/runs/<run-id>/` (not committed).

## Results: run `pilot-a0`
Model `openai/gpt-oss-120b`, temperature 0, InfiAgent-DABench **train** split, 20 tasks, 1 trial. The 20 are the first 20 of a seeded sample of 50; the run was cut short at the user's request, so `config.json` says limit 50.

| Measure | Value |
|---|---|
| Official score | 17 / 20 correct (95% interval 70-100%) |
| Not delivered | 0 |
| By level | easy 4/4, medium 6/8, hard 7/8 |
| Cost | 40,213 tokens; about 4 minutes of task time |

This is a small pilot. It is **not** a benchmark score and cannot be compared with published numbers.

### The 3 failures, checked against the data
| Task | What happened | Verdict |
|---|---|---|
| dabench-219 | Answered `9.03,9.00`; key says `9.03,9.0`. The scorer compares lists as text | Agent right, scorer too strict |
| dabench-662 | Answered median 1.30; key says 1.31. 1.31 appears only if the one missing value is left inside `statistics.median`, which breaks its sorting | Agent right, key wrong |
| dabench-62 | Removed outliers per country; the key removes them over the whole column | Question is ambiguous |

So none of the 3 is a clear agent mistake. These verdicts were made by an AI agent and need a team member to confirm them.

## What this means
- Answer keys and scoring must be checked by hand before a failure is counted as a silent error.
- This model makes few mistakes on this benchmark, so it gives little material for studying silent errors. A harder benchmark or injected faults will be needed.

## Still open
- Team to confirm the 3 verdicts
- Larger run and 3 trials (needed for pass^3)
- Baselines on DABStep, DA-Code, KramaBench; DA-Code source data and most KramaBench data are not downloaded

## Review of all 20
See [03-evaluation.md](03-evaluation.md). The passes were read afterwards by an AI agent: the code matched the question in each, with the caveats on 349 and 760 and the unchecked values listed there. A team member has not yet reviewed them.

## Batch 2 (2026-12-11): 50 tasks in total
The same run, resumed: 30 new tasks.

| Measure | All 50 |
|---|---|
| Official score | 41 / 50 (95% interval 70-92%) |
| Numeric score | 42 / 50 |
| By level | easy 14/16, medium 14/17, hard 13/17 |
| Not delivered | 0 |
| Tokens | 113,423 (73,210 for the 30 new) |

### All 9 official failures
Checked by an AI agent against the code and, where needed, the data. **Not yet confirmed by a team member.**

| Task | Verdict | What happened |
|---|---|---|
| 450 | **Agent wrong** | Read `MM/DD/YYYY` dates as day-first; 5,280 of 8,736 dates became empty and were dropped. No error. See record 06 |
| 62 | Question unclear | Outliers per country or over the whole column |
| 219 | Scorer | `9.00` vs `9.0` in a list |
| 451 | Scorer | Same values, different spacing inside a dictionary |
| 734 | Scorer and key | The key repeats the same names; the scorer keeps only the last of each |
| 662 | Key | Median affected by a missing value left in |
| 741 | Key | The key is the placeholder word `ratio` |
| 743 | Key | The key contains a file path from another machine. Separately, the agent named output files it never created |
| 572 | Question | Asks for `YYYY-MM`; the key has a full date |

By this reading: 48 right, 1 wrong, 1 debatable. The reported score stays the official one.

Passing answers also contain 12 values (in 8 questions) that the key does not check.
