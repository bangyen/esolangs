"""Trml shared route: one root symbol per distinct subtable.

Every subtable a level reaches is a state name of fixed length; two
rules consume its input and rewrite to the child's name, or to the
answer digit after the last input. Constant subtables share two
states that consume the rest and print their bit, and a subtable whose
children agree consumes its input with one metavariable rule.

Size:
    two rules of about 2k + 14 characters a subtable, k the name length:
    poly n on narrow tables (mod3_narrow n=16: 1,274 chars against
    109,404 for the tree).
"""

from __future__ import annotations

import string

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.trml.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)

type _Level = dict[int, tuple[int, int]]


def _levels(truth_table: str) -> tuple[int, list[_Level]]:
    """The root id and, per level, each distinct subtable's two children."""
    ids = subtree_ids(truth_table)
    levels: list[_Level] = []
    for depth in range(len(ids) - 1):
        level: _Level = {}
        below = ids[depth + 1]
        for k, node in enumerate(ids[depth]):
            if node >= 2:
                level.setdefault(node, (below[2 * k], below[2 * k + 1]))
        levels.append(level)
    return ids[0][0], levels


def _names(count: int) -> list[str]:
    """``count`` distinct lowercase names of one length, so none prefixes another."""
    width = 1
    while 26**width < count:
        width += 1
    letters = string.ascii_lowercase
    out = []
    for i in range(count):
        name, rest = "", i
        for _ in range(width):
            rest, digit = divmod(rest, 26)
            name = letters[digit] + name
        out.append(name)
    return out


def shared_trml(truth_table: str) -> TemplateLayout | None:
    """The shared-route layout, or None for a constant table."""
    root, levels = _levels(truth_table)
    if root < 2:
        return None
    n = len(levels)
    keys = [(d, node) for d, level in enumerate(levels) for node in level]
    constants = sorted(
        {c for level in levels[:-1] for pair in level.values() for c in pair if c < 2}
    )
    names = _names(len(keys) + len(constants))
    state = dict(zip(keys + [(-1, c) for c in constants], names, strict=True))
    rules = [
        f"{state[-1, c]}C(b)(r):{state[-1, c]}(r);{state[-1, c]}N:{c};"
        for c in constants
    ]
    for d, level in enumerate(levels):
        last = d == n - 1
        for node, pair in level.items():
            here = state[d, node]
            if last:
                rules.extend(f"{here}C{b}N:{c};" for b, c in enumerate(pair))
                continue
            to = [state[-1, c] if c < 2 else state[d + 1, c] for c in pair]
            if to[0] == to[1]:
                rules.append(f"{here}C(b)(r):{to[0]}(r);")
            else:
                rules.extend(f"{here}C{b}(r):{t}(r);" for b, t in enumerate(to))
    tokens: list[TemplateToken] = [
        "0;1;N;C(b)(r);" + "".join(rules) + "$" + state[0, root]
    ]
    for _ in range(n):
        tokens += ["C", _INPUT]
    tokens.append("N")
    return layout_fragments(tuple(tokens), char="@")
