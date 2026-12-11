# 05 — Analyst agent

Status: **not started**. Plan: [PLAN.md](../PLAN.md), phase 4. Needs: model access.

## Why
DEVA cannot answer questions about data, so it cannot run the four task benchmarks. We also need a plain agent without checks to compare against.

## Planned work
- Choose model and budget; record it in `decisions.md`
- Build a code-running agent with a sandbox, no access to secrets, and a step limit
- Run baselines in order: InfiAgent-DABench, DABStep, DA-Code, KramaBench

## Planned files
- `silentguard/agent/`

## How we will know it works
A full baseline score on InfiAgent-DABench with saved run records.

## What was done
Nothing yet.

## Results
None yet.

## Still open
- No API key yet
- DA-Code source data and most of the KramaBench data are not downloaded
