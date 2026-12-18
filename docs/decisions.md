# Decisions

One row per choice that affects later work. Add new rows at the bottom. To change a decision, add a new row that says which one it replaces.

| # | Date | Decision | Why |
|---|---|---|---|
| D1 | 2026-11-14 | RADAR is the primary base paper; AutoVal and Data Interpreter support it | Closest problem; they cover corruption detection and single-table agents |
| D2 | 2026-11-14 | Final six: KramaBench, DABStep, DA-Code, InfiAgent-DABench, AutoVal Flights, AutoVal FBPosts | Four task benchmarks and two real-error datasets, each with a published number |
| D3 | 2026-11-14 | MAST-Data replaces the two Pathak trajectory datasets | Pathak data is not public |
| D4 | 2026-11-14 | Do not change `deva_ai/` until a live baseline is captured | Otherwise there is no "before" system to compare with |
| D5 | 2026-11-14 | No rows removed in preprocessing; flag problems instead | Duplicates, gaps and corrupted rows are what the system must detect |
| D6 | 2026-11-14 | Split before fitting; seed 42; time-ordered or grouped splits where records are related | Avoid leakage |
| D7 | 2026-11-14 | Natural and injected failures are kept and reported separately | Injected results do not show real failure rates |
| D8 | 2026-12-11 | Data and coursework files stay out of the repository | Size limits, unconfirmed licences, personal details |
| D9 | 2026-12-11 | The DEVA snapshot copy was removed; hashes remain in `experiments/baseline/` | It duplicated `deva_ai/` exactly. The repository's first commit preserves the original |
| D10 | 2026-12-11 | Each part of the project has a record in `docs/implementation/` | So people and agents know what was done and why |
| D11 | 2026-12-11 | One `AGENTS.md`, at the project root; other documents in `docs/` | Two copies caused confusion, and AI tools read the root file automatically |
| D12 | 2026-12-11 | Our own code lives in `silentguard/`, separate from `deva_ai/` | Shows what we started with and what we built, and keeps the baseline untouched |
| D13 | 2026-12-11 | Proposed, for team approval: grade with code, then people, then a checked AI judge; record traces locally; at least 3 repeats; AI judges as comparison baselines | From the four evaluation videos; see `evaluation-design.md` |
| D14 | 2026-12-11 | Proposed, for team approval: pass/fail labels; report pass^3; audit answer keys; monitor rests on rule-based checks | From the evals FAQ, Anthropic's article and arXiv:2601.08778 |
| D15 | 2026-12-11 | Proposed, for team approval: add a grounded-numbers baseline (B0); checks may answer not applicable | A cheap check that needs no correct answer, and shows what checking only the answer misses |
| D16 | 2026-12-11 | Proposed, for team approval: the runtime never sees answer keys; checks are replayable functions of saved records | Keeps detector results meaningful and cheap to re-score |
| D17 | 2026-12-11 | Model providers are Groq and/or Gemini (user) | Available to the team |
| D18 | 2026-12-11 | Use official scoring code unchanged, but count unanswered tasks as failures | Comparable scoring without rewarding skipped questions |
| D19 | 2026-12-11 | Pilot agent model is `openai/gpt-oss-120b` on Groq; a different model will judge | Largest general model the key offers; a judge should not grade itself |
| D20 | 2026-12-11 | Model-written code runs behind a code guard in a separate process | No stronger sandbox is set up yet; acceptable only for public benchmark data |
| D21 | 2026-12-11 | Report a second, numeric score beside the official one; work in batches, 20 then 50 (user) | The official scorer fails equal numbers written differently; check the evaluation before scaling up |
| D22 | 2026-12-11 | Checks are plain code over counts and only warn; no AI judge or extra agents for now | Free, repeatable, and simple enough to explain; stopping needs severity levels first |
| D23 | 2026-12-11 | Work through the plan in order; run the live DEVA app last (user) | Measure and build first; the app run needs extra installation |
| D24 | 2026-12-15 | Proposed for the two-week paper only, evaluate DEVA transformations with independent downstream calculations and compare alert policies on identical traces | DEVA has no question interface. This separates harmful changes from routine warnings and keeps A0 results separate. |
| D25 | 2026-12-16 | Keep the class demo offline. Show saved results immediately and store fresh checks in separate timestamped logs | The team can present without API access and distinguish historical pilot evidence from a local rerun. |
| D26 | 2026-12-16 | Supersede D25 for the launcher. Offer fresh runs first, with a separate Groq option and saved evidence menu | The presenter needs to demonstrate execution on request while controlling API use. |
| D27 | 2026-12-17 | Use the user’s Final_plan.md for the two-week study in place of the D24 proposal. Compare input, saved output and report for harmful changes and disclosure. | The final plan prioritises tool evaluation and the breaker comparison. Warnings alone cannot establish undisclosed harm. |
| D28 | 2026-12-17 | Base set is 40 tables: 39 InfiAgent-DABench CSVs plus a 20,000-row seeded sample of DABStep payments. Split 20 validation / 20 held-out by size (pairs of neighbours, seed 42), made before any fault is injected. Online Retail (.xlsx) and Drug Reviews are not on disk, so there is no .xlsx input | Final_plan.md asks for about 40 tables; we record what exists and do not invent the rest |
| D29 | 2026-12-17 | Injected junk tokens must be text that pandas keeps (`unknown`, `1,200`, `$12`). Not `N/A`, `NA`, `null`, `nan` | pandas reads those as empty on load, so the damage would happen before DEVA runs. Found by a failing test |
| D30 | 2026-12-17 | Oracle v0: constant columns and ID-named all-distinct columns may be dropped without harm. C2, C3 and C5 are never "disclosed", because DEVA's report has no field for lost entries, unparsed dates or stripped characters. A wrong report (C6, C7) and unexplained row loss (C4) are not disclosure | Makes the disclosure gap computable. These rules are provisional until two people audit 30 steps (plan, day 4) |
| D31 | 2026-12-17 | Our trust score: per step, the mean over original columns of the fall in Shannon entropy (numbers cut into 10 equal-count bins; an empty cell counts as a value); a removed column is a full loss; trust = 1 minus the running sum, floored at 0 | Our own heuristic, not Liu 2026. Thresholds will be set on validation tables only |
| D32 | 2026-12-18 | Day 1-3 catch-up. The base set is now 38 InfiAgent-DABench CSVs + a 20,000-row sample of DABStep payments + a 20,000-row seeded sample of UCI Online Retail (`.xlsx`), still 40 tables, split 20/20 before injection (replaces D28's table list). Drug Reviews is not on disk. The oracle reads `.xlsx` with `read_excel`. The first-pass runs were moved to `experiments/runs/deva_eval_first_pass_20261217/` (local) | D28 wrongly said Online Retail was not on disk (it is in `raw/_extracted/UCI_OnlineRetail/`); the plan wants Excel input exercised. Nothing had been audited or tuned, so re-staging before the audit is safe. The xlsx sample file is rewritten on each stage run, so its file hash changes between runs; the manifest hash is the one that counts |
| D33 | 2026-12-18 | The day 4 audit covers every harmful check on the 20 validation tables (17 flags: C1 10, C2 5, C5 2) plus the 6 clean validation runs as controls, 23 rows, not 30. Held-out tables are not opened. More flags for the 30-step target will come from the injected copies (day 5) and be added to the same sheet | Validation has only 17 flags; padding with held-out flags would let held-out results shape the oracle rules, which the plan forbids |
