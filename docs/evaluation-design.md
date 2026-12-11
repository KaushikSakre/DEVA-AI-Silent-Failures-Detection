# Evaluation design

Status: **proposed**, 2026-12-11. Nothing here is built or run yet. It adds detail to phases 2, 5 and 8 of [PLAN.md](PLAN.md).

## 1. Sources

Four videos the team chose, read from transcripts. They are practitioner advice, not peer-reviewed research, and none of their numbers has been reproduced by us.

| # | Source | What we take |
|---|---|---|
| 1 | Refund agent with seven DeepEval metrics ([code](https://github.com/Mohamad-Hachem/LangChain_Agent_Evaluation_System), no licence file: do not copy) | Test cases with expected answer and tools; scoring a recorded trace |
| 2 | Overview of agent evaluation | Test each part; offline and online; turn failures into tests |
| 3 | LangChain, observability and evaluation ([article](https://www.langchain.com/blog/agent-observability-powers-agent-evaluation)) | Run, trace and thread levels; online checks have no ground truth |
| 4 | Evaluating a text-to-SQL data agent | Read failures first; check the grader; validate the judge; repeat runs |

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
3. **AI judge**, only for what code cannot check. Use a different model from the agent, one rule at a time, and compare it with human labels before using its scores.

DeepEval-style metrics (plan quality, step efficiency and so on) may be used to explore. They are not headline results.

## 4. Error analysis before the taxonomy

1. Run the baseline agent.
2. Read traces and note the **first** thing that went wrong in each.
3. Group and count. Aim for at least 100 traces.
4. Write the failure categories from what was found, then map them to the planned five (wrong scope, transformation, calculation, output, fabricated data).
5. Turn each new failure into a test case.

## 5. Testing the detector

Our monitor is itself a grader, so it is measured against labels.

| Measure | Meaning |
|---|---|
| Recall | Share of silent errors it caught |
| Precision | Share of its alarms that were real |
| False-stop rate | Correct runs it stopped |

**Proposed comparison baselines**, so we can show the monitor is worth building:
- B1: a simple AI judge ("is this answer correct?")
- B2: an AI judge with a rule-by-rule rubric
- B3: counting failed checks
- Ours: the trust / entropy monitor

## 6. Rules for running

- Run each task at least **3 times**. Report average score and the share of tasks correct on every run.
- Develop on development tasks only. A fix tested on the tasks used to write it proves little.
- After any change, rerun the whole development set, because one fix can break something else.
- Fix reference dates and record model, prompt version and settings with every run.

## 7. Still open

- Which model is the agent and which is the judge.
- Who labels, and how many traces they can read.
- Cost of three repeats across the benchmarks.
- Whether DeepEval installs on the project machine (not tried).
