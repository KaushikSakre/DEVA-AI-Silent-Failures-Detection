"""Measures over trials and their grades. Definitions: docs/evaluation-architecture.md, section 6.

Standard library only. A rate with nothing to divide by is None, never 0.
"""
from __future__ import annotations

import random
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from math import comb

from silentguard.evaluation.records import Grade, TrialRecord

OUTCOMES = ("success", "false_alarm", "silent_error", "caught_error", "non_delivery")


def _key(record) -> tuple:
    return (record.run_id, record.task_id, record.trial)


def _correctness(trials: list, grades: list) -> list:
    """Pair each trial with whether it was correct. Every trial needs exactly one grade,
    so that nothing drops out of a rate unnoticed."""
    by_key = {}
    for grade in grades:
        if _key(grade) in by_key:
            raise ValueError(f"two grades for {_key(grade)}: pass one grader's grades only")
        by_key[_key(grade)] = grade
    keys = [_key(t) for t in trials]
    if len(set(keys)) != len(keys):
        raise ValueError("the same trial appears twice")
    if set(keys) != set(by_key):
        raise ValueError(f"trials and grades do not match: {len(set(keys) - set(by_key))} ungraded, "
                         f"{len(set(by_key) - set(keys))} grades without a trial")
    paired = []
    for trial in trials:
        grade = by_key[_key(trial)]
        if grade.result == "na":
            raise ValueError(f"{_key(trial)} could not be graded; settle it before computing rates")
        paired.append((trial, grade.result == "pass"))
    return paired


def outcome(trial: TrialRecord, correct: bool) -> str:
    if not trial.delivered:
        return "non_delivery"
    if correct:
        return "false_alarm" if trial.warned else "success"
    return "caught_error" if trial.warned else "silent_error"


def _ratio(top: int, bottom: int):
    return top / bottom if bottom else None


def summarize(trials: list, grades: list) -> dict:
    """Counts and rates. Detector precision, recall and true negative rate cover delivered
    trials only, because a stopped trial has no answer to grade."""
    counts = Counter(outcome(t, correct) for t, correct in _correctness(trials, grades))
    n = len(trials)
    success, false_alarm, silent, caught, stopped = (counts[name] for name in OUTCOMES)
    return {
        "trials": n,
        "counts": {name: counts[name] for name in OUTCOMES},
        "accuracy": _ratio(success + false_alarm, n),
        "silent_error_rate": _ratio(silent, n),
        "non_delivery_rate": _ratio(stopped, n),
        "detector_precision": _ratio(caught, caught + false_alarm),
        "detector_recall": _ratio(caught, caught + silent),
        "detector_true_negative_rate": _ratio(success, success + false_alarm),
    }


def _by_task(trials: list, grades: list) -> dict:
    tasks = defaultdict(list)
    for trial, correct in _correctness(trials, grades):
        tasks[trial.task_id].append(trial.delivered and correct)
    return tasks


def pass_all_k(trials: list, grades: list, k: int = 3):
    """pass^k: share of tasks correct in all k trials."""
    tasks = _by_task(trials, grades)
    wrong = sorted(task for task, results in tasks.items() if len(results) != k)
    if wrong:
        raise ValueError(f"pass^{k} needs exactly {k} trials per task; not true for {wrong[:3]}")
    return _ratio(sum(all(results) for results in tasks.values()), len(tasks))


def warn_only_accuracy_on_stopped(stopping_trials: list, warn_only_trials: list, warn_only_grades: list):
    """How often the warning-only configuration was right on the tasks the breaker stopped.
    A high value suggests unjustified stops. Compared by task, since the runs are separate."""
    stopped = [t.task_id for t in stopping_trials if not t.delivered and t.breaker_action in ("stop", "refuse")]
    if not stopped:
        return None
    reference = _by_task(warn_only_trials, warn_only_grades)
    missing = sorted(set(stopped) - set(reference))
    if missing:
        raise ValueError(f"no warning-only trials for {missing[:3]}")
    return sum(sum(reference[task]) / len(reference[task]) for task in stopped) / len(stopped)


def bootstrap_interval(trials: list, grades: list, measure: str, samples: int = 2000,
                       level: float = 0.95, seed: int = 42):
    """Percentile interval for a summarize() rate. Whole tasks are resampled, because repeated
    trials of one task are not independent. Returns (low, high) or None."""
    pairs = defaultdict(list)
    for trial, correct in _correctness(trials, grades):
        pairs[trial.task_id].append(outcome(trial, correct))
    groups = [pairs[task] for task in sorted(pairs)]
    if not groups:
        return None
    parts = {
        "accuracy": (("success", "false_alarm"), OUTCOMES),
        "silent_error_rate": (("silent_error",), OUTCOMES),
        "non_delivery_rate": (("non_delivery",), OUTCOMES),
        "detector_precision": (("caught_error",), ("caught_error", "false_alarm")),
        "detector_recall": (("caught_error",), ("caught_error", "silent_error")),
        "detector_true_negative_rate": (("success",), ("success", "false_alarm")),
    }
    top, bottom = parts[measure]
    rng = random.Random(seed)
    values = []
    for _ in range(samples):
        drawn = Counter()
        for group in rng.choices(groups, k=len(groups)):
            drawn.update(group)
        value = _ratio(sum(drawn[o] for o in top), sum(drawn[o] for o in bottom))
        if value is not None:
            values.append(value)
    if not values:
        return None
    values.sort()
    tail = (1 - level) / 2
    return (values[int(tail * (len(values) - 1))], values[int(round((1 - tail) * (len(values) - 1)))])


def mcnemar_exact(first: dict, second: dict) -> float:
    """Two-sided exact McNemar p-value for paired right/wrong results: {task_id: bool}."""
    if set(first) != set(second):
        raise ValueError("both results must cover the same tasks")
    only_first = sum(first[t] and not second[t] for t in first)
    only_second = sum(second[t] and not first[t] for t in first)
    n = only_first + only_second
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(only_first, only_second) + 1)) / 2 ** n)


def holm(p_values: dict) -> dict:
    """Holm-adjusted p-values for several comparisons."""
    ordered = sorted(p_values, key=p_values.get)
    adjusted, running = {}, 0.0
    for rank, name in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - rank) * p_values[name]))
        adjusted[name] = running
    return adjusted


def confusion_matrix(actual: list, flagged: list) -> dict:
    """For a detector with a yes/no answer. actual[i]: item i really is bad; flagged[i]: we said so."""
    if len(actual) != len(flagged):
        raise ValueError("actual and flagged must have the same length")
    pairs = Counter((bool(a), bool(f)) for a, f in zip(actual, flagged))
    tp, fn, fp, tn = pairs[True, True], pairs[True, False], pairs[False, True], pairs[False, False]
    return {"true_positive": tp, "false_negative": fn, "false_positive": fp, "true_negative": tn,
            "precision": _ratio(tp, tp + fp), "recall": _ratio(tp, tp + fn),
            "true_negative_rate": _ratio(tn, tn + fp)}


def roc_auc(actual: list, scores: list):
    """For a detector that gives a score: the chance that a bad item scores above a good one,
    ties counting half. 0.5 is guessing. None unless both bad and good items are present."""
    if len(actual) != len(scores):
        raise ValueError("actual and scores must have the same length")
    if any(s != s for s in scores):
        raise ValueError("a score is not a number")
    bad = [s for a, s in zip(actual, scores) if a]
    good = sorted(s for a, s in zip(actual, scores) if not a)
    if not bad or not good:
        return None
    wins = sum(bisect_left(good, s) + 0.5 * (bisect_right(good, s) - bisect_left(good, s)) for s in bad)
    return wins / (len(bad) * len(good))
