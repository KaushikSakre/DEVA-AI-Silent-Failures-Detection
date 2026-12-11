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

## Does the evaluation work? Batch 1 (2026-12-11)
The user asked to check inputs and outputs before scaling up: batches of 20, then 50. All 20 answers of `pilot-a0` were read, including the passes.

Added:
- `grade_dabench_numeric` in `graders/code.py`: a second score that compares numbers inside lists as numbers. The official score is unchanged.
- `graders/human.py`: `python -m silentguard.evaluation.graders.human <run-id>` writes `experiments/runs/<run-id>/review.md` with input, output, answer key, code and a blank verdict line. It will not overwrite notes unless told to.
- `tests/test_review.py`. 34 tests pass.

| Finding | Detail |
|---|---|
| Official 17/20, numeric 18/20 | dabench-219 differs only by `9.00` vs `9.0` |
| Some values are never checked | The key omits them, so any value passes: 5 values in 4 passing questions (732 count before; 177 and 140 p-value; 111 mean and median). Found by replacing each answered value with a wrong one |
| A pass can be meaningless | dabench-349 asks for mean age, but `Age` in that table holds codes 0-4. Agent and key both report 1.10 and nobody warns |
| A pass can be luck | dabench-760 asks which station has the most missing values. None has any, so all 16 tie; the agent and key both took the first |
| A fail can be a wrong key | dabench-662 (see record 05) |

So a pass from the scorer means "matched the key on the values the key has", not "correct". The 349 case is a natural example of a believable but meaningless answer, which the checks should flag.

Not done: reading filled-in verdicts back; batch 2 (50 tasks).

## Rest of phase 2, started 2026-12-11
- **DABStep scorer done.** Official `scorer.py` copied unchanged (CC BY 4.0) into `third_party/dabstep/`; adapter `datasets/dabstep.py` loads the 10 dev tasks without answers. All 10 gold answers pass and all 10 wrong ones fail.
- **Confusion matrix and ROC AUC done** (`metrics.py`), checked by hand.
- **KramaBench and DA-Code not wired yet.** Their scoring code was fetched from the same repositories into `raw/_extracted/KramaBench_eval/` and `raw/_extracted/DA_Code_eval/` (local only; KramaBench has no licence file, so do not commit it).
