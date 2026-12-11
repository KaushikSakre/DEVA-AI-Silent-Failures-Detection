# 03 — Evaluation harness

Status: **not started**. Plan: [PLAN.md](../PLAN.md), phase 2. Needs: no model access.

## Why
Every later result depends on scoring being right. Using each benchmark's own scorer keeps our numbers comparable with published ones.

## Planned work
- Build in the order of [evaluation-architecture.md](../evaluation-architecture.md), section 8
- Log doubtful answer keys and report original and corrected-label scores separately ([evaluation-design.md](../evaluation-design.md), section 7)
- Follow [evaluation-design.md](../evaluation-design.md): local step and task records; code scorers first, then people, then a checked AI judge
- Fix one run-record format: task id, configuration, model, seed, answer, score, error raised, breaker action, tokens, seconds
- Wire in the official scorers: InfiAgent-DABench `eval_closed_form.py`, DABStep `scorer.py`, KramaBench `metrics.py`, DA-Code `evaluators/`
- Add detector metrics (ROC AUC, precision, recall, confusion matrix)
- Add silent-error, non-delivery and false-stop rates

## Planned files
- `silentguard/evaluation/`

## How we will know it works
Gold answers get full marks and deliberately wrong answers do not.

## What was done
Nothing yet.

## Results
None yet.

## Still open
- Check each upstream scorer's licence before copying it
- DABStep has only 10 local answers
- DA-Code metric functions have not been read yet
