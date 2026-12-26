"""Version 2 of the label-free cell error rules. Version 1 (cell_errors.py) stays frozen.

What changed, and why (version 1 failed on unseen tables):
  blank        a truly blank cell is an error only where blanks are rare in its column
  dependency   votes ignore missing values; when a key's rows disagree a lot (several sources),
               the plurality still counts if it is far above what chance would give
  typo         same rule, looked up through an index so that large tables finish
"""
from __future__ import annotations

from collections import Counter, defaultdict

from silentguard.checks.cell_errors import (COMMON, KEY_REPEAT, MIN_GROUP, NUMBER, UNUSED, _letters,
                                            _missing, _one_edit, number, shape, unit)

RARE_BLANK = 0.1      # blanks are errors only in a column blank in at most this share of rows
STRICT = 0.9          # agreement at which a column is taken to depend on a key
OUTVOTE = 0.66        # then: share of a group that must agree before it outvotes a member
CONFLICT = 0.5        # lower agreement accepted when values are specific to the key ...
CHANCE = 0.02         # ... meaning the column's most common value covers at most this share
PLURALITY = 0.3       # then: share of a group the leading value needs
FILL = "all"          # flag a missing value its group could fill: "none", "conflict" or "all"


def empty(columns: list) -> set:
    found = set()
    for c, col in enumerate(columns):
        blank = [r for r, v in enumerate(col) if _missing(v)]
        if not col or len(blank) >= UNUSED * len(col):
            continue
        rare = len(blank) <= RARE_BLANK * len(col)
        # A placeholder word such as N/A is text standing where a value or a blank belongs.
        found.update((r, c) for r in blank if col[r] or rare)
    return found


def _deletions(value: str) -> set:
    return {value} | {value[:i] + value[i + 1:] for i in range(len(value))}


def typo(columns: list) -> set:
    found = set()
    for c, col in enumerate(columns):
        counts = Counter(v for v in col if not _missing(v))
        words = [(v, n) for v, n in counts.items() if len(v) >= 4 and not NUMBER.fullmatch(v)]
        index = defaultdict(list)
        for v, n in words:
            if n >= COMMON:
                for key in _deletions(v):
                    index[key].append(v)
        if not index:
            continue
        wrong = {v for v, n in words if n == 1 and any(
            _one_edit(v, good) and _letters(v) != _letters(good)
            for key in _deletions(v) for good in index.get(key, ()))}
        found |= {(r, c) for r, v in enumerate(col) if v in wrong}
    return found


def dependency(columns: list) -> set:
    found = set()
    usable = [None] * len(columns)   # per column: (share of the most common value) or None
    for c, col in enumerate(columns):
        present = Counter(v for v in col if not _missing(v))
        if len(present) > 1:
            usable[c] = present.most_common(1)[0][1] / sum(present.values())
    for k, key in enumerate(columns):
        groups = defaultdict(list)
        for r, v in enumerate(key):
            if not _missing(v):
                groups[v].append(r)
        groups = [rows for rows in groups.values() if len(rows) >= MIN_GROUP]
        if not key or sum(map(len, groups)) / len(key) < KEY_REPEAT:
            continue
        for c, col in enumerate(columns):
            if c == k or usable[c] is None:
                continue
            agree, voters, votes = 0, 0, []
            for rows in groups:
                present = [col[r] for r in rows if not _missing(col[r])]
                if present:
                    value, count = Counter(present).most_common(1)[0]
                    agree += count
                    voters += len(present)
                    votes.append((rows, value, count, len(present)))
            if not voters:
                continue
            agreement = agree / voters
            conflict = agreement < STRICT
            if conflict and (agreement < CONFLICT or usable[c] > CHANCE):
                continue
            needed = PLURALITY if conflict else OUTVOTE
            fill = FILL == "all" or (FILL == "conflict" and conflict)
            for rows, value, count, size in votes:
                if count < 2 or count <= size * needed:
                    continue
                found.update((r, c) for r in rows if col[r] != value and (fill or not _missing(col[r])))
    return found


RULES = {"empty": empty, "unit": unit, "number": number, "shape": shape, "typo": typo,
         "dependency": dependency}


def detect_by_rule(rows: list) -> dict:
    columns = [list(col) for col in zip(*rows)]
    return {name: rule(columns) for name, rule in RULES.items()}


def detect(rows: list) -> set:
    return set().union(*detect_by_rule(rows).values())
