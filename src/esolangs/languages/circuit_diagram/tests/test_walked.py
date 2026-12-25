"""The walk: every kind of choice, inputs it skips, and where it wins."""

import pytest

from esolangs.generation.grid import grid_width
from esolangs.languages.circuit_diagram.generator import circuit_diagram
from esolangs.languages.circuit_diagram.generator.walked import _kind, walked
from esolangs.languages.circuit_diagram.tests.execution import execute


def _run(row: int) -> bool:
    return row & row >> 1 & row >> 2 > 0


def _nested(row: int, inputs: int) -> bool:
    """Say whether brackets, 0 open and 1 close, balance."""
    depth = 0
    for at in range(inputs):
        depth += -1 if row >> at & 1 else 1
        if depth < 0:
            return False
    return depth == 0


_RULES = {
    "run": lambda row, _: _run(row),
    "no run": lambda row, _: not _run(row),
    "nested": _nested,
    "parity": lambda row, _: row.bit_count() % 2 > 0,
    "thirds": lambda row, _: row % 3 == 0,
    "last 1": lambda row, _: _run(row) or row % 2 > 0,
}


def _table(name: str, inputs: int) -> str:
    return "".join("01"[_RULES[name](row, inputs)] for row in range(1 << inputs))


@pytest.mark.parametrize("name", _RULES)
def test_the_walk_answers_every_row(name: str) -> None:
    """Alone, and between ignored ports."""
    table = _table(name, 6)
    drawing = walked(table, range(6), 6)
    assert drawing is not None
    code = drawing.render()
    assert drawing.bounds() == (code.count("\n") + 1, grid_width(code))
    execute(table, code)
    apart = walked(table, range(1, 7), 8)
    assert apart is not None
    wide = "".join(table[row >> 1 & 63] for row in range(1 << 8))
    execute(wide, apart.render(), range(0, 1 << 8, 3))


def test_a_choice_with_a_settled_state_is_one_gate() -> None:
    """-1 always answers 0 and -2 always 1."""
    arms = [(3, 3), (-1, 3), (-2, 3), (3, -1), (3, -2), (3, 4)]
    kinds = ["copy", "and", "one", "zero", "or", "both"]
    assert [_kind(*pair) for pair in arms] == kinds


def test_many_states_are_not_walked() -> None:
    """A sum of eight inputs' weights 1 to 8 keeps too many apart."""
    table = "".join(
        "01"[sum(at + 1 for at in range(8) if row >> at & 1) % 17 == 0]
        for row in range(1 << 8)
    )
    assert walked(table, range(8), 8) is None


def test_a_swapped_choice_is_caught() -> None:
    """The positive control: one OR of the step drawn as an AND."""
    table = _table("run", 6)
    drawing = walked(table, range(6), 6)
    assert drawing is not None
    code = drawing.render()
    broken = code.replace("o-:", "a-:", 1)
    assert broken != code
    with pytest.raises(AssertionError):
        execute(table, broken)


@pytest.mark.parametrize(
    ("name", "n", "cells"), [("run", 8, 910), ("nested", 10, 1650)]
)
def test_the_walk_wins(name: str, n: int, cells: int) -> None:
    """The lookup takes 1,313 and 2,067 cells."""
    table = _table(name, n)
    code = circuit_diagram(table)
    assert (code.count("\n") + 1) * grid_width(code) == cells
    execute(table, code, range(0, 1 << n, 7 << (n - 8)))
