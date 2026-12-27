# 08 — Trust monitor and circuit breaker

Status: **first tool-level breaker built and run on validation tables (end of file); trust monitor not evaluated**. Plan: [PLAN.md](../PLAN.md), phase 7. Needs: model access to evaluate.

## Why
This is the project's main new idea: notice that trust is falling across steps and stop or repair before answering.

## Planned work
- Read Liu 2026 and write an exact, computable definition of the signal
- Build a simple baseline monitor (count of failed checks)
- Build the entropy / trust-margin monitor
- Add a circuit breaker: stop, repair a limited number of times, or refuse
- Set thresholds on development data only

## Planned files
- `silentguard/monitor/`
- `silentguard/breaker/`

## How we will know it works
Thresholds are fixed before test runs, and the entropy monitor is compared with the simple baseline.

## What was done
For the agent-level monitor, nothing yet. For DEVA's tools, see the dated sections below.

## Results
See below.

## Still open
- Liu 2026 has not been read or checked
- The entropy signal may add nothing; report that if so

## 2026-12-27: tool-level circuit breaker, validation only (D44)

The sections above describe the older agent-level monitor. This is the breaker of [Final_plan.md](../Final_plan.md), section 4.6, for DEVA's tools.

**What.** `silentguard/deva_eval/breaker.py` uses the tracer's step hook and halts at the first serious detector flag (D35). DEVA's own `_run` catches the halt and returns an error before saving a file. `harness.run_table` takes an optional `breaker`. `deva_ai/` is unchanged. No trust floor is set.

**Check.** `python -m unittest tests.test_breaker`, then `python -m silentguard.deva_eval.breaker` (about 10 minutes, validation tables only). Report: `experiments/deva/reports/breaker_v1_validation.csv`. Runs: `experiments/runs/deva_eval/<table>-on/` (local).

**Result. Oracle v0 is not audited and thresholds are not tuned. Not a headline number.**

| Set | Runs | Halted | Silent failures halted | Harmed runs halted | Clean runs halted |
|---|---|---|---|---|---|
| Natural | 20 | 12 | 4 of 6 | 12 of 14 | 0 of 6 |
| Injected | 79 | 56 | 24 of 31 | 56 of 64 | 0 of 15 |

**Read with care.**
- No false halts is largely by construction: the detector applies the oracle's own rules.
- The breaker stops 68 of 99 runs. In 40 of them DEVA had disclosed the harm (39 halts for dropped columns, 1 for lost entries), so they were not silent failures. Whether a disclosed column drop should halt is open.
- All 9 silent failures it missed are check C2, the case noted in record 09 (time-like text turned into numbers).
- A halt prevents a damaged file but delivers nothing. Report delivery together with prevented harm.

**Still open.** Two-person audit; then decide the column rule and C2, freeze, and run the held-out tables once. Trust score not evaluated. Overhead not measured.

## 2026-12-27: breaker off against on, with intervals

**What and why.** `silentguard/deva_eval/metrics.py` reads the saved validation runs (DEVA is not run again) and writes the tables the paper needs. Delivery is reported beside prevented harm, because a halted run delivers nothing. Copies of one base table are not independent, so the 95% intervals resample the 20 base tables (10,000 resamples, seed 42) (D45).

**Check.** `python -m unittest tests.test_deva_metrics`, then `python -m silentguard.deva_eval.metrics`. Files: `experiments/deva/reports/breaker_v1_runs.csv`, `_intervals.csv`, `_by_fault.csv`.

**Result. Validation only, answer key not audited.** Share of runs, breaker off to on (change, 95% interval):

| | Natural (20 runs) | Injected (79 runs) |
|---|---|---|
| Output delivered | 0.85 to 0.35 (-0.50; -0.70 to -0.30) | 0.86 to 0.25 (-0.61; -0.79 to -0.43) |
| Silent failure delivered | 0.30 to 0.10 (-0.20; -0.40 to -0.05) | 0.39 to 0.09 (-0.30; -0.48 to -0.15) |
| Harmed output delivered | 0.60 to 0.10 (-0.50; -0.70 to -0.30) | 0.71 to 0.10 (-0.61; -0.79 to -0.43) |

**Read with care.** The breaker prevents harm mainly by delivering much less. The halts on negative-control copies (`constant_col`, `duplicates`) are on runs the answer key calls harmed; no run it calls clean was halted.

## 2026-12-27: time added by tracing and the breaker

**What and why.** `silentguard/deva_eval/timing.py` times the two tool calls on the 99 validation runs in three modes (alone, traced, breaker), ten times each, order rotated. The base paper reports overhead with repeated timing and paired tests (D45).

**Check.** `python -m silentguard.deva_eval.timing --reps 10` (about 85 minutes), or `--report-only` to recompute from the saved times. Files: `experiments/deva/reports/timing_v1_validation.csv`, `_tests.csv`, `_runs.csv`. Test: `tests/test_timing.py`.

**Result.** Median ratio to the tools alone. Tables the breaker did not halt: tracing 4.1, breaker 4.4 to 4.5 (about 0.4 s more per table). Halted tables: breaker 1.1 to 1.2, not significantly different from 1, because later steps are skipped. The breaker itself adds 8 to 9% on top of tracing.

**Read with care.** One laptop, other light programs running at times. Totals are dominated by the larger tables. The traced mode includes research profiling that a deployed breaker would not need.

**Still open.** Profile only what the rules need, if overhead matters for the paper.
