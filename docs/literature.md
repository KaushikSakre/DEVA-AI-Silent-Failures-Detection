# Literature

No separate literature review document was available when this was written (2026-12-11). This is compiled from the group's dataset selection document and from checks made on 2026-11-14. **"Checked"** means an agent confirmed the stated numbers in the source; descriptions of methods come from the selection document unless noted.

## Base papers

**2026-12-26:** for the conference paper the proposed base paper is GIDCL (M. Yan et al., Proc. ACM Manag. Data 2(6), 2024, <https://doi.org/10.1145/3698811>). Table 3 read and copied into [final-paper-plan.md](final-paper-plan.md). The papers below are now related work.

### RADAR — primary
H. Yan, L. Deng, Z. Wang, Y. Wang and C. Liu, "Fail Loudly: An Auditable Runtime for Agentic Data Analysis," arXiv:2609.32528, 2026. <https://arxiv.org/abs/2609.32528>

- **Idea:** evidence-preserving exploration, typed operators (Discover, Bash, Scan, UnionScan, Probe, Query, Python, Answer) and runtime checks that reject an operation or return feedback for a limited repair.
- **Results (checked):** KramaBench 0.723 / 0.747; DA-Code 52.9; DABStep 52.4. Silent errors fell from 405 to 289.
- **We reuse:** operator design, checks, three benchmarks, silent-error and non-delivery measures.
- **We add:** a trust signal tracked across steps and a circuit breaker.
- **Limit:** no public code found, so a baseline must be rebuilt from the description.

### AutoVal — data quality
S. Redyuk, Z. Kaoudi, V. Markl and S. Schelter, "Automating Data Quality Validation for Dynamic Data Ingestion," EDBT 2021. <https://doi.org/10.5441/002/edbt.2021.07>

- **Idea:** statistics for each incoming batch, and nearest-neighbour novelty detection trained on earlier batches, without labelled errors.
- **Results (checked):** ROC AUC 95% on Flights and FBPosts; hand-tuned Deequ 100% and 92%.
- **We reuse:** batch statistics, time-ordered evaluation, datasets.
- **We add:** the same detection inside an agent run.

### Data Interpreter — agent and benchmark
S. Hong et al., "Data Interpreter: An LLM Agent for Data Science," arXiv:2402.18679, 2024. <https://arxiv.org/abs/2402.18679>

- **Idea:** break a task into a graph of subtasks, generate and verify code, refine.
- **Result (checked):** InfiAgent-DABench accuracy 75.9% to 94.9%.
- **We reuse:** the benchmark and the agent design.
- **We add:** silent-error detection.

## Related work

| Paper | Use | State |
|---|---|---|
| D. Pathak et al., "Detecting Silent Failures in Multi-Agentic AI Trajectories," arXiv:2511.04032 | Failure types for traces | Checked: data not publicly released |
| D. Liu, "Silent Failure in LLM Agent Systems: The Entropy Principle…," arXiv:2606.08162 | Basis of the entropy / Trust Margin idea | **Not read or checked.** Required before phase 7 |
| M. Cemri et al., "Why Do Multi-Agent LLM Systems Fail?", arXiv:2503.13657 | MAST-Data and its 14 failure modes | Dataset downloaded |

## Dataset papers

| Dataset | Paper |
|---|---|
| KramaBench | E. Lai et al., ICLR 2026 (citation from selection document) |
| DA-Code | Y. Huang et al., EMNLP 2024, arXiv:2410.07331. Its own best result was 30.5% |
| DABStep | A. Egg et al., arXiv:2506.23719 |
| InfiAgent-DABench | X. Hu et al., ICML 2024 |
| Flights | X. Li, X. L. Dong et al., PVLDB 6(2), 2013 |

## The gap we claim

RADAR checks each operation against evidence but, as the selection document reads it, does not track degradation across the whole run or stop the run when it builds up. That is the opening for the trust signal and circuit breaker. **Before writing this as a contribution**, confirm it against the RADAR text and search for newer work.

## Evaluation method sources

Practitioner sources are listed in [evaluation-design.md](evaluation-design.md). One research paper bears on our results:

T. Jin, Y. Choi, Y. Zhu and D. Kang, "Pervasive Annotation Errors Break Text-to-SQL Benchmarks and Leaderboards," arXiv:2601.08778, 2026. Code and corrected data: <https://github.com/uiuc-kang-lab/text_to_sql_benchmarks> (not opened by us).

- **Finding (read in part):** annotation error rates of 52.8% (BIRD Mini-Dev) and 62.8% (Spider 2.0-Snow); after correcting a 100-example sample, 16 agents' scores changed by -7% to +31% (relative) and ranks moved by up to 9 places.
- **Use:** motivates auditing answer keys before calling a run a silent error, and supports the case that believable wrong results pass unnoticed.
