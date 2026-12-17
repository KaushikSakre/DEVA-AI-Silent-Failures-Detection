# Presentation summary (simple version)

Group "Beyond Tokens". Updated 2026-12-17.
Numbers marked **checked** were confirmed against the saved files on 2026-12-17. All numbers in section 5 are now checked. The per-rule counts (for example 27 tables with merged values) also match `table_runs.json`.

## 1. The idea in three sentences

1. A data-analysis program can finish with **no error** and still give a **wrong answer** that looks believable. We call this a *silent error*.
2. We study one such program, **DEVA**. It cleans a table and prepares it for analysis.
3. We show that DEVA can silently lose data. Next, we will measure how often, and whether DEVA tells the user.

## 2. What we have done (and why)

| What we did | Why | Where to look |
|---|---|---|
| Read DEVA's code and wrote 3 reports on where it can fail | To know what to test | `reports/deva_*.md` |
| Saved fingerprints (hashes) of DEVA's original files | To prove we never changed DEVA | `experiments/baseline/deva_original_manifest.json` |
| Ran 15 small tests that poke DEVA's weak spots | To confirm the weak spots are real | `experiments/logs/deva_probe_results.json`. **Checked:** 14 confirmed, 1 not confirmed (P10b) |
| Downloaded and prepared 9 datasets | Data to test on | `reports/dataset_verification.csv` |
| Built grading code (scorers) for two benchmarks | So scores come from code, not guesses | `silentguard/evaluation/` |
| Built a simple question-answering agent (A0) | A baseline to compare against | `silentguard/agent/` |
| Ran A0 on 50 benchmark questions | First look at how agents fail | `experiments/runs/pilot-a0/`. **Checked:** 41 of 50 correct |
| Built first checks that warn when a step loses data | Early version of our detector | `silentguard/checks/rules.py` |
| Built a demo and a presenter guide | For the class | `Show DEVA.cmd`, `coursework/DEVA_Presenter_Guide.pdf` |
| Adopted the final two-week plan | It tells us exactly what to measure next | `docs/Final_plan.md` |

**Checked:** all 60 unit tests pass.

## 3. The two examples to show

**Example 1: lost dates (question 450).**
A date column was read with the wrong day/month order. 5,280 of 8,736 dates (60%) silently became "missing". The table still had all its rows, and the averages were quietly wrong.

**Example 2: DEVA deletes every column.**
A file with 6 columns went into DEVA's cleaning step. It came out with **0 columns**, and DEVA still printed "Data preprocessing completed successfully". The problem only showed up when the next step tried to read the file.

Careful: in example 2 DEVA's report did list the dropped columns. So it shows a *stop*, not yet proof that DEVA hid the damage.

## 4. How to run the demo

Open `Show DEVA.cmd` in `D:\DEVA-main` and press Enter. That shows example 1 and 2.

| Type | What you see | Internet? |
|---|---|---|
| Enter or 1 | Both examples | No |
| 2 | DEVA on 30 tables | No |
| 3 | A fresh answer from the AI agent | **Yes** (Groq key) |
| 4 | Scorer tests | No |
| 5 | All unit tests (slow) | No |
| 6 | Saved results page | No |
| 7 | The 50-question pilot | No |
| 8 | Latest log | No |

Short on time? Show 1, then 6 and 8. If the internet fails, open `coursework/Open DEVA Results.html`. It has screenshots and works offline. Never show the `.env` file.

## 5. Key numbers

- **Pilot:** 41 of 50 correct (82%). **Checked.** This is a small test, not a benchmark score.
- **DEVA on 30 tables:** 29 finished, 1 stopped. All 29 raised a warning. **Checked** (`coursework/terminal_evidence/table_runs.json`: 29 WARN, 1 STOP; the stopped file is `DES=+2006261.csv`, "No columns to parse from file"). So warnings alone are not useful yet; we must learn which ones are actually harmful.
- **Our check on the 50 saved answers:** it warned on 3 answers: 710, 716 and 450. **Checked** against the official grades: only 450 was wrong (a real error caught); 710 and 716 were correct (2 false alarms). The other 8 wrong answers were not warned. That gives precision 1/3, recall 1/9 and 39 of 41 correct answers left alone. We wrote the check after seeing question 450, so this is practice data, not a fair test.

## 6. What is not done yet (say this clearly)

- The real DEVA app (with the AI agents) has **never been run**. We tested only its tools directly.
- The circuit breaker, trust score and typed operators are **not built**.
- The big two-week experiment has **not started**. It is described in `docs/Final_plan.md`.
- Our 15 weak-spot tests use made-up tables. They prove a problem exists, not how often it happens.

## 7. What comes next (the final plan)

Compare three things for each table: the **original**, the **saved output** and **DEVA's own report**. If data was harmed and the report does not say so, that is a *disclosure gap*.

1. Prepare about 40 real tables and about 150 copies with deliberately injected faults.
2. Build the checks (C1 to C7) that find harm.
3. Build the detector, the trust score and the breaker, and compare with and without the breaker.
4. Run the full DEVA agents on 10 to 12 tables if we have AI access.

## 8. Likely questions

- **Why not just count rows?** Both examples kept their rows. The loss was inside the data.
- **29 of 29 warnings: is that perfect?** No. It means the warnings fire too often. We need to label harmful cases to measure accuracy.
- **Did the agent score 100%?** No: 41 of 50.
- **Why not fix DEVA?** We need the original to compare with.

## 9. Where the logs are

| Log | Location |
|---|---|
| What changed, by date | `docs/CHECKLIST.md` (Log table at the bottom) |
| Choices and reasons | `docs/decisions.md` |
| What each part did | `docs/implementation/01` to `10` |
| Demo runs (local only) | `coursework/demo_logs/` |
| Pilot records (local only) | `experiments/runs/pilot-a0/` |
| Weak-spot test results | `experiments/logs/deva_probe_results.json` |

Local-only folders (`raw/`, `processed/`, `coursework/`, `experiments/runs/`) are not on GitHub.
