"""The table folded into rows with layer 0's code wound around it."""

import random

import pytest

import esolangs
from esolangs.languages.irc_trench import generator
from esolangs.languages.irc_trench.interpreter import _Machine
from esolangs.languages.irc_trench.tests.resource_witnesses import ignoring
from esolangs.languages.irc_trench.walk import cells
from esolangs.runtime.io import ScriptedIO


def _longest(program: str, table: str, n: int, step: int = 1) -> int:
    longest = 0
    for row in range(0, 1 << n, step):
        machine = _Machine(program, ScriptedIO(f"{row:0{n}b}"))
        steps = 0
        while not machine.halted:
            machine.step()
            steps += 1
        assert machine.io.getvalue() == table[row]
        assert machine.io.progress() == n
        longest = max(longest, steps)
    return longest


@pytest.mark.medium
def test_every_split_and_ignored_input() -> None:
    """Every row count answers, with no skip passing a corner."""
    for ignored in [(), (0,), (3,), (2, 5), (7,), (8, 9)]:
        n = 6 + len(ignored) + 2 * (ignored == (7,))
        n = max(n, max(ignored, default=0) + 1)
        used = tuple(i for i in range(n) if i not in ignored)
        table = ignoring(n, used)
        weights, core = generator.input_weights(table, n)
        for high in range(1, len(used)):
            program = generator._frame(weights, high).draw(core)
            _longest(program, table, n, 1 if n < 8 else 3)


def test_the_fold_ships_where_it_takes_fewer_cells() -> None:
    rng = random.Random(1847)
    for n in (5, 7):
        table = "".join(rng.choice("01") for _ in range(1 << n))
        source = esolangs.generate("IRC trench", table).source
        assert isinstance(source, str)
        assert ("\n" in source) == (n == 7)
        _longest(source, table, n)
    _check_walk()


def _check_walk() -> None:
    """A table few states answer is walked, a row a state and one between."""
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    source = esolangs.generate("IRC trench", adjacent).source
    assert isinstance(source, str)
    assert cells(source) == 140
    _longest(source, adjacent, 12, 37)
