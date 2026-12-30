"""Executed tests for the INTERCAL generator."""

import random

import pytest

from esolangs.languages.intercal.descriptor import LANGUAGE
from esolangs.languages.intercal.generator import intercal
from esolangs.languages.intercal.interpreter import run
from tests.support.generator_support import run_read

WORDS = LANGUAGE.contract.alphabet


def _run(table: str, row: int) -> str:
    n = len(table).bit_length() - 1
    output = run_read(run, intercal(table), WORDS, row, n)
    assert output in {"I\n", "V\n"}
    return "1" if output == "V\n" else "0"


def test_one_write_in_first_reads_every_input_spelt() -> None:
    """The page's input: "WRITE IN (input, using digits spelled out as words)"."""
    assert WORDS == ("ZERO", "ONE")
    for n in range(1, 8):
        first, *rest = intercal("01" * (1 << (n - 1))).splitlines()
        assert first.startswith("PLEASE WRITE IN .")
        assert first.count("+") == n - 1
        assert not any("WRITE IN" in line or "#@" in line for line in rest)


@pytest.mark.parametrize("n", range(4, 7))
@pytest.mark.medium
def test_programs_execute_on_sampled_tables(n: int) -> None:
    rng = random.Random(n)
    for _ in range(3):
        table = format(rng.getrandbits(1 << n), f"0{1 << n}b")
        assert "".join(_run(table, row) for row in range(1 << n)) == table
