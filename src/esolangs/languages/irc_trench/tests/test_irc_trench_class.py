"""Two-counter machines in IRC trench: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from functools import cache
from itertools import product

import pytest

from esolangs.languages.irc_trench.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_endless,
    check_short,
    simulate,
)

#: Operations in a round, each two stretches of the ramp.
_SLOTS = 3
#: A ring's length, and the corner, column and row it is drawn from.
_RING, _CORNER, _WIDE, _HIGH = 30, 2 * _SLOTS + 5, 10, 5
_PRIMES = (2, 3, 5)


def _track() -> dict[tuple[int, int], str]:
    """Return the ramp and the ring, which every upper layer walks."""
    left, right, middle = _CORNER, _CORNER + _WIDE, _CORNER + 5
    cells = {(0, col): "1" for col in range(1, 2 * _SLOTS + 2)}
    cells |= {(row, col): "`" for row in (0, _HIGH) for col in (left, right)}
    cells |= {(0, left - 1): "@", (0, right - 1): "@"}
    cells |= {(0, left + 1): "0", (0, left + 2): ",", (0, middle): "^"}
    # Down the ring's left side, and from the 1 in a jump onto a ring of its own.
    cells |= {(_HIGH, left - 2): "1", (_HIGH, 4): "0"}
    cells |= {(row, col): "`" for row in (2, _HIGH) for col in (1, 6)}
    cells |= {(2, col): "1" for col in (3, 4, 5)}
    return cells | {(_HIGH, middle): "!", (_HIGH, middle - 1): "."}


#: The bits 1, 0 mark the stack, then layer 1 moves a cell and is executed.
_TICK = "10^!"
#: Pop the mark, and the 0 that a layer on the landing cell pushed on it.
_CLEAN = "#@# "


class _Writer:
    """Layer 0's code: rows of text, each a loop or run once.

    Every ````` in a row is an exit to the next of its targets.
    """

    def __init__(self) -> None:
        self.rows: list[tuple[str, bool, list[int]]] = []

    def row(self, text: str, *to: int, loop: bool = False) -> int:
        self.rows.append((text, loop, list(to)))
        return len(self.rows) - 1

    def until_ramp(self, then: int, mark: str = "") -> int:
        """Tick to the next ramp cell, pushing ``mark`` for each tick before it."""
        then = self.row("# # `", then)
        return self.row(f"{_TICK}#`{_CLEAN}{mark}", then, loop=True)

    def join(self, then: int) -> int:
        """Throw the layer on the ramp onto the ring, then find the next one."""
        then = self.row("# " * 5 + "`", self.until_ramp(then))
        return self.row("10" + "^" * 5 + "!" * 5 + "# #@`", then, loop=True)

    def pour(self, ticks: list[int], to: list[int]) -> int:
        """Empty the stack, ticking ``ticks[i]`` times for the ``i``-th 1 popped.

        Leave for ``to[r]`` with ``r`` ones popped since the last full turn.
        """
        text = "".join("#@`" + f"{_TICK}# {_CLEAN}" * count for count in ticks)
        return self.row(text, *to, loop=True)

    def operate(self, ticks: list[int], to: list[int]) -> int:
        """Replace the stack's count by the number of ticks it pours."""
        twice = {
            then: self.until_ramp(self.pour([1], [self.until_ramp(then, "1")]), "1")
            for then in dict.fromkeys(to)
        }
        return self.pour(ticks, [twice[then] for then in to])

    def draw(self, entry: int) -> str:
        """Lay the rows out under the track, with private lanes for every exit."""
        cells = _track()
        lanes = _CORNER + _WIDE + 2
        code = lanes + 4 * sum(len(to) for *_, to in self.rows) + 4
        right = code + max(len(text) for text, *_ in self.rows) + 3
        first = len(self.rows) + _HIGH + 2
        tops, row = [], first
        for _, _, to in self.rows:
            tops.append(row)
            row += 2 + len(to)
        bottom = row

        def rise(low: int, high: int) -> None:
            """Take a leftward walk on row ``low`` up, then right along ``high``.

            The ``@`` lets a walk already on that row cross the turn.
            """
            nonlocal lanes
            cells.update({(low, lanes + 1): "`"})
            cells.update({(high, lanes): "@", (high, lanes + 1): "`"})
            lanes += 2

        def around(high: int, target: int) -> None:
            """Take a rightward walk on row ``high`` down to a later row."""
            nonlocal right, bottom
            cells.update({(high, right): "`", (bottom, right): "`"})
            rise(bottom, target)
            right, bottom = right + 1, bottom + 1

        for col, cell in enumerate("# " * (2 * _SLOTS + 2)):
            cells[0, code + col] = cell
        around(0, tops[entry])
        over = 1
        for at, (body, loop, to) in enumerate(self.rows):
            top, text = tops[at], f"`{body}`" if loop else body
            if loop:
                cells[top, code] = "@"
                assert text.count("`") == len(to) + 2
                cells[top + 1, code + 1] = cells[top + 1, code + len(text)] = "`"
            cells |= {
                (top, code + 1 + col): cell
                for col, cell in enumerate(text)
                if cell != " "
            }
            turns = [col for col, cell in enumerate(text) if cell == "`"]
            turns = turns[1:-1] if loop else turns
            for low, (col, then) in enumerate(zip(turns, to, strict=True), top + 2):
                cells[low, code + 1 + col] = "`"
                if then < at:
                    rise(low, tops[then])
                else:
                    rise(low, over)
                    around(over, tops[then])
                    over += 1
        grid = [[" "] * (right + 1) for _ in range(bottom)]
        for (row, col), cell in cells.items():
            grid[row][col] = cell
        return "\n".join("".join(line).rstrip() for line in grid)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which holds the counters as ``2^a 3^b``."""
    w = _Writer()
    heads = {
        (state, slot): w.row("_")
        for state in range(len(machine) + 1)
        for slot in range(_SLOTS)
    }

    @cache
    def after(state: int, slot: int) -> int:
        """Go to ``state`` with ``slot`` operations of this round done."""
        if slot < _SLOTS:
            return heads[state, slot]
        return w.join(heads[state, 0])

    for (state, slot), head in heads.items():
        if state == len(machine):
            continue
        op, arg, *to = machine[state]
        if op == "out":
            w.rows[head] = (f"{arg}~`", False, [heads[to[0], slot]])
            continue
        prime = _PRIMES[arg]
        if op == "inc":
            then = w.operate([prime], [after(to[0], slot + 1)])
        else:
            divide = [0] * (prime - 1) + [1]

            late = slot + 1 == _SLOTS
            whole = w.operate(divide, [after(to[0], 1 if late else slot + 2)] * prime)
            whole = w.join(whole) if late else whole
            rest = after(to[1], slot + 1)
            then = w.operate([1] * prime, [whole] + [rest] * (prime - 1))
        w.rows[head] = ("`", False, [then])

    count = 2 ** start[0] * 3 ** start[1]
    then = w.row("1" * count + "`", heads[0, 0])
    size = 1
    while size <= 3**_SLOTS * count:
        then = w.join(then)
        for _ in range(2 * _SLOTS):
            then = w.until_ramp(then)
        size *= _RING
    return w.draw(then)


def compile_bounded(machine: Machine, layers: int) -> str:
    """Return the program for counters that start at 0 and keep ``a`` small.

    ``layers`` layers are on the ring, and one more goes round its own forever.  So
    ``a`` has to stay below ``30 ** layers``, and an operation always takes as long.
    """
    w = _Writer()
    heads = [w.row("_") for _ in range(len(machine) + 1)]
    starts = [w.until_ramp(head) for head in heads]
    for head, (op, arg, *to) in zip(heads, machine, strict=False):
        if op == "out":
            w.rows[head] = (f"{arg}~`", False, [heads[to[0]]])
            continue
        prime = _PRIMES[arg]
        if op == "inc":
            then = w.operate([prime], [starts[to[0]]])
        else:
            whole = w.operate([0] * (prime - 1) + [1], [starts[to[0]]] * prime)
            rest = [starts[to[1]]] * (prime - 1)
            then = w.operate([1] * prime, [w.until_ramp(whole), *rest])
        w.rows[head] = ("`", False, [then])
    then = w.join(heads[0])
    for _ in range(2 * _SLOTS + 1):
        then = w.until_ramp(then)
    for _ in range(layers):
        then = w.join(then)
        for _ in range(2 * _SLOTS):
            then = w.until_ramp(then)
    return w.draw(w.row("1`", then))


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, native_runner(run), count=4)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("IRC trench", compile_machine)


def test_a_layer_takes_twice_the_steps_of_the_one_below() -> None:
    """Layer 0 does what it likes, and a layer that moves is on any cell it likes.

    So no program moves a layer sooner than the least number of steps found here.
    Halting or turning a layer only takes time.  The first cell is one that acts or not.
    """
    deepest = 7
    for corner in ",^! ":
        start = ((corner, False),) * (deepest + 1)
        seen, front, steps = {start}, [start], 0
        least: dict[int, int] = {}
        while len(least) < deepest:
            steps += 1
            after = []
            for layers, command in product(front, ",^!"):
                depth, cell = 0, command
                while cell == "!" and depth <= deepest:
                    cell, depth = layers[depth][0], depth + 1
                if depth > deepest or cell not in ",^":
                    continue
                at, running = layers[depth]
                then = [(at, True)]
                if cell == "^":
                    then = [(to, True) for to in ",^!"] if running else []
                    if running:
                        least.setdefault(depth + 1, steps)
                for layer in then:
                    new = (*layers[:depth], layer, *layers[depth + 1 :])
                    if new not in seen:
                        seen.add(new)
                        after.append(new)
            front = after
        assert least[1] == 2
        assert all(least[k + 1] >= 2 * least[k] for k in range(1, deepest))


def _counting(bits: int) -> Machine:
    """Return a machine that prints a 1 for each value of some bits but 0."""
    machine: Machine = []
    for bit in range(bits):
        at = len(machine)
        machine += [("dec", bit, at + 3, at + 1), ("inc", bit, at + 2), ("out", 1, 0)]
    return machine


@pytest.mark.parametrize(
    ("bits", "layers"),
    [(2, 1), pytest.param(3, 2, marks=[pytest.mark.medium, pytest.mark.slow])],
)
def test_a_fixed_number_of_layers_runs_on(bits: int, layers: int) -> None:
    machine = _counting(bits)
    expected = "1" * (2**bits - 1)
    assert simulate(machine, (0,) * bits, 1000) == expected  # type: ignore[arg-type]
    assert native_runner(run)(compile_bounded(machine, layers)) == expected
