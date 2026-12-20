"""Clockwise is weaker than one counter: docs/proofs/weaker-classes.md#clockwise.

Its halting is L-hard: docs/proofs/halting-cost.md#one-counter.
"""

from __future__ import annotations

import random

from esolangs.languages.clockwise.interpreter import _Machine, move
from esolangs.runtime.io import ScriptedIO
from tests.support.lasso import Lasso
from tests.support.stack_machine import run_machine


def _halts(rows: list[str]) -> bool:
    """Decide a program by its accumulator, a stack with a sign."""
    machine = _Machine(rows, ScriptedIO("0"))
    lasso = Lasso()
    while not machine.halted:
        *control, value, out, offset = machine._core
        # A parity test reads the last bit, which the height alone does not show.
        key = *control, out, offset, (value > 0) - (value < 0), value % 2
        if lasso.closes(key, abs(value)):
            return False
        try:
            machine.step()
        except ValueError:
            return True
    return True


def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(5000):
        size = rng.randint(4, 6)
        rows = [rng.choices("+-R?!.; S", (3, 1, 3, 3, 2, 1, 1, 6, 1), k=size)]
        rows += [rng.choices("+-R?!  ", k=size) for _ in range(size - 1)]
        # A ring of turns keeps more of the runs inside.
        for row, col in ((0, -1), (-1, -1), (-1, 0)):
            rows[row][col] = "R"
        count[_halts(["".join(row) for row in rows])] += 1
    assert min(count) > 20, count


def test_an_accumulator_that_grows_forever_is_a_repeat() -> None:
    assert not _halts([" ?+R", "    ", " R R"])


def test_no_two_places_lead_to_the_same_one() -> None:
    """For a fixed accumulator each step is one-to-one on cells and headings."""
    rng = random.Random(0)
    for value in (-3, 0, 1, 2) * 100:
        rows = ["".join(rng.choices("+-R?!.; S", k=6)) for _ in range(6)]
        places = [
            move(row, col, heading, rows, value)[:3]
            for row in range(6)
            for col in range(6)
            for heading in range(4)
        ]
        assert len(set(places)) == len(places)


#: The ring counts up by 2 at a 3 (0110011) and down by 2 at a 0 (0110000).
COMPARE = [" .?.....+.-.R", "             ", "R ?         R"]


def test_it_compares_two_counts() -> None:
    """``3^i 0^j`` halts iff ``i <= j``, which no finite machine decides."""
    for i in range(1, 11):
        for j in range(1, 11):
            machine = _Machine(COMPARE, ScriptedIO("3" * i + "0" * j))
            end = run_machine(machine, 20_000)
            assert end == ("halt" if i <= j else "limit"), (i, j)


#: Four reads a round, so an 8-bit character always meets them at the same bits.
DRIFT = ["  ?.+..+.--R", "            ", "R ?        R"]


def _peak(char: str, count: int) -> int:
    """Return the greatest accumulator of a run on ``char^n 0 char^n 1`` that halts."""
    machine = _Machine(DRIFT, ScriptedIO(f"{char * count}0{char * count}1"))
    peak = 0
    for _ in range(20_000):
        if machine.halted:
            return peak
        machine.step()
        peak = max(peak, abs(machine.acc))
    raise AssertionError("did not halt")


def test_the_bound_needs_characters_of_seven_bits() -> None:
    """The second run of an 8-bit character starts 7 bits off, and undoes the first."""
    assert _peak("\xaa", 100) > 4 * _peak("\xaa", 20) > 200
    # Control: ASCII characters.
    for char in "%.4AGNRTXgi":
        assert _peak(char, 100) == _peak(char, 20) <= 5


def compile_path(to: list[int], goal: int) -> list[str]:
    """Return a program that halts iff the path from node 0 comes to ``goal``.

    ``to`` has the one way out of each node.  A node is a row that runs left.  An edge
    comes down on it with a 1, so ``?`` turns it there, and one that came in further
    right goes straight on with a 0.
    """
    edges = [(None, 0), *((node, to[node]) for node in range(len(to)) if node != goal)]
    first, left = 2 * len(to) + 3, len(to) + 2
    cells = {(first + goal, 0): "R"}
    for at, (node, into) in enumerate(edges):
        col, row = left + 2 * at, 0 if node is None else 2 * node + 2
        cells |= {(row, col): "R", (row + 1, col): "+"}
        cells |= {(first + into, col): "?", (first + into, col - 1): "S"}
        if node is not None:
            cells |= {(first + node, node + 1): "R", (row, node + 1): "R"}
    width = left + 2 * len(edges)
    return [
        "".join(cells.get((row, col), " ") for col in range(width))
        for row in range(first + len(to))
    ]


def test_a_path_in_a_graph_compiles() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(300):
        size = rng.randint(2, 9)
        to = [rng.randrange(size) for _ in range(size)]
        goal, at = rng.randrange(size), 0
        for _ in range(size):
            at = at if at == goal else to[at]
        machine = _Machine(compile_path(to, goal), ScriptedIO())
        seen = set()
        while not machine.halted and machine.state not in seen:
            seen.add(machine.state)
            machine.step()
        assert machine.halted == (at == goal), (to, goal)
        count[at == goal] += 1
    assert min(count) > 100, count


#: Eight reads a round.  It goes on round the ring on the left while the accumulator
#: is not 0, and then halts if the seventh bit from there is a 0.
EQUAL = [
    ".S      R            ",
    " R    ..?.......!-?+R",
    "        -         R R",
    "        -            ",
    "        -            ",
    "        .            ",
    "        .            ",
    "        +            ",
    " R+..+..R            ",
    "R               R    ",
]


def test_it_tells_equal_runs_of_an_8_bit_character() -> None:
    """With p > q the tests see the same numbers for each p - q, and more for more."""

    def halts(p: int, q: int, steps: int) -> bool:
        text = "\xaa" * p + "!" + "\xaa" * q + '"'
        end = run_machine(_Machine(EQUAL, ScriptedIO(text)), steps)
        assert end in ("halt", "limit")
        return end == "halt"

    for p in range(1, 11):
        for q in range(1, 11):
            assert halts(p, q, 5000) == (p == q), (p, q)
    assert halts(100, 100, 20_000)


def test_a_longer_first_run_gains_in_every_round_of_the_input() -> None:
    """After four rounds of the input the program is at the same place again."""
    for more in (1, 2, 5):
        text = "\xaa" * (1 + more) + '!\xaa"'
        machine = _Machine(EQUAL, ScriptedIO(text))
        bits = len(machine.inp)
        seen: list[list[tuple[int, int]]] = [[]]
        offset = 0
        while len(seen) <= 9:
            row, col, heading, value, _, now = machine._core
            if now < offset:
                seen.append([])
            offset = now
            if (row, col, heading) == (1, 8, 0):
                assert value > 0
                seen[-1].append((now, value))
            machine.step()
        assert 4 * bits % 8 == 0
        for early, late in zip(seen[1:5], seen[5:9], strict=True):
            gains = {
                (then[0] - was[0], then[1] - was[1])
                for was, then in zip(early, late, strict=True)
            }
            assert gains == {(0, 16 * more - 4)}
