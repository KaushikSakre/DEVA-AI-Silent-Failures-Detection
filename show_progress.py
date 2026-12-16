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

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "coursework"
PILOT = ROOT / "experiments/runs/pilot-a0"
EVIDENCE = WORK / "terminal_evidence"
REPORT = WORK / "Open DEVA Results.html"
RUNS = WORK / "demo_logs"


def read(path):
    return path.read_text(encoding="utf-8-sig")


def load(path):
    return json.loads(read(path))


def records(name):
    return [json.loads(line) for line in read(PILOT / name).splitlines() if line.strip()]


def section(number, title, note, rows, headings):
    parts = [f'<section id="s{number}"><small>0{number}</small><h2>{escape(title)}</h2>',
             f'<p>{escape(note)}</p><div class="scroll"><table><thead><tr>']
    parts.extend(f'<th>{escape(key)}</th>' for key in headings)
    parts.append('</tr></thead><tbody>')
    for row in rows:
        parts.append('<tr>' + ''.join(f'<td>{escape(str(cell))}</td>' for cell in row) + '</tr>')
    return ''.join(parts) + '</tbody></table></div></section>'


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


def live():
    import pandas as pd
    from silentguard.operators.deva import tools
    data = ROOT / 'raw/InfiAgent_DABench/da-dev-tables'
    df = pd.read_csv(data / 'baro_2015.csv')
    df.columns = df.columns.str.strip()
    print('LIVE LOCAL CHECK  /  baro_2015.csv')
    for flag in (True, False):
        dates = pd.to_datetime(df['DATE TIME'], dayfirst=flag, errors='coerce')
        print(f'dayfirst={flag}: {dates.isna().sum():,} of {len(dates):,} missing')
    print('\nLIVE LOCAL CHECK  /  Original DEVA preprocessing tool')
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


def main():
    if sys.argv[1:] == ['--live']:
        live()
        return
    if sys.argv[1:] == ['--build']:
        build()
        return
    try:
        detailed = build()
    except (OSError, ValueError, KeyError, StopIteration) as exc:
        print('Saved evidence unavailable or incomplete:', exc)
        print('Local pilot records and coursework are excluded from Git.')
        detailed = []
    while True:
        print('\n1  Open offline report      2  Show detailed saved logs\n'
              '3  Run both examples live   4  Run all unit tests\n'
              '5  Open project folder      0  Exit')
        choice = input('Choose a number: ').strip()
        try:
            if choice == '0':
                return
            if choice == '1' and detailed:
                os.startfile(REPORT)
            elif choice == '2' and detailed:
                print('\n'.join(detailed))
            elif choice in ('1', '2'):
                print('Saved results unavailable. Try the local checks or tests.')
            elif choice == '3':
                run_logged(['show_progress.py', '--live'])
            elif choice == '4':
                run_logged(['-m', 'unittest', 'discover', '-s', 'tests', '-t', '.', '-v'])
            elif choice == '5':
                os.startfile(ROOT)
        except OSError as exc:
            print(exc)


if __name__ == '__main__':
    main()
