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
Nothing yet.

## Results
None yet.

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
