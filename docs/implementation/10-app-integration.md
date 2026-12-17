# 10 — App integration and write-up

Status: **class progress draft prepared, app integration pending**. Plan: [PLAN.md](../PLAN.md), phase 9. Needs: parts 07–09.

## Why
Lets a user see why a result was stopped or flagged, and lets others reproduce the work.

## Planned work
- Show the evidence log and breaker status in the Streamlit app
- Write reproduction instructions and have a second person follow them
- Write the report or paper
- Check licences before sharing anything

## Planned files
- `deva_ai/` (only after the baseline is captured)

## How we will know it works
A teammate regenerates one result table from a clean setup.

## What was done
### Presenter guide, 2026-12-17
Prepared coursework/DEVA_Presenter_Guide.pdf from local presenter_notes.txt and make_guide.py in coursework. Page 1 links to all eight launcher options. Pages 10–13 explain the user-supplied Final_plan.md, disclosure gap, hypotheses, checks and likely questions. The guide separates earlier evidence from planned results. The six-column response lists the loss, so success alone cannot establish a disclosure gap.

Checked the menu against show_progress.py, inspected the rendered pages and counted 13 pages and 21 internal links. No demonstration or experiment was run. The final plan’s held-out study remains open.

### Presentation summary, 2026-12-17
Wrote [presentation-summary.md](../presentation-summary.md). It lists each finished part, the reason, the file to open and the launcher option that shows it. It also gives the quotable numbers with sources, the honest limits, likely questions and a table of every log. Numbers were copied from records 03, 05 and 07 and the checklist log, not rerun. No demonstration or experiment was run.

### Live class demo, 2026-12-16
Double-click `Show DEVA.cmd` at the project root. It opens the menu in `show_progress.py`. Press Enter for the date comparison and DEVA preprocessing on a temporary copy, 2 for all training tables, 3 for one new Groq A0 answer, 4 for scorer tests or 5 for the suite. Options 6 and 7 show saved evidence, 8 opens the log folder and 0 exits. Option 3 alone uses API quota. It sends the training question, table preview and tool outputs to Groq. The grader loads the key after the agent finishes. A fresh answer may differ from the earlier pilot.

Open `coursework/Open DEVA Results.html` directly for an offline presentation, or `coursework/DEVA Results.txt` for the plain log. The HTML embeds 28 terminal captures. Only the underlying file links require the project layout. Options 1 through 5 save new timestamped text files under `coursework/demo_logs/`. Those checks do not update the historical results.

To rebuild, run `python show_progress.py --build`. The template is `docs/demo-template.html`. Inputs include local pilot-a0 records, the saved date check, table runs, DEVA tool response, screenshots, record 05 and the probe log. The ignored coursework and run records are absent in a fresh clone. Live examples require the local DABench tables and Python dependencies.

Checked the HTML in Edge and verified the seven file links. The earlier launcher reproduced 5,280 missing dates versus zero and a successful tool message with zero columns. The original CSV stayed untouched. The expanded live menu was left unexecuted for the presenter. Live app evaluation is still open.

### Earlier drafts
2026-12-16. Prepared local coursework/BeyondTokens_Progress_16Dec2026.pdf and its PNG preview for class. The draft separates pilot grades, preliminary review and DEVA tool warnings so readers can check each claim.

## Results
Checked the rendered page, 41/50 passes in pilot-a0/summary.json, question 450 in trials.jsonl and the three warnings in trials_checked.jsonl. See records 05–07 for interpretation. No new run or submission.

## Still open
- Submission deadlines are not recorded

## Terminal evidence, 2026-12-16
The full class copy is coursework/BeyondTokens_Complete_Evidence.pdf. Pages 7–15 add 18 Windows console captures covering the suite, planning files, preprocessing, hashes, graders, records, agent, replay, metrics and checks. The original 28 screenshots are in coursework/BeyondTokens_Terminal_Screenshots.zip. Verified the page renders, image count and ZIP integrity.

Run python -m unittest discover -s tests -t . to check all 60 tests. The local coursework.terminal_evidence.inventory and coursework.terminal_evidence.audit_scores modules verified 20 baseline hashes and all 50 saved official grades. Both scorers accepted their reference answers and rejected the wrong controls (257 DABench and 10 DABStep). The original preprocessing log and pilot were reused. The live app, monitor and breaker remain open.

The six-page coursework/BeyondTokens_Progress_DEVA_Evidence.pdf adds two terminal captures to separate reproduced defects from review findings. Run probe_review.py and other_risks.py under coursework/terminal_evidence from the repository root to display summaries of the saved probe log and failure surface. Verified page 6 and ten embedded captures. The live application remains untested.

Use coursework/BeyondTokens_Progress_Terminal_Review.pdf for the five-page version. Page 5 shows the terminal output of python coursework/terminal_evidence/review_misses.py matching all nine failed IDs in pilot-a0/grades.jsonl to record 05. The preliminary review assigns one primary agent error, six key or scorer issues and two question issues. Task 743 also has a separate file claim. Verified the rendered page and eight captures. Team review remains open.

The updated class copy is coursework/BeyondTokens_Progress_Terminal_Final.pdf. Page 4 adds two console views of the training table results and the actual preprocessing response. Checked the render and seven embedded captures. The earlier three-page version is retained.

Pages 2 and 3 use four direct Windows console screenshots so reviewers can see the commands and outputs. The commands read existing pilot summaries and records, rerun the date check and call preprocess on DES=+2006261.csv. The table changed from (329, 6) to (329, 0). All 14 tests passed with python -m unittest tests.test_deva_checks. Verified both rendered pages. The pilot and live app were not run for these captures.

## Evidence appendix, 2026-12-16
Added seven browser screenshots of formatted local records to coursework/BeyondTokens_Progress_with_Screenshots.pdf. Pages 2–4 show the baseline and replay, the final successful step and grade for 450, and the synthetic probe plus written DEVA findings. Checked all rendered pages. The live app remains untested.

To verify the fresh date check, match baro_2015.csv to the input SHA-256 in pilot-a0/steps.jsonl. Strip column name whitespace and parse DATE TIME with pandas.to_datetime and errors='coerce'. On 8,736 rows, dayfirst=True produced 5,280 missing dates and dayfirst=False produced zero. The pilot logs were unchanged.
