"""LaserFuck shared route: one row of tests, the pointer shifted by each bit.

The program is the start funnel and one straight row; each test is the
two-row gadget the weighted lookup uses, ``#v)`` over `` }body^``, which
runs ``body`` once when the cell is nonzero.  The tape holds the bit
cell 1 (cell 0 stays zero) and two regions of hot cells, every other
cell, one per subtable index; the current region has one cell at 1.
A level reads its input into the bit cell, subtracts 48, and moves the
pointer one right when the bit is one.  Each subtable index then gets
two tests at its hot cell's offset from the shifted pointer, less 0 or 1:
a zero row reads the hot cell at the first and an empty odd cell at the
second, a one row the reverse.  A test that fires clears the hot cell
and sets the child's cell in the other region (at the last level, an
answer cell for a one).  The pointer then steps left of the bit cell,
which is nonzero only after a shift: clearing it and stepping left again
puts both rows on cell 0.  At the end every cell a row may have written
is made negative, which the dump skips, except the answer cell.

Size:
    two tests a subtable a level, each spanning its offset and moves to
    the child: about 2m(2L + 12) + 70 columns a level of m subtables, L
    the widest level; quadratic in a level's width, poly n on narrow tables
    (mod3_narrow n=16: 6,360 chars against 941,025 for the lookup).
"""

from __future__ import annotations

from esolangs.generation.helpers import _ASCII_ZERO, subtree_ids

type _Level = dict[int, tuple[int, int]]

#: Every heading of the laser at ``o`` reaches the top row moving right.
_FUNNEL = (" }}}", "|o^ ", " _  ")
#: The bit cell; cell 0 left of it stays zero.
_BIT = 1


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


def _move(start: int, end: int) -> str:
    return ">" * (end - start) if end >= start else "<" * (start - end)


class _Row:
    """The top row and the gadget row under it, after the funnel."""

    def __init__(self) -> None:
        self.rows = [list(text) for text in _FUNNEL]

    def straight(self, text: str) -> None:
        self.rows[0] += text
        self.rows[1] += " " * len(text)

    def test(self, body: str) -> None:
        """Run ``body`` once when the current cell is nonzero."""
        self.rows[0] += "#v)" + " " * (len(body) - 1) + "}"
        self.rows[1] += " }" + body + "^"

    def render(self) -> str:
        return "\n".join("".join(row).rstrip() for row in self.rows)


def shared_laserfuck(truth_table: str, beat: int | None = None) -> str | None:
    """The shared-route program; None for a constant or past ``beat`` columns.

    A level's tests are quadratic in its width, so a row that has already
    lost must stop growing.
    """
    root, levels = _levels(truth_table)
    if root < 2:
        return None
    n = len(levels)
    index = [{root: 0}]
    for level in levels[:-1]:
        below: dict[int, int] = {}
        for node in sorted(level, key=index[-1].__getitem__):
            for child in level[node]:
                below.setdefault(child, len(below))
        index.append(below)
    width = max(map(len, index))
    bases = (3, 2 * width + 5)

    def hot(region: int, i: int) -> int:
        return bases[region] + 2 * i

    answer = hot(n % 2, 1)
    row = _Row()
    row.straight(_move(0, hot(0, 0)) + "+" + _move(hot(0, 0), _BIT))
    for depth, level in enumerate(levels):
        last = depth == n - 1
        here, there = depth % 2, 1 - depth % 2
        row.straight("," + "-" * _ASCII_ZERO)
        row.test(">")
        offset = 0  # from the shifted pointer, bit cell plus the bit
        for node in sorted(level, key=index[depth].__getitem__):
            cell = hot(here, index[depth][node])
            for bit, child in enumerate(level[node]):
                row.straight(_move(offset, cell - _BIT - bit))
                offset = cell - _BIT - bit
                if last:
                    target = answer if child == 1 else None
                else:
                    target = hot(there, index[depth + 1][child])
                body = "-"
                if target is not None:
                    body += _move(cell, target) + "+" + _move(target, cell)
                row.test(body)
                if beat is not None and len(row.rows[0]) > beat:
                    return None
        row.straight(_move(offset, -1))
        row.test("-<")
        row.straight(_move(_BIT - 1, _BIT))
    cells = [_BIT, *(hot(r, i) for r in (0, 1) for i in range(width))]
    at = _BIT
    for cell in sorted(cells):
        if cell != answer:
            row.straight(_move(at, cell) + "-")
            at = cell
    row.straight(_move(at, answer) + "+-x")
    return row.render()


def _bits(value: object) -> int:
    """Written bits of a snapshot value: integer widths, 8 a character."""
    from esolangs.runtime._state import WorkspaceVariant

    if value is None:
        return 0
    if isinstance(value, int):
        return (value.bit_length() or 1) + (value < 0)
    if isinstance(value, str):
        return 8 * len(value)
    if isinstance(value, WorkspaceVariant):
        return sum(map(_bits, value.values))
    assert isinstance(value, (tuple, frozenset))
    return sum(map(_bits, value))


def shared_bounds(program: str, n: int) -> tuple[int, int]:
    """Exact worst steps and written bits of ``program`` over all rows.

    Runs every row on the registered machine at its default seed, as the
    proofs measure it, and sums each changed component's peak bits,
    including the post-halt dump.
    """
    import esolangs
    from esolangs.runtime._vm_adapter import _capture_workspace
    from esolangs.vm import complete_vm, make_vm

    worst = widest = 0
    for row in range(1 << n):
        bits = [row >> (n - 1 - k) & 1 for k in range(n)]
        stdin = esolangs.encode_inputs("LaserFuck", bits)
        machine = make_vm("LaserFuck", program, stdin=stdin)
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
