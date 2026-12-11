"""Agent and runner tests. A scripted stand-in replaces the model, so no key is needed."""
import json
import tempfile
import unittest
from pathlib import Path

from silentguard.agent.analyst import solve
from silentguard.agent.llm import LLMError
from silentguard.agent.sandbox import Blocked, check_code, run_code
from silentguard.evaluation.records import RunConfig, StepRecord, Task, read_jsonl
from silentguard.evaluation.runner import grade, run


def call(code):
    return {"content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {
        "name": "run_python", "arguments": json.dumps({"code": code})}}]}


class Scripted:
    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []

    def chat(self, messages, tools):
        self.seen.append([dict(m) for m in messages])
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply, 10


class AgentTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.table = self.folder / "table.csv"
        self.table.write_text("name,fare\na,10\nb,20\nc,\n", encoding="utf-8")
        self.task = Task("t1", "test", "Mean fare?", [str(self.table)], "@mean[number]")

    def config(self, model="scripted"):
        return RunConfig("r1", "A0", model, "p", "2026-12-11", "abc")

    def test_guard_blocks_file_network_and_system_access(self):
        for code in ("import os", "from pathlib import Path", "open('x')", "pd.read_csv('x')",
                     "df.to_csv('x')", "pd.io.common.os", "from pandas.io import common",
                     "import numpy as np\nnp.load('x')", "__import__('os')", "().__class__",
                     "df.eval('1')", "getattr(df, 'to_csv')"):
            with self.subTest(code=code), self.assertRaises(Blocked):
                check_code(code)

    def test_guard_allows_ordinary_analysis(self):
        check_code("import numpy as np\nfrom scipy import stats\n"
                   "x = df.dropna().groupby('name')['fare'].mean().to_dict()\nprint(np.round(1.2345, 2), x)")

    def test_code_runs_on_the_table_and_reports_row_changes(self):
        done = run_code("df = df.dropna()\ndf['fare'].mean()", str(self.table))
        self.assertTrue(done["ok"], done["error"])
        self.assertEqual(done["output"].strip(), "15.0")
        self.assertEqual((done["rows_before"], done["rows_after"]), (3, 2))

    def test_failing_code_is_reported_not_raised(self):
        done = run_code("df['nope']", str(self.table))
        self.assertFalse(done["ok"])
        self.assertIn("KeyError", done["error"])

    def test_agent_runs_code_then_answers(self):
        model = Scripted(call("print(df['fare'].mean())"), {"content": "@mean[15.0]"})
        trial, steps = solve(self.task, model, "r1")
        self.assertTrue(trial.delivered)
        self.assertEqual(trial.answer, "@mean[15.0]")
        self.assertEqual(trial.tokens, 20)
        self.assertEqual(len(steps), 1)
        self.assertEqual(model.seen[1][-1]["content"], "15.0")

    def test_step_limit_gives_no_answer(self):
        trial, _ = solve(self.task, Scripted(call("1"), call("1")), "r1", max_steps=2)
        self.assertFalse(trial.delivered)
        self.assertIn("step limit", trial.error)

    def test_runner_resumes_after_a_provider_failure_and_grades(self):
        second = Task("t2", "test", "Mean fare?", [str(self.table)], "@mean[number]")
        out = self.folder / "run"
        quiet = lambda line: None
        with self.assertRaises(LLMError):
            run(out, self.config(), [self.task, second],
                Scripted(call("1"), {"content": "@mean[15]"}, LLMError("limit")), 1, 4, quiet)
        records = run(out, self.config(), [self.task, second], Scripted({"content": "@mean[9]"}), 1, 4, quiet)
        self.assertEqual([r.task_id for r in records], ["t1", "t2"])
        self.assertEqual(len(read_jsonl(out / "steps.jsonl", StepRecord)), 1)
        grades = grade(out, records, {"t1": [["mean", "15"]], "t2": [["mean", "15"]]})
        self.assertEqual([g.result for g in grades], ["pass", "fail"])
        with self.assertRaises(ValueError):
            run(out, self.config("another-model"), [self.task], Scripted(), 1, 4, quiet)


if __name__ == "__main__":
    unittest.main()
