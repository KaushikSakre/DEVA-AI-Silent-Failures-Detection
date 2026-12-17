"""Code scorers. They call the benchmarks' own scoring code, unchanged."""
from __future__ import annotations

import dataclasses
import importlib.util
import sys
import types
from functools import lru_cache
from pathlib import Path

from silentguard.evaluation.records import Grade, TrialRecord

# Paths to the benchmarks' own scoring code, copied unchanged.
OFFICIAL_DABENCH = Path(__file__).resolve().parents[1] / "third_party" / "infiagent" / "eval_closed_form.py"
OFFICIAL_DABSTEP = Path(__file__).resolve().parents[1] / "third_party" / "dabstep" / "scorer.py"


# Load the official DABench scorer once.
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


# Main score for DABench: the official rules, but a missing answer counts as a fail.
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


# Helper for the numeric score: compare comma lists item by item.
def _same_list(response, label: str) -> bool:
    """Compare comma-separated lists item by item, so that 9.00 matches 9.0."""
    if response is None or "," not in label:
        return False
    given, wanted = response.split(","), label.split(",")
    is_equal = _official_dabench().is_equal
    return len(given) == len(wanted) and all(is_equal(g.strip(), w.strip()) for g, w in zip(given, wanted))


# Second score used beside the official one: same rules, but 9.00 equals 9.0 inside lists.
def grade_dabench_numeric(trial: TrialRecord, gold: list) -> Grade:
    """Our second score, reported beside the official one and never instead of it.

    Same rules, except that numbers inside lists are compared as numbers.
    """
    official = grade_dabench(trial, gold)
    if official.result == "pass" or not trial.delivered or not trial.answer:
        return dataclasses.replace(official, grader="dabench-numeric")
    script = _official_dabench()
    given = dict(zip(*script.extract_format(trial.answer)))
    wrong = [name for name, value in dict(gold).items()
             if not (script.is_equal(given.get(name), value) or _same_list(given.get(name), value))]
    return dataclasses.replace(official, grader="dabench-numeric", result="fail" if wrong else "pass",
                               score=1 - len(wrong) / len(dict(gold)),
                               detail="wrong: " + ", ".join(wrong) if wrong else "")


# Values the agent answered that the answer key has no entry for (so nobody checked them).
def unchecked_values(answer: str | None, gold: list) -> list:
    """Names the agent answered that the answer key does not contain, so no scorer checks them."""
    names, _ = _official_dabench().extract_format(answer or "")
    return [name for name in names if name not in dict(gold)]


# Load the official DABStep scorer once.
@lru_cache(maxsize=1)
def _official_dabstep():
    spec = importlib.util.spec_from_file_location("official_dabstep_scorer", OFFICIAL_DABSTEP)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Score for DABStep with its official rule. No answer counts as a fail.
def grade_dabstep(trial: TrialRecord, gold: str) -> Grade:
    """Grade one trial with DABstep's official rules. An undelivered answer is a fail."""
    correct = bool(trial.delivered and trial.answer is not None
                   and _official_dabstep().question_scorer(trial.answer, gold))
    return Grade(run_id=trial.run_id, task_id=trial.task_id, trial=trial.trial, grader="dabstep-official",
                 result="pass" if correct else "fail", score=float(correct),
                 detail="" if trial.delivered else "no answer delivered")
