"""Code scorers. They call the benchmarks' own scoring code, unchanged."""
from __future__ import annotations

import importlib.util
import sys
import types
from functools import lru_cache
from pathlib import Path

from silentguard.evaluation.records import Grade, TrialRecord

OFFICIAL_DABENCH = Path(__file__).resolve().parents[1] / "third_party" / "infiagent" / "eval_closed_form.py"


@lru_cache(maxsize=1)
def _official_dabench():
    """Import the vendored script. It imports a helper from its own repository that we do not
    need, so that import is satisfied with a stand-in while loading."""
    saved = {name: sys.modules.get(name) for name in ("utils", "utils.utils")}
    helper = types.ModuleType("utils.utils")
    helper.read_jsonl = None  # only used by the script's command line
    sys.modules["utils"] = types.ModuleType("utils")
    sys.modules["utils.utils"] = helper
    try:
        spec = importlib.util.spec_from_file_location("official_dabench_eval", OFFICIAL_DABENCH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        for name, previous in saved.items():
            if previous is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous
    return module


def grade_dabench(trial: TrialRecord, gold: list) -> Grade:
    """Grade one trial with the official closed-form rules.

    The official script leaves unanswered questions out of its accuracy. Here an undelivered or
    empty answer is a fail with score 0, so skipping a question never improves a result.
    """
    def grade(result: str, score: float, detail: str) -> Grade:
        return Grade(run_id=trial.run_id, task_id=trial.task_id, trial=trial.trial,
                     grader="dabench-official", result=result, score=score, detail=detail)

    if not trial.delivered or not trial.answer:
        return grade("fail", 0.0, "no answer delivered")
    results = _official_dabench().evaluate_responses(
        [{"id": 0, "common_answers": gold}], [{"id": 0, "response": trial.answer}])
    correct = results[0]["correctness"]
    wrong = [name for name, ok in correct.items() if not ok]
    return grade("fail" if wrong else "pass", sum(correct.values()) / len(correct),
                 "wrong: " + ", ".join(wrong) if wrong else "")
