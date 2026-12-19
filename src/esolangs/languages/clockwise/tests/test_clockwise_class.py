"""Clockwise is weaker than one counter: docs/proofs/weaker-classes.md#clockwise."""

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
