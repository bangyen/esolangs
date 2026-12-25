"""Tests for the 1 + i Boolean generator."""

import esolangs
from esolangs.languages.one_i import generator
from tests.support import generator_support as checks
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        checks.assert_every_row("1 + i", table)


def test_steps_reach_every_target() -> None:
    """Rises and falls of any size, from a value of either sign, and none."""
    for child, low in (([0, 1, 1, 0], -2), ([3, 0, 5, 5, 1], 0), ([2, 2], 0)):
        for at, value in enumerate(child, low):
            code = generator._number(at) + generator._step(child, low) + "p"
            assert esolangs.run("1 + i", code).unwrap().output == str(value)
