"""Tests for the SendStuff Boolean generator."""

from random import Random

import pytest

import esolangs
from esolangs.languages.sendstuff._constant import constant_table
from esolangs.languages.sendstuff.tests.resource_witnesses import size_witness
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.generator_support import (
    assert_every_row,
)

#: Nonconstant one- and two-input tables; a diagram's sharing bugs show here first.
TABLES = [format(i, f"0{2**n}b") for n in (1, 2) for i in range(1, 2**2**n - 1)]


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "01":
            assert_analysis_complement("SendStuff", "decision_layers")
        assert_every_row("SendStuff", table)


@pytest.mark.medium
def test_size_witness_runs(subtests: pytest.Subtests) -> None:
    for n in [5, 6, 7, 8, 9, 10]:
        with subtests.test(n=n):
            table = size_witness(n)
            program = esolangs.generate("SendStuff", table)
            assert _evaluate("SendStuff", program, inputs=n, max_rows=1 << n) == table


@pytest.mark.medium
@pytest.mark.parametrize("n", [12, 16, pytest.param(19, marks=pytest.mark.slow)])
def test_large_size_witness_runs(n: int) -> None:
    table = size_witness(n)
    program = esolangs.generate("SendStuff", table)
    row = 1 << (n - 1)
    result = esolangs.run("SendStuff", program.source, stdin=f"{row:0{n}b}").unwrap()
    assert result.output == table[row]


@pytest.mark.medium
def test_one_constant_answers_with_ignored_inputs() -> None:
    for ignored in [(), (0,), (9,), (2, 5), (0, 1, 4, 8, 9)]:
        n = 10
        used = [i for i in range(n) if i not in ignored]
        inner = f"{Random(7).getrandbits(1 << len(used)):0{1 << len(used)}b}"
        rows = [f"{row:0{n}b}" for row in range(1 << n)]
        table = "".join(inner[int("".join(row[i] for i in used), 2)] for row in rows)
        # A line may break anywhere but inside a number its macros spell.
        folded = esolangs.generate("SendStuff", table, width=40).source
        for program in (constant_table(inner, n, used), folded):
            for row in range(0, 1 << n, 13):
                result = esolangs.run("SendStuff", program, stdin=rows[row]).unwrap()
                assert result.output == table[row]
