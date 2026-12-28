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


def test_numbers_built_on_the_one_before_answer_every_row(monkeypatch) -> None:
    """A stack whose numbers copy the one before answers, shorter than without."""
    table = "1001000110110111010110000100101000100010011001011011000111110101"
    built = generator.one_i(table)
    checks.assert_every_row("1 + i", table, program=built)
    monkeypatch.setattr(generator, "_RELATIVE", False)
    assert len(built) < len(generator.one_i(table))


def test_answers_refuse_values_near_a_sign_change() -> None:
    """On the real line ``w^w`` has no sign, and log's branch cut has a signed zero."""
    assert generator._answers(1j) == "1010"
    for value in (1 + 0j, -2 + 0j, complex(-2, -0.0), 1e13j):
        assert generator._answers(value) is None
