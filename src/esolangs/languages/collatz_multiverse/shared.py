"""Collatz Multiverse shared route: a jump table per level on the node index.

A level's subtables get indices ``i`` and the register ``s`` holds the
current one's target ``6i + 1``.  The level's dispatch line, on an odd
line ``D``, is ``lineNumber=k1 x+s``: an odd line number ``D`` becomes
``D + s`` and the pointer then advances, so it runs line ``D + 6i + 2``,
the first of that subtable's five lines:

    lineNumber=k1 x+input     (odd line S: run S+1 on 0, S+2 on 1)
    s=z x+k{2t0}              (s odd: s = 2 t0)
    s=z x+k{t1}               (s even halves to t0; s odd becomes t1)
    z=z x+z                   (a pad, so the jump below sits on an odd line)
    lineNumber=z x+k{D'-1}    (to the next level's dispatch D')

where ``t0`` and ``t1`` are the children's targets.  Targets are odd, so
``s`` is odd at every dispatch and one register serves every level.  The
root's block follows the constants; the last dispatch selects a print of
48 or 49, and the 0 branch then leaves by ``lineNumber=negativeOne x+z``.
Constants come from the packed route's halving chains (``_cm_constants``).

Size:
    about six lines a subtable plus a halving chain per level's dispatch
    line, so poly n on narrow tables (narrow_automaton(16, 4, 1): 11,507 chars)
    and above the packed lookup on random tables.
"""

from __future__ import annotations

from esolangs.generation.helpers import subtree_ids
from esolangs.languages.collatz_multiverse._constants import _cm_constants

_PAD = "z=z x+z,NOT PRINT."
#: Lines a subtable's slot spans in its level's table.
_STRIDE = 6

type _Level = dict[int, tuple[int, int]]


def _target(index: int) -> int:
    return _STRIDE * index + 1


def _levels(truth_table: str) -> tuple[int, list[_Level]]:
    """The root id and, per level, each distinct subtable's two children."""
    ids = subtree_ids(truth_table)
    levels: list[_Level] = []
    for depth in range(len(ids) - 1):
        level: _Level = {}
        below = ids[depth + 1]
        for k, node in enumerate(ids[depth]):
            level.setdefault(node, (below[2 * k], below[2 * k + 1]))
        levels.append(level)
    return ids[0][0], levels


def _indices(root: int, levels: list[_Level]) -> list[dict[int, int]]:
    """Each level's subtables in first-reached order; the answers last."""
    index = [{root: 0}]
    for level in levels[:-1]:
        below: dict[int, int] = {}
        for node in sorted(level, key=index[-1].__getitem__):
            for child in level[node]:
                below.setdefault(child, len(below))
        index.append(below)
    index.append({0: 0, 1: 1})
    return index


def _body(
    levels: list[_Level], index: list[dict[int, int]], start: int
) -> tuple[list[str | int], dict[int, int]]:
    """Lines after ``start`` constant lines; an int marks a jump to that level."""
    body: list[str | int] = []
    dispatch: dict[int, int] = {}

    def odd() -> None:
        if (start + len(body) + 1) % 2 == 0:
            body.append(_PAD)

    for depth, level in enumerate(levels):
        odd()
        if depth:
            dispatch[depth] = start + len(body) + 1
            body.append("lineNumber=k1 x+s,NOT PRINT.")
            base = dispatch[depth]
        else:
            base = start + len(body) - _target(0)
        for node in sorted(level, key=index[depth].__getitem__):
            first = base + _target(index[depth][node]) + 1
            body += [_PAD] * (first - start - len(body) - 1)
            zero, one = (_target(index[depth + 1][c]) for c in level[node])
            body += [
                "lineNumber=k1 x+input,NOT PRINT.",
                f"s=z x+k{2 * zero},NOT PRINT.",
                f"s=z x+k{one},NOT PRINT.",
                _PAD,
                depth + 1,
            ]
    odd()
    dispatch[len(levels)] = start + len(body) + 1
    body.append("lineNumber=k1 x+s,NOT PRINT.")
    for bit in (0, 1):
        first = dispatch[len(levels)] + _target(bit) + 1
        body += [_PAD] * (first - start - len(body) - 1)
        body.append(f"o=z x+k{48 + bit},DO PRINT.")
        if not bit:
            odd()
            body.append("lineNumber=negativeOne x+z,NOT PRINT.")
    return body, dispatch


def shared_collatz_multiverse(truth_table: str) -> str | None:
    """The shared-route program, or None for a constant table."""
    root, levels = _levels(truth_table)
    if root < 2:
        return None
    index = _indices(root, levels)
    values = {1, 48, 49}
    for depth, level in enumerate(levels):
        for zero, one in level.values():
            values |= {2 * _target(index[depth + 1][zero])}
            values |= {_target(index[depth + 1][one])}
    # The constants' length moves the dispatch lines, whose numbers are
    # constants too: grow the prologue until it fits, padding a shorter one.
    start = 0
    while True:
        body, dispatch = _body(levels, index, start)
        prologue = _cm_constants(values | {line - 1 for line in dispatch.values()})
        if len(prologue) <= start:
            prologue += [_PAD] * (start - len(prologue))
            break
        start = len(prologue)
    lines = prologue + [
        f"lineNumber=z x+k{dispatch[line] - 1},NOT PRINT."
        if isinstance(line, int)
        else line
        for line in body
    ]
    return "\n".join(lines)


def _bits(value: int) -> int:
    return (abs(value).bit_length() or 1) + (value < 0)


def shared_bounds(program: str) -> tuple[int, int]:
    """Exact worst lines run and written bits of ``program`` over all rows.

    Runs every row in lockstep with the interpreter's own transition,
    merging rows whose state agrees: rows meet at each dispatch, where
    ``s`` names the subtable.  Written bits sum per-component peaks
    (registers, instruction, input cursor; the arrays are never written),
    so a merged state keeps every undominated peak vector.
    """
    from esolangs.languages.collatz_multiverse.interpreter import (
        _advance,
        _prepare_source,
    )

    lines = _prepare_source(program)

    def parts(
        regs: frozenset[tuple[str, int]], ip: int, reads: int
    ) -> tuple[int, int, int]:
        registers = sum(8 * len(name) + _bits(value) for name, value in regs)
        # The cursor stops just past the k-th digit, 2k-1 characters in.
        return registers, _bits(ip), _bits(max(0, 2 * reads - 1))

    start = frozenset({("negativeOne", -1)})
    front = {(1, start, 0): {parts(start, 1, 0)}}
    steps = worst = widest = 0
    while front:
        later: dict[
            tuple[int, frozenset[tuple[str, int]], int],
            set[tuple[int, int, int]],
        ] = {}
        for (ip, regs, reads), peaks in front.items():
            if not 1 <= ip <= len(lines):
                worst = steps
                widest = max(widest, *map(sum, peaks))
                continue
            line = lines[ip - 1]
            for read in ((0,), (1,)) if "input" in line else ((),):
                registers = dict(regs)
                value, _, after = _advance(ip, registers, {}, line, read)
                if line[0] != "lineNumber":
                    registers[line[0]] = value
                state = (after, frozenset(registers.items()), reads + len(read))
                now = parts(state[1], after, state[2])
                merged = later.setdefault(state, set())
                merged.update(
                    (max(p[0], now[0]), max(p[1], now[1]), max(p[2], now[2]))
                    for p in peaks
                )
        front = {
            key: {
                p
                for p in peaks
                if not any(q != p and all(map(int.__ge__, q, p)) for q in peaks)
            }
            for key, peaks in later.items()
        }
        steps += 1
    return worst, widest
