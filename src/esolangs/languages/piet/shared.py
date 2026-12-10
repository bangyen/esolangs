"""Piet shared route: the subtable index on the stack, ``roll`` picks the child.

A strip cannot jump, but it need not: a level pushes its children's
indices, two per distinct subtable, rolls the current index up, makes it
``2s + x`` with the read bit and rolls that entry to the top, exactly as
the lookup selects its chunk.  The other entries stay below, untouched.
The root needs no index (the read bit is the row), nor does a level whose
one subtable ignores its input: it reads and pops.  The last level's
entries are the answers, and ``out(number)`` prints the selected one.

Size:
    2m + 21 codels a level of m subtables at most, plus the pushed index
    values, in a three-row strip: poly n on narrow tables (mod3_narrow
    n=16: 2,070 codels of area against 393,615 for the lookup).
"""

from __future__ import annotations

from esolangs.generation.helpers import subtree_ids
from esolangs.languages.piet.generator.operations import (
    _ADD,
    _IN_NUMBER,
    _INITIAL,
    _MULTIPLY,
    _NOT,
    _OUT_NUMBER,
    _POP,
    _ROLL,
    _SUBTRACT,
    _next_colour,
    _Operation,
    _push,
    _select,
    strip,
)
from esolangs.raster import Raster

type _Level = dict[int, tuple[int, int]]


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


def _value(value: int) -> list[_Operation]:
    return [_push(value)] if value else [_push(1), _Operation(_NOT)]


def shared_operations(truth_table: str) -> list[_Operation] | None:
    """The shared route's commands, or None for a constant table."""
    root, levels = _levels(truth_table)
    if root < 2:
        return None
    index = [{root: 0}]
    for level in levels[:-1]:
        below: dict[int, int] = {}
        for node in sorted(level, key=index[-1].__getitem__):
            for child in level[node]:
                below.setdefault(child, len(below))
        index.append(below)
    operations: list[_Operation] = []
    indexed = False  # whether the current index is on the stack
    for depth, level in enumerate(levels):
        last = depth == len(levels) - 1
        nodes = sorted(level, key=index[depth].__getitem__)
        entries = [
            child if last else index[depth + 1][child]
            for node in nodes
            for child in level[node]
        ]
        if not last and len(nodes) == 1 and entries[0] == entries[1]:
            operations += [_Operation(_IN_NUMBER), _Operation(_POP)]
            continue
        for entry in entries:
            operations += _value(entry)
        if indexed:
            # roll(size + 1, -1) lifts the index above its entries.
            operations += [
                _push(len(entries) + 1),
                _push(1),
                _push(2),
                _Operation(_SUBTRACT),
                _Operation(_ROLL),
                _push(2),
                _Operation(_MULTIPLY),
                _Operation(_IN_NUMBER),
                _Operation(_ADD),
            ]
        else:
            operations.append(_Operation(_IN_NUMBER))
            indexed = True
        operations += _select(len(entries))
    operations.append(_Operation(_OUT_NUMBER))
    return operations


def shared_piet(truth_table: str, beat: int | None = None) -> Raster | None:
    """The shared-route strip; None for a constant or from ``beat`` codels.

    Pushed indices are unary blocks, quadratic in a level's width, so a
    strip that has already lost must not be drawn.
    """
    operations = shared_operations(truth_table)
    if operations is None:
        return None
    # Three rows; the strip may absorb the first operation.
    if beat is not None and 3 * sum(op.size for op in operations[1:]) >= beat:
        return None
    return strip(operations, _INITIAL, _next_colour)


def _bits(value: object) -> int:
    """Written bits of a snapshot value: integer widths, 8 a character."""
    from esolangs.runtime._state import WorkspaceVariant

    if value is None:
        return 0
    if isinstance(value, bool):
        return 1
    if isinstance(value, int):
        return (value.bit_length() or 1) + (value < 0)
    if isinstance(value, str):
        return 8 * len(value)
    if isinstance(value, WorkspaceVariant):
        return sum(map(_bits, value.values))
    assert isinstance(value, (tuple, frozenset))
    return sum(map(_bits, value))


def shared_bounds(program: object, n: int) -> tuple[int, int] | None:
    """Exact worst steps and written bits over all rows, or None.

    None unless ``program`` is the shared route of the table its rows
    print.  Runs every row on the registered machine, as the proofs
    measure it, and sums each changed component's peak bits.
    """
    import esolangs
    from esolangs.runtime._vm_adapter import _capture_workspace
    from esolangs.vm import complete_vm, make_vm

    if not isinstance(program, Raster):
        return None
    rows = [[row >> (n - 1 - k) & 1 for k in range(n)] for row in range(1 << n)]
    answers = [
        esolangs.run("Piet", program, stdin=esolangs.encode_inputs("Piet", bits))
        .unwrap()
        .output[-1:]
        for bits in rows
    ]
    table = "".join(answers)
    if len(table) != 1 << n or set(table) - {"0", "1"}:
        return None
    if shared_piet(table) != program:
        return None
    worst = widest = 0
    for bits in rows:
        stdin = esolangs.encode_inputs("Piet", bits)
        machine = make_vm("Piet", program, stdin=stdin)
        start = _capture_workspace(machine).parts
        peaks: list[int | None] = [None] * len(start)
        steps = 0
        while True:
            done = machine.halted
            if done:
                complete_vm(machine, max_steps=0)
            else:
                machine.step()
                steps += 1
            for at, part in enumerate(_capture_workspace(machine).parts):
                peak = peaks[at]
                if peak is None and part == start[at]:
                    continue
                if peak is None:
                    peak = _bits(start[at])
                peaks[at] = max(peak, _bits(part))
            if done:
                break
        worst = max(worst, steps)
        widest = max(widest, sum(p for p in peaks if p is not None))
    return worst, widest
