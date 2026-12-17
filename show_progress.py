"""Offline class demo. Run python show_progress.py or double-click Show DEVA.cmd."""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime
from html import escape
from pathlib import Path

# Where things are: project folder, coursework folder (local only), the pilot run, saved evidence,
# the offline report we build, and the folder for demo logs.
ROOT = Path(__file__).resolve().parent
WORK = ROOT / "coursework"
PILOT = ROOT / "experiments/runs/pilot-a0"
EVIDENCE = WORK / "terminal_evidence"
REPORT = WORK / "Open DEVA Results.html"
RUNS = WORK / "demo_logs"


# Small file helpers: read text, read JSON, read a JSONL file of the pilot.
def read(path):
    return path.read_text(encoding="utf-8-sig")


def load(path):
    return json.loads(read(path))


def records(name):
    return [json.loads(line) for line in read(PILOT / name).splitlines() if line.strip()]


# Build one HTML section (a titled table) for the offline report.
def section(number, title, note, rows, headings):
    parts = [f'<section id="s{number}"><small>0{number}</small><h2>{escape(title)}</h2>',
             f'<p>{escape(note)}</p><div class="scroll"><table><thead><tr>']
    parts.extend(f'<th>{escape(key)}</th>' for key in headings)
    parts.append('</tr></thead><tbody>')
    for row in rows:
        parts.append('<tr>' + ''.join(f'<td>{escape(str(cell))}</td>' for cell in row) + '</tr>')
    return ''.join(parts) + '</tbody></table></div></section>'


# Embed the saved terminal screenshots into the report, grouped by topic.
def gallery():
    archive = WORK / "BeyondTokens_Terminal_Screenshots.zip"
    if not archive.exists():
        return '<p>Local screenshot archive unavailable.</p>'
    groups = [(2, 'Pilot and replay'), (4, 'Date parsing and column removal'),
              (7, 'All training tables and the success message'), (10, 'Grade review and DEVA probes'),
              (13, 'Tests, project plan and data inventory'), (16, 'Scorers and numeric review'),
              (21, 'Records, agent, configuration and question 450'),
              (24, 'Metrics and DEVA wrappers'), (28, 'Rules, controls and replay tests')]
    parts = []
    with zipfile.ZipFile(archive) as files:
        names = sorted(n for n in files.namelist() if n.endswith('.png'))
        start = 0
        for end, title in groups:
            parts.append(f'<details><summary>{title}</summary>')
            for name in names[start:end]:
                data = base64.b64encode(files.read(name)).decode()
                parts.append(f'<img loading="lazy" alt="{escape(name)}" src="data:image/png;base64,{data}">')
            parts.append('</details>')
            start = end
    return ''.join(parts)


# Read the SAVED results (pilot, table runs, probes, date check) and prepare the report.
# It first checks that the files agree with each other, and stops with an error if they do not.
# Returns: summary numbers, short log, detailed log, HTML pages.
def snapshot():
    grades, trials = records("grades.jsonl"), records("trials.jsonl")
    checked, steps = records("trials_checked.jsonl"), records("steps.jsonl")
    config = load(PILOT / "config.json")
    tables = load(EVIDENCE / "table_runs.json")
    response = load(EVIDENCE / "tool_response.json")
    dates = load(WORK / "progress_evidence/date_check.json")
    probes = load(ROOT / "experiments/logs/deva_probe_results.json")["results"]
    keys = [r['task_id'] for r in grades]
    if len(set(keys)) != len(keys) or any(sorted(keys) != sorted(r['task_id'] for r in group)
                                         for group in (trials, checked)):
        raise ValueError("The pilot files contain duplicate or unmatched task IDs.")
    # The 9 failed tasks must match the 9 rows of the written review.
    failed = {g['task_id'] for g in grades if g['result'] == 'fail'}
    review = read(ROOT / 'docs/implementation/05-analyst-agent.md').split('### All 9 official failures')[-1]
    misses = [[s.strip().replace('*', '').replace(chr(96), '') for s in line.strip('|').split('|')]
              for line in review.splitlines() if re.match(r'^\| \d+ \|', line)]
    if {'dabench-' + row[0] for row in misses} != failed:
        raise ValueError("The review and pilot grades disagree. Check the saved run.")
    row450 = next(r for r in trials if r['task_id'] == 'dabench-450')
    step = next(r for r in steps if r['task_id'] == 'dabench-450' and r['step'] == 3)
    passed = sum(g['result'] == 'pass' for g in grades)
    flagged = [r['task_id'] for r in checked if r['warned']]
    completed = sum(t['status'] != 'STOP' for t in tables)
    warned = sum(t['status'] == 'WARN' for t in tables)
    lost = dates['dayfirst=True / missing']
    summary = [
        ('Official passes', f'{passed}/{len(grades)}'),
        ('Saved steps', str(len(steps))),
        ('Dates lost on 450', f"{lost / dates['rows']:.1%}"),
        ('Tables warned', f'{warned}/{completed}')]
    # One line per DEVA probe: reproduced, not reproduced, or only found by reading the code.
    cases = []
    for r in probes:
        status = ('Code review' if r['probe'] in ('P12', 'P13') else
                  'Reproduced' if r['confirmed'] else 'Not reproduced')
        cases.append((r['probe'], status, r['claim']))
    table_rows = [(t['file'], t['status'], t.get('error') or ', '.join(t.get('rules', []))) for t in tables]
    log = ['BEYOND TOKENS  /  Saved results  /  ' + config['run_id'], config['model'],
           *[f'{k}: {v}' for k, v in summary], 'Replay warnings: ' + ', '.join(flagged),
           '', 'Question 450  /  Monthly wind speed',
           f"Missing dates: {lost:,} of {dates['rows']:,} with day-first parsing, "
           f"{dates['dayfirst=False / missing']} with month-first parsing.",
           row450['answer'], '', 'DEVA preprocessing  /  DES=+2006261.csv',
           f"{response['original_shape']} -> {response['final_shape']}", response['message'],
           'The CSV handoff then failed. A warning alone does not prove an error.',
           '', 'Implemented: benchmark scoring, agent, execution logs, metrics, checks and replay.',
           'Pending: live DEVA app evaluation, entropy monitor and circuit breaker.']
    pages = [
        section(1, 'What happened on question 450?', 'The final step returned monthly averages. The row count stayed unchanged even as the conversion lost dates.',
                [('Before / after', f"{step['rows_before']} / {step['rows_after']} rows"),
                 ('Day-first parsing', f"{lost:,} missing dates out of {dates['rows']:,}"),
                 ('Month-first parsing', str(dates['dayfirst=False / missing']) + ' missing dates'),
                 ('Original answer', row450['answer']), ('Replay warnings', ', '.join(flagged))],
                ('Evidence', 'Saved result')),
        '<details><summary>Open the original Python step</summary><pre>' + escape(step['arguments']['code']) + '</pre></details>',
        section(2, 'DEVA reported success with no columns left', 'The file-level preprocessing tool ran on a copy of DES=+2006261.csv. Reading the output CSV then failed.',
                [('Input shape', response['original_shape']), ('Output shape', response['final_shape']),
                 ('Tool message', response['message']), ('Dropped columns', ', '.join(response['columns_dropped']))],
                ('Field', 'Tool response')),
        section(3, 'Official misses', 'Preliminary AI review awaiting team verification. The key issue on 743 coexists with an unsupported file claim.',
                misses, ('Task', 'Primary issue', 'Review notes')),
        section(4, 'Training tables', f'{completed} of {len(tables)} tables completed both DEVA tools. A warning means a change needs review. STOP means the pipeline failed.',
                table_rows, ('File', 'Status', 'Triggered rules or error')),
        section(5, 'DEVA failure points', 'Synthetic examples establish possible failures. P12 relies on code inspection and P13 tests only one flag name. P10b was not observed.',
                cases, ('Probe', 'Evidence', 'Claim tested'))]
    detailed = log.copy()
    for title, rows in [('Preliminary review', misses), ('DEVA tables', table_rows), ('Synthetic probes', cases)]:
        detailed.extend(['', title.upper(), *[' | '.join(row) for row in rows]])
    return summary, log, detailed, ''.join(pages)


# Write the offline HTML report and the plain-text log from the saved results.
def build():
    summary, log, detailed, content = snapshot()
    cards = ''.join(f'<div><b>{value}</b>{title}</div>' for title, value in summary)
    links = [('Pilot summary', PILOT / 'summary.json'), ('Replay', PILOT / 'summary_checked.json'),
             ('DEVA tool response', EVIDENCE / 'tool_response.json'), ('Table logs', EVIDENCE / 'table_runs.json'),
             ('Probe log', ROOT / 'experiments/logs/deva_probe_results.json'),
             ('Paper plan', ROOT / 'docs/two-week-paper-plan.md'), ('Full PDF', WORK / 'BeyondTokens_Complete_Evidence.pdf')]
    sources = ''.join(f'<a href="{Path(os.path.relpath(path, WORK)).as_posix()}">{label}</a>'
                      for label, path in links if path.exists())
    template = read(ROOT / 'docs/demo-template.html')
    for key, value in [('cards', cards), ('content', content), ('gallery', gallery()), ('links', sources)]:
        template = template.replace('<!--' + key + '-->', value)
    REPORT.write_text(template, encoding='utf8')
    (WORK / 'DEVA Results.txt').write_text('\n'.join(detailed), encoding='utf8')
    print('\n'.join(log))
    print('\nOffline report:', REPORT)
    return detailed


# Menu option 1 (live, no internet): show the date loss and DEVA removing all columns.
def live():
    print("LIVE DEMO  /  Reading the source CSVs. Loading pandas and the DEVA tools...")
    import pandas as pd
    from silentguard.checks.rules import conversion_losses
    from silentguard.operators.deva import tools
    data = ROOT / 'raw/InfiAgent_DABench/da-dev-tables'
    df = pd.read_csv(data / 'baro_2015.csv')
    df.columns = df.columns.str.strip()
    print('LIVE LOCAL CHECK  /  baro_2015.csv')
    monthly = {}
    # Parse the dates twice: day-first and month-first. Count the dates that became empty.
    for flag in (True, False):
        dates = pd.to_datetime(df['DATE TIME'], dayfirst=flag, errors='coerce')
        lost = int((df['DATE TIME'].notna() & dates.isna()).sum())
        check = conversion_losses([dict(function='to_datetime', column='DATE TIME',
                                        lost=lost, values=len(df))])
        print(f'dayfirst={flag}: {lost:,} of {len(dates):,} became missing ({lost/len(df):.1%})')
        print('SilentGuard conversion check:', check.result, check.note)
        monthly[flag] = df.groupby(dates.dt.month)['WINDSPEED'].mean().round(2)
    print('Monthly average wind speed, computed now from the input CSV')
    print(pd.DataFrame({'Day first': monthly[True], 'Month first': monthly[False]}).to_string())
    print('\nLIVE LOCAL CHECK  /  Original DEVA preprocessing tool')
    # Run DEVA's real preprocessing on a COPY of the file, so the original is never touched.
    with tempfile.TemporaryDirectory() as folder:
        src = data / 'DES=+2006261.csv'
        path = shutil.copyfile(src, Path(folder) / src.name)
        result = json.loads(tools()[0]._run(str(path), path.name))
        if 'error' in result:
            raise RuntimeError(result['error'])
        for key in ('original_shape', 'final_shape', 'columns_dropped', 'message'):
            print(key, '=', result[key])
        try:
            print('Reloaded shape:', pd.read_csv(result['preprocessed_file_path']).shape)
        except pd.errors.EmptyDataError as exc:
            print('CSV reload failed:', exc)


# Menu option 2 (live): run both DEVA tools on every training table and print the warnings.
def all_tables():
    print('FRESH RUN / DEVA training tables. Loading the original tools...')
    import pandas as pd
    from silentguard.evaluation.datasets import dabench
    from silentguard.operators.deva import preprocess, engineer, through_csv
    from silentguard.checks.rules import check_step, warnings_of

    files = sorted({Path(task.files[0]) for task in dabench.load_tasks('train')})
    if not files:
        raise ValueError('No training tables found')
    warned = stopped = 0
    for i, path in enumerate(files, 1):
        print(f'[{i}/{len(files)}] {path.name}', flush=True)
        try:
            try:
                frame = pd.read_csv(path)
            except UnicodeDecodeError:
                frame = pd.read_csv(path, encoding='latin-1')
            clean, before = preprocess(frame)
            final, after = engineer(through_csv(clean))
            # Run our rules on both steps. WARN = a rule fired, CLEAR = none fired, STOP = an error.
            alerts = sorted({r.name for step in (before, after) for r in warnings_of(check_step(step))})
            warned += bool(alerts)
            print(' ', frame.shape, '->', clean.shape, '->', final.shape,
                  'WARN ' + ', '.join(alerts) if alerts else 'CLEAR')
        except Exception as exc:
            stopped += 1
            print('  STOP', type(exc).__name__, exc)
    print(f'Completed: {len(files)-stopped}/{len(files)}   Stopped: {stopped}   Warned: {warned}')
    print('Warnings describe changes. The effect on each answer needs independent review.')


# Menu option 3 (needs Groq): the A0 agent answers one question; we print each step and grade it.
def ask_agent(number):
    from silentguard.agent.llm import GroqClient, LLMError
    from silentguard.agent.analyst import solve
    from silentguard.evaluation.datasets import dabench
    from silentguard.evaluation.graders.code import grade_dabench

    tasks = {t.task_id: t for t in dabench.load_tasks('train')}
    task = tasks.get('dabench-' + number)
    if not task:
        print('Choose a training question. Examples:', ', '.join(sorted(tasks)[:6]))
        return
    print('LIVE GROQ / A0 analyst agent /', task.task_id, Path(task.files[0]).name)
    print(task.question, flush=True)
    model = 'openai/gpt-oss-120b'
    print('Requesting a new answer from', model, flush=True)
    try:
        trial, steps = solve(task, GroqClient(model, attempts=2, max_wait=10),
                             'demo-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    except LLMError as exc:
        raise SystemExit(f'Groq unavailable. Check the key, network and quota. {exc}')
    for step in steps:
        print('Step', step.step, 'OK' if step.ok else 'ERROR')
        print(step.arguments['code'])
        print(step.arguments['output'] if step.ok else step.error)
        for check in step.checks:
            print(check.name, check.result, check.note)
    print('Answer:', trial.answer if trial.delivered else trial.error)
    print('Tokens:', trial.tokens, 'Seconds:', trial.seconds)
    grade = grade_dabench(trial, dabench.load_gold()[task.task_id])
    print('Official grade:', grade.result, grade.detail)


# Run a command, show its output live, and also save it to a timestamped log file.
def run_logged(args):
    RUNS.mkdir(parents=True, exist_ok=True)
    path = RUNS / (datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '.txt')
    print('Saving output to', path)
    with path.open('x', encoding='utf8') as out:
        command = [sys.executable, '-u', *args]
        print('python', *args)
        print('python', *args, file=out)
        with subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              encoding='utf8', errors='replace', env=dict(os.environ, PYTHONUTF8='1')) as process:
            for line in process.stdout:
                print(line, end='')
                print(line, end='', file=out, flush=True)
        print('Exit code:', process.returncode, file=out)
        print('Exit code:', process.returncode)


# Entry point. Flags run one option directly; with no flag it shows the menu.
def main():
    if sys.argv[1:] == ['--tables']:
        all_tables()
        return
    if len(sys.argv) == 3 and sys.argv[1] == '--agent':
        ask_agent(sys.argv[2])
        return
    if sys.argv[1:] == ['--live']:
        live()
        return
    if sys.argv[1:] == ['--build']:
        build()
        return
    print('BEYOND TOKENS  /  LIVE DEMONSTRATION')
    print('Choose a run. Only option 3 contacts Groq and uses API quota.')
    # Menu loop: Enter runs option 1, 0 exits.
    while True:
        print('\n1  LIVE  Reproduce date loss and DEVA column removal (start here)\n'
              '2  LIVE  Run the original DEVA tools and checks on all training tables\n'
              '3  LIVE  Ask the Groq analyst a training question and grade its new answer\n'
              '4  LIVE  Test both benchmark scorers\n'
              '5  LIVE  Run the whole unit test suite\n'
              '6  Open saved evidence report     7  Print saved results\n'
              '8  Open demo log folder           0  Exit')
        choice = input('Press Enter for 1 or type a number: ').strip() or '1'
        try:
            if choice == '0':
                return
            if choice == '1':
                run_logged(['show_progress.py', '--live'])
            elif choice == '2':
                run_logged(['show_progress.py', '--tables'])
            elif choice == '3':
                print('Sends the question, table preview and tool outputs to Groq. A new answer may differ.')
                number = input('Training question ID [450], or 0 to go back: ').strip() or '450'
                if number.isdecimal() and number != '0':
                    run_logged(['show_progress.py', '--agent', number])
            elif choice == '4':
                run_logged(['-m', 'unittest', '-v', 'tests.test_dabench', 'tests.test_dabstep'])
            elif choice == '5':
                run_logged(['-m', 'unittest', 'discover', '-s', 'tests', '-t', '.', '-v'])
            elif choice == '6':
                if not REPORT.exists():
                    build()
                os.startfile(REPORT)
            elif choice == '7':
                print('\n'.join(snapshot()[2]))
            elif choice == '8':
                RUNS.mkdir(parents=True, exist_ok=True)
                os.startfile(RUNS)
        except (OSError, ValueError, KeyError, StopIteration) as exc:
            print(exc)


if __name__ == '__main__':
    main()
