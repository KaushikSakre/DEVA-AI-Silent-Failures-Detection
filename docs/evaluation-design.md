# Evaluation design

Status: **proposed**, 2026-12-11. Nothing here is built or run yet. It adds detail to phases 2, 5 and 8 of [PLAN.md](PLAN.md).

Words used here: a **task** is one test; a **trial** is one attempt at it; the **outcome** is what actually resulted, as opposed to what the agent said.

## 1. Sources

Five videos (read from transcripts) and three articles the team chose. We have reproduced none of their numbers. Only source 7 is a research paper.

| # | Source | What we take |
|---|---|---|
| 1 | Refund agent with seven DeepEval metrics ([code](https://github.com/Mohamad-Hachem/LangChain_Agent_Evaluation_System), no licence file: do not copy) | Test cases with expected answer and tools; scoring a recorded trace |
| 2 | Overview of agent evaluation | Test each part; offline and online; turn failures into tests |
| 3 | LangChain, observability and evaluation ([article](https://www.langchain.com/blog/agent-observability-powers-agent-evaluation)) | Run, trace and thread levels; online checks have no ground truth |
| 4 | Evaluating a text-to-SQL data agent | Read failures first; check the grader; validate the judge; repeat runs |
| 5 | H. Husain and S. Shankar, [evals FAQ](https://hamel.dev/blog/posts/evals-faq/) (read in part) | Error analysis; pass/fail labels; testing a judge; guardrails versus evaluators |
| 6 | Anthropic, [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents), Jan 2026 | pass^k; grade outcomes; start small; read transcripts |
| 7 | T. Jin et al., [annotation errors in text-to-SQL benchmarks](https://arxiv.org/abs/2601.08778) (read in part) | Benchmark answer keys can be wrong |
| 8 | Observability and eval video with [waku-agent](https://github.com/shenseanchen/waku-agent) (code MIT; `hosted/` and brand excluded) | Rule-based checks on a finished turn that need no correct answer |

Video 4 is closest to our problem. It reports that a simple "is this correct?" AI judge caught only 5 of 26 labelled failures, because a wrong number in a tidy table looks right. That is one small example, but it is the failure we study.

## 2. What we record

One local JSON line per step (run) and one per task (trace). No hosted tracing service, so prompts and data stay on our machines.

| Level | Fields |
|---|---|
| Step | task id, step number, operator, arguments, input file hashes, rows and columns before and after, column types, warnings, check results, tokens, seconds |
| Task | configuration, model, repeat number, final answer, score, error raised, breaker action, total tokens and seconds |

Store counts, types and hashes, not whole tables. Threads (multi-turn) are out of scope for now.

## 3. How we grade

Use them in this order.

1. **Code.** The benchmark's own scorer decides whether an answer is right.
2. **People.** Read failed *and* passed traces. Check the scorer wiring before trusting any score.
3. **AI judge**, only for what code cannot check. Use a different model from the agent, one judge per failure type, allow an "unknown" answer, and compare it with human labels before using its scores.

Each check or label is **pass or fail**, not a rating. A check may also answer **not applicable** when the record cannot settle it. Grade the **outcome**, not the exact order of steps, since a different valid path should not fail.

DeepEval-style metrics (plan quality, step efficiency and so on) may be used to explore. They are not headline results.

## 4. Error analysis before the taxonomy

1. Run the baseline agent. Starting with 20 to 50 tasks drawn from failures is enough to begin.
2. Read traces and note the **first** thing that went wrong in each. Label at least the first 30 yourselves before asking a model to help group them.
3. Group and count. Aim for at least 100 traces.
4. Write the failure categories from what was found, then map them to the planned five (wrong scope, transformation, calculation, output, fabricated data).
5. Turn each new failure into a test case.

Two people label a shared sample independently and report their agreement (Cohen's kappa).

## 5. Testing the detector

Our monitor is itself a grader, so it is measured against labels.

| Measure | Meaning |
|---|---|
| Recall | Share of silent errors it caught |
| Precision | Share of its alarms that were real |
| False-stop rate | Correct runs it stopped |

Recall is the true positive rate; also report the true negative rate (correct runs left alone). Any AI judge gets separate example, development and final test sets, with about 30 to 50 passes and 30 to 50 failures in the last two.

**A design consequence.** The circuit breaker is a *guardrail*: it acts during the run. Source 5 advises that guardrails be fast and rule-based, and that AI judges rarely sit in that position. So the monitor should rest on deterministic checks, and any model-based signal must justify its extra time and cost.

**Proposed comparison baselines**, so we can show the monitor is worth building:
- B0: a grounded-numbers check (do the numbers in the answer appear in a tool output?), as in source 8
- B1: a simple AI judge ("is this answer correct?")
- B2: an AI judge with a rule-by-rule rubric
- B3: counting failed checks
- Ours: the trust / entropy monitor

### What source 8 shows, and what it misses

Its checks (read in `waku/ops/turn_evals.py`) include: numbers in the reply appear in a tool output or the user's message (passes at 90%); failed tool calls are retried or mentioned; stated spend matches the record; cost is within budget. They grade a finished turn and never stop it.

For data analysis the grounded-numbers check is not enough. If the agent runs a query with the wrong filter or join, the wrong number **is** in the tool output, so the check passes. Catching that needs checks on how the number was produced (rows before and after, join keys, filters, types), which is what our operators record.

## 6. Rules for running

- Run each task at least **3 times**. Report average score, and **pass^3**: the share of tasks correct on all three trials.
- Start every trial from a clean state.
- Develop on development tasks only. A fix tested on the tasks used to write it proves little.
- After any change, rerun the whole development set, because one fix can break something else.
- Fix reference dates and record model, prompt version and settings with every run.

## 7. Checking the benchmark labels

Source 7 reports annotation errors in 52.8% of the BIRD Mini-Dev examples and 62.8% of the Spider 2.0-Snow examples it studied, enough to reorder leaderboards. We do not use those two benchmarks, so the rates do not transfer to ours. The risk does: a wrong answer key turns a correct run into a false "silent error", or hides a real one.

- Before counting a failure, a person checks the answer key as well as the agent.
- Keep a log of doubtful labels. Never change gold files silently.
- Report scores with the original labels; show corrected-label scores separately.
- The paper's examples of quiet mistakes (joining on a non-unique key, missing aggregation, ignored format conversion, row inflation) are candidates for validation checks.

## 8. Still open

- Which Groq or Gemini model is the agent and which is the judge.
- Who labels, and how many traces they can read.
- Cost of three repeats across the benchmarks.
- Whether DeepEval installs on the project machine (not tried).
