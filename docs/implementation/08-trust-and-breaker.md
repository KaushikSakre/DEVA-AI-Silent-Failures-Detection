# 08 — Trust monitor and circuit breaker

Status: **not started**. Plan: [PLAN.md](../PLAN.md), phase 7. Needs: model access to evaluate.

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
