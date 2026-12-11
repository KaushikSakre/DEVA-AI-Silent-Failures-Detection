# 07 — Typed operators and checks

Status: **not started**. Plan: [PLAN.md](../PLAN.md), phase 6. Needs: model access to evaluate; the checks themselves can be tested without it.

## Why
A silent error leaves no exception. Recording what each step read and produced gives something to check.

## Planned work
- Define the evidence record: operator, arguments, input hashes, counts before and after, warnings
- Build operators: Discover, Scan, UnionScan, Probe, Query, Python, Bash, Answer
- Add checks: missing columns, unexpected row loss, join fan-out, type changes, silent coercion, scope mismatch
- Log how often each check fires and how often it is right

## Planned files
- `silentguard/operators/`
- `silentguard/operators/evidence.py`
- `silentguard/checks/`

## How we will know it works
Each P01–P14 case is flagged and clean control cases are not.

## What was done
Nothing yet.

## Results
None yet.

## Still open
- Joins have no DEVA test case yet; new ones are needed
