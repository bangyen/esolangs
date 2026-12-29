"""Tests for the 1 + i Boolean generator."""

import esolangs
from esolangs.languages.one_i import generator
from esolangs.languages.one_i.interpreter import _ZERO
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


def test_answers_refuse_a_power_the_decoder_would_overflow() -> None:
    """Here ``|w^w|`` passes 1e300, so ``-2 Im w^w`` could leave no finite sign."""
    assert generator._answers(complex(18476.879817306875, 924.6146315075491)) is None


def test_words_that_halt_or_leave_too_much_are_refused() -> None:
    """A copy of nothing, a halt, a value past 1e12 or a power that overflows."""
    assert generator._run((), ":") is None
    assert generator._run((), "iic+/") is None
    assert generator._run((complex(30, 0),), ":e") is None
    assert generator._answers(complex(9e11, 1)) is None


def test_the_stack_reads_a_sign_by_doubling() -> None:
    """``s < 2s`` is ``s > 0`` on every finite float the decoder leaves."""
    for s in (1e-300, 5e-324, 1.5, 4e300, 8e307):
        for value in (complex(s, 0), complex(-s, 0)):
            doubled = generator._arith("+", [value, value])
            compared = generator._arith(">", [value, (_ZERO, _ZERO)])
            assert generator._arith("<", [value, doubled]) == compared
