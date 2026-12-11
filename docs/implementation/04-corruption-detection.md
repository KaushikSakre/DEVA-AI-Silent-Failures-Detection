# 04 — Corruption detection

Status: **not started**. Plan: [PLAN.md](../PLAN.md), phase 3. Needs: no model access.

## Why
Answers research question 2 and gives our first measured numbers. AutoVal is the published method to compare with.

## Planned work
- Explain the Flights row-count gap (776,067 here, 147,640 in the paper)
- Compute statistics for each batch of Flights and FBPosts
- Reproduce AutoVal's nearest-neighbour detector, training on earlier batches only
- Add our own signals and compare with the reproduced baseline

## Planned files
- `silentguard/evaluation/corruption/`

## How we will know it works
ROC AUC close to the published 95% on both datasets, or a written explanation of the gap.

## What was done
Nothing yet.

## Results
None yet.

## Still open
- The Assignment 3 train/validation/test split differs from AutoVal's batch-by-batch protocol; use AutoVal's for comparison
- Flights licence is unconfirmed
