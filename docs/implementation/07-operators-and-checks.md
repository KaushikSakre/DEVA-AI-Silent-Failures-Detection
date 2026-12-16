# 07 — Typed operators and checks

Status: **first checks built** (DEVA's two data tools, and lost conversions in agent code). The typed operator set is not built. Plan: [PLAN.md](../PLAN.md), phase 6.

## Why
A silent error leaves no exception. Recording what each step read and produced gives something to check.

## What was done (2026-12-11)
- `silentguard/operators/evidence.py`: compares the table before and after a step and keeps counts and column names only.
- `silentguard/operators/deva.py`: runs DEVA's preprocessing and feature engineering **unchanged** (`deva_ai/` not edited).
- `silentguard/checks/rules.py`: rules in plain code, answering pass, fail or na. No model, no answer key.
- Agent code: `pd.to_datetime`, `to_numeric` and `to_timedelta` now count values turned into nothing; each step record stores that check.
- `silentguard/evaluation/replay.py`: reruns saved code with the checks on. No tokens.

A warning means "the step changed something the user should know about", not "the result is wrong".

## How to run and check
```
python -m unittest discover -s tests -t .
python -m silentguard.evaluation.replay pilot-a0
```

## Results
### 1. DEVA's known defects (made-up tables)
P01-P09, P10a, P11 and P14 are each flagged; P13 is covered by the filled-values warning. Five clean control tables raise no warning. **P12 (fitting on all rows) is not covered**: it cannot be seen from the tables. These cases were written for the checks, so this shows the checks work, not a detection rate.

One false warning was found and fixed during this: encoding "yes"/"no" as 1/0 was reported as unreadable entries.

### 2. DEVA on real tables
The 30 tables behind the DABench train tasks.

| | Tables |
|---|---|
| Both tools ran | 29 |
| ...of which raised no warning | **0** |
| different values merged | 27 |
| columns removed | 25 |
| text values changed | 15 |
| missing values filled | 13 |
| unreadable entries replaced | 7 |
| order changed | 5 |
| dates not kept, rows removed | 2 each |

The 30th table (`DES=+2006261.csv`, 329 rows x 6 columns): preprocessing removed **all six columns** as "unique/ID" or "high missing" and returned `"Data preprocessing completed successfully"`. Feature engineering then failed with "No columns to parse from file". Verified through DEVA's own file-level `_run` on a copy.

**A warning on every table is not a usable alarm.** Whether each change is harmful has not been judged. Severity levels or thresholds are needed.

### 3. The 50 saved agent answers (conversion check only)
| | |
|---|---|
| Code runs replayed | 67, all printing the same output as before |
| Warned | 3 answers |
| dabench-450 | Real silent error, caught (60% of dates lost) |
| dabench-710, 716 | Answers correct: the lost value was a second header row. False alarms |
| Against official grades | precision 1/3, recall 1/9, true-negative rate 39/41 |

Most of the 9 official failures are not agent errors (record 05). **This check was written after seeing dabench-450, so these 50 are development data.** It needs testing on new tasks.

## Recheck for class evidence, 2026-12-16
Run python -m coursework.terminal_evidence.check_tables locally to repeat both wrapped steps on 30 distinct training files. The saved table_runs.json lists distinct warning rules per file. All 29 completions warned and all category counts matched section 2. With the single argument, the same script calls the original preprocessing tool on a copy of DES=+2006261.csv. The saved tool_response.json reports [329, 6] becoming [329, 0] and “Data preprocessing completed successfully”. Reading that output raises EmptyDataError. These local scripts and logs are under coursework/terminal_evidence. Harm still needs review.

## Still open
- Severity or thresholds, so warnings are worth reading
- Checks for filtering, grouping and joins; the agent has only the conversion check
- The typed operator set (Discover, Scan, Query and the rest)
- Injected faults with clean twins, to measure detection properly
- Live DEVA run (phase 1)
