"""Find suspicious cells in one table, with no labels, no model and no clean copy.

A table is a list of rows, each a list of text values. Each rule returns a set of (row, column).

  empty       the value is blank or a usual placeholder, in a column that is normally filled
  unit        numbers in one column are written with different units (12, 12.0 oz)
  number      a mostly numeric column holds something that is not a plain number
  shape       the value's character pattern is rare in its column
  typo        a rare value is one edit away from a common value in the same column
  dependency  rows agree on a key column but this value disagrees with most of them
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

PLACEHOLDERS = {"", "n/a", "na", "nan", "null", "none", "unknown", "?", "-"}
NUMBER = re.compile(r"[-+]?(\d+(\.\d*)?|\.\d+)")

UNUSED = 0.9          # a column this empty is unused, so its blanks are not errors
ONE_UNIT = 0.9        # a unit this common is the column's unit; the others are wrong
WITH_UNIT = re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)\s*([^\d]*)")
MOSTLY = 0.8          # share of numeric values that makes a column numeric
RARE_SHAPE = 0.01     # a shape seen in less than this share of a column is rare
MAIN_SHAPES = 2       # shapes are only judged in a column where this many shapes
STRUCTURED = 0.95     # cover this share; free text such as names has many more
COMMON = 5            # a value seen this often can be the correct form of a typo
MIN_GROUP = 3         # rows needed before a key group can outvote one of its members
AGREEMENT = 0.9       # share of rows that must follow their group's majority for a dependency
OUTVOTE = 0.66        # share of a group that must agree before it outvotes a member
KEY_REPEAT = 0.5      # share of rows that must share their key with enough others


def _missing(value: str) -> bool:
    return value.lower() in PLACEHOLDERS


def empty(columns: list) -> set:
    found = set()
    for c, col in enumerate(columns):
        blank = [r for r, v in enumerate(col) if _missing(v)]
        if len(blank) < UNUSED * len(col):
            found.update((r, c) for r in blank)
    return found


def unit(columns: list) -> set:
    found = set()
    for c, col in enumerate(columns):
        present = [(r, WITH_UNIT.fullmatch(v)) for r, v in enumerate(col) if not _missing(v)]
        units = {r: m.group(1).strip().lower() for r, m in present if m}
        if not present or len(units) / len(present) < MOSTLY:
            continue
        counts = Counter(units.values())
        if len(counts) < 2:
            continue
        common, n = counts.most_common(1)[0]
        # With no agreed unit, the plain number is the only safe form.
        wrong = (lambda u: u != common) if n / len(units) >= ONE_UNIT else bool
        found |= {(r, c) for r, u in units.items() if wrong(u)}
    return found


def number(columns: list) -> set:
    found = set()
    for c, col in enumerate(columns):
        present = [v for v in col if not _missing(v)]
        if present and sum(bool(NUMBER.fullmatch(v)) for v in present) / len(present) >= MOSTLY:
            found |= {(r, c) for r, v in enumerate(col) if not _missing(v) and not NUMBER.fullmatch(v)}
    return found


def _shape(value: str) -> str:
    """'Ab 12' -> 'a a 9': runs of letters, digits or spaces collapse to one mark."""
    marks = re.sub(r"[^\W\d_]+", "a", value)
    marks = re.sub(r"\d+", "9", marks)
    return re.sub(r"(a )+a", "a", marks)


def shape(columns: list) -> set:
    found = set()
    for c, col in enumerate(columns):
        shapes = [None if _missing(v) else _shape(v) for v in col]
        counts = Counter(s for s in shapes if s is not None)
        total = sum(counts.values())
        if total and sum(n for _, n in counts.most_common(MAIN_SHAPES)) / total >= STRUCTURED:
            found |= {(r, c) for r, s in enumerate(shapes)
                      if s is not None and counts[s] / total < RARE_SHAPE}
    return found


def _one_edit(a: str, b: str) -> bool:
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long = sorted((a, b), key=len)
    i = next((i for i, (x, y) in enumerate(zip(short, long)) if x != y), len(short))
    return short[i:] == long[i + 1:]


def _letters(value: str) -> str:
    return re.sub(r"\d+", "", value)


def typo(columns: list) -> set:
    found = set()
    for c, col in enumerate(columns):
        counts = Counter(v for v in col if not _missing(v))
        # Numbers one digit apart are usually both correct, also inside text ("514 patients").
        common = [v for v, n in counts.items() if n >= COMMON and len(v) >= 4 and not NUMBER.fullmatch(v)]
        if not common:
            continue
        wrong = {v for v, n in counts.items() if n == 1 and len(v) >= 4 and not NUMBER.fullmatch(v)
                 and any(_one_edit(v, good) and _letters(v) != _letters(good) for good in common)}
        found |= {(r, c) for r, v in enumerate(col) if v in wrong}
    return found


def dependency(columns: list) -> set:
    found = set()
    for k, key in enumerate(columns):
        groups = defaultdict(list)
        for r, v in enumerate(key):
            if not _missing(v):
                groups[v].append(r)
        groups = [rows for rows in groups.values() if len(rows) >= MIN_GROUP]
        covered = sum(map(len, groups))
        if not key or covered / len(key) < KEY_REPEAT:
            continue
        for c, col in enumerate(columns):
            # A column with one value everywhere "depends" on every key and says nothing.
            if c == k or len(set(col)) < 2:
                continue
            majority, odd = 0, []
            for rows in groups:
                value, count = Counter(col[r] for r in rows).most_common(1)[0]
                majority += count
                if count > len(rows) * OUTVOTE:
                    odd += [(r, c) for r in rows if col[r] != value]
            if majority / covered >= AGREEMENT:
                found.update(odd)
    return found


RULES = {"empty": empty, "unit": unit, "number": number, "shape": shape, "typo": typo, "dependency": dependency}


def detect_by_rule(rows: list) -> dict:
    columns = [list(col) for col in zip(*rows)]
    return {name: rule(columns) for name, rule in RULES.items()}


def detect(rows: list) -> set:
    return set().union(*detect_by_rule(rows).values())
