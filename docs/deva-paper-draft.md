# DEVA paper: working draft

Draft of 2026-12-27, written by an AI agent from the saved results. **Not ready to submit.** All numbers are from the 20 validation tables and their injected copies. The answer key has not been checked by people, and the held-out tables have not been run through the breaker.

## Working title
Silent data damage in an agent pipeline's preparation tools, and what a step-level circuit breaker prevents

The project title also promises typed operators, real-time agentic analysis and an entropy-driven breaker. This draft has no results for those, so it does not claim them.

## 1. Problem
A data preparation tool can finish, report success and still save a table that has lost or changed information. We call this a silent failure when the tool's own report does not say so.

We ask:
1. How often do DEVA's two preparation tools damage a table without reporting it?
2. How much of that damage can a breaker stop before the file is saved?
3. What does stopping cost, in lost output and in time?

## 2. System studied
DEVA is a CrewAI pipeline whose agents call deterministic pandas and scikit-learn tools. We study the two tools that change data: preprocessing and feature engineering. We call them directly. No language model runs, so this paper says nothing about errors the agents add. The DEVA files are unchanged.

## 3. Method
**Tables.** 40 base tables: 38 InfiAgent-DABench CSV files, a 20,000-row sample of DABStep payments and a 20,000-row sample of UCI Online Retail (`.xlsx`). They were split 20 validation and 20 held-out before any fault was added.

**Injected faults.** Eight seeded recipes, up to four copies per base table, one fault per copy, 158 copies in all (79 validation). Two recipes (a constant column, exact duplicates) are negative controls. Natural and injected results are never pooled.

**Answer key (oracle v0).** Seven checks compare the raw table, the saved table and DEVA's report: columns lost, entries turned empty, dates not parsed, rows lost, date text stripped, and two report mismatches. A run is a silent failure if the tool reports success and at least one harmful change is not disclosed.

**Detector.** Rules for the first five checks, applied after each step, seeing only the table before and after.

**Breaker.** Halts at the first serious flag, before a file is saved. No trust floor is set.

**Statistics.** 95% intervals resample the 20 base tables, because copies of one table are not independent. Timing covers only the two tool calls, in three modes (tools alone, with tracing, with breaker), with the order rotated. One median per table is compared with paired Wilcoxon tests and Holm correction.

## 4. Results (validation only)
### 4.1 Silent failures without a breaker
6 of 20 natural runs and 31 of 79 injected runs were silent failures. 14 natural and 64 injected runs had at least one harmful change. Table 4.2 counts harmed output only when both tools finished and saved files, so its shares are lower than these counts.

### 4.2 Breaker off against on
Share of runs, off to on (change, 95% interval).

| | Natural (20) | Injected (79) |
|---|---|---|
| Output delivered | 0.85 to 0.35 (-0.50; -0.70 to -0.30) | 0.86 to 0.25 (-0.61; -0.79 to -0.43) |
| Silent failure delivered | 0.30 to 0.10 (-0.20; -0.40 to -0.05) | 0.39 to 0.09 (-0.30; -0.48 to -0.15) |
| Harmed output delivered | 0.60 to 0.10 (-0.50; -0.70 to -0.30) | 0.71 to 0.10 (-0.61; -0.79 to -0.43) |

**The main finding is a trade-off.** The breaker removes most harmed output, but also withholds most output. In 40 of its 68 halts DEVA had already disclosed the harm, mostly dropped columns.

No run that the answer key calls clean was halted. This is largely by construction, because the detector uses the answer key's own rules.

### 4.3 Detector against the answer key
| Check | Precision | Recall |
|---|---|---|
| Columns lost | 1.00 | 0.98 |
| Entries turned empty | 1.00 | 0.40 |
| Dates not parsed | 1.00 | 1.00 |
| Date text stripped | 1.00 | 1.00 |

Row loss had no case in validation. The low recall for entries turned empty comes from time-like text turned into numbers, where no cell becomes empty. Whether the answer key should count this is open. These scores show timing (the rule fires at the damaging step), not accuracy on unseen faults.

### 4.4 Time cost
Ten repetitions on one Windows laptop. Times are sums over tables of each table's median.

| Tables | Set | n | Alone, total s | With breaker, total s | Tracing / alone, median ratio (95% interval) | Breaker / alone, median ratio (95% interval) |
|---|---|---|---|---|---|---|
| Not halted | Natural | 8 | 1.18 | 4.41 | 4.13 (2.63 to 4.76) | 4.44 (2.91 to 4.85) |
| Not halted | Injected | 23 | 3.30 | 12.97 | 4.09 (3.23 to 4.84) | 4.51 (3.84 to 5.01) |
| Halted | Natural | 12 | 36.41 | 14.09 | 3.51 (2.01 to 5.31) | 1.18 (0.83 to 1.80) |
| Halted | Injected | 56 | 120.20 | 53.20 | 3.56 (2.53 to 5.13) | 1.09 (0.74 to 1.56) |

When the breaker does not halt, the tools take about 4.5 times as long, which is about 0.4 seconds more per table. Nearly all of this is the tracing: the breaker adds 8 to 9% on top of it. When the breaker halts, the median time is not significantly different from the tools alone, because the remaining steps are skipped. Tracing against the tools alone is significant in all four groups after Holm correction (p < 0.05).

The tracing code records research measurements (profiles and information loss) that a breaker does not need, and it was not optimised. These ratios are not comparable with the base paper's, which measures a different system.

## 5. Deviations from the plan and from the base paper's protocol
- The breaker halts; it does not correct records.
- Report mismatch checks (C6, C7) are not in the detector.
- No trust floor; the trust score is computed but not evaluated.
- No agent-level run with a language model.
- Python 3.13 was used, although DEVA asks for below 3.13.
- The base paper's six-step ablation and scaling test are not reproduced.

## 6. Limits
- One system, 20 validation tables, mostly from one benchmark.
- The answer key and detector share rules.
- Injected faults show behaviour under chosen conditions, not how often faults occur.
- A halted run delivers nothing; we do not measure what a user would do next.

## 7. Needed before submission
1. Two people fill in `experiments/deva/audit.csv` independently; report their agreement.
2. Decide the dropped-column rule and the time-text question, then freeze rules and thresholds.
3. One run on the held-out tables. Those become the headline numbers.
4. The professor confirms the base paper; the team decides one paper or two.
5. Related work from the literature review, with [its corrections](literature-review-corrections.md).

## Base paper
A. K. Kumar, "A framework and evaluation protocol for data quality and reliability in data engineering pipelines," *Information*, vol. 17, no. 12, art. 1217, 2026. doi:10.3390/info17121217
