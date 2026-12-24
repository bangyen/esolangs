"""Tests for the Chicken Boolean generator."""

import pytest

import esolangs
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import count_steps
from tests.support.execution import run_observed as run
from tests.support.generator_support import (
    assert_every_row,
    three_input_corpus_size,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
        n = len(table).bit_length() - 1
        program = esolangs.generate("Chicken", table).source
        # Missing characters are false; arithmetic coercion would produce NaN.
        for prefix in ("", "0", "1"):
            row = int(prefix.ljust(n, "0"), 2)
            assert run("Chicken", program, stdin=prefix, timeout=5).output == table[row]
        assert_every_row("Chicken", table, program=program)
    _check_quarters()


def _check_constants() -> None:
    assert_analysis_complement("Chicken", "read_at")
    from esolangs.languages.chicken.interpreter import _Machine

    for n in range(1, 13):

        class ReadFirstIO(ScriptedIO):
            expected = n

            def _write(self, value):
                assert self.position() == self.expected
                super()._write(value)

        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Chicken", bit * (1 << n), **options).source
                assert program == ("chicken chicken\n\nchicken" if bit == "1" else "\n")
                for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                    io = ReadFirstIO(f"{row:0{n}b}")
                    machine = _Machine(program, io)
                    written = WrittenState(machine.workspace_snapshot())
                    steps = count_steps(machine, 1 + int(bit), written=written)
                    assert steps == 1 + int(bit)
                    assert io.getvalue() == bit
                    assert written.bits == 8 * n + 5 + 4 * int(bit)
                    assert io.past_end == 0
    assert three_input_corpus_size("Chicken") == 284989


def _check_quarters() -> None:
    """Every quarter's fold runs every row; from n=16 it ships smaller."""
    import random
    from itertools import product

    from esolangs.languages.chicken.generator import _folded, chicken

    for bits, index, digit in product(range(2, 6), range(4), "01"):
        rng = random.Random(bits * 8 + index * 2 + int(digit))
        quarter = 1 << (bits - 2)
        cells = [rng.choice("01") for _ in range(4 * quarter)]
        cells[index * quarter : (index + 1) * quarter] = digit * quarter
        table = "".join(cells)
        folded = _folded(table, bits, quarter=True)
        # Halves that fold the rest to one row leave no quarter.
        assert folded is not None or _folded(table, bits) is not None
        if folded is not None:
            assert_every_row("Chicken", table, program=folded)
    rng = random.Random(16)
    table = "".join(rng.choice("01") for _ in range(3 << 14)) + "0" * (1 << 14)
    assert chicken(table) == _folded(table, 16, quarter=True).removesuffix("\n")
    assert len(chicken(table)) == 261747


@pytest.mark.medium
def test_weighted_sums_answer_every_row() -> None:
    """Weights of both signs, one that skips a multiplier, and one input ignored."""
    from esolangs.languages.chicken.generator import _program, _summed

    pairs = [(a, b) for a in range(8) for b in range(8)]
    for answers in (
        [a < b for a, b in pairs],
        [a == b for a, b in pairs],
        [(8 * a + b) % 7 == 0 for a, b in pairs],
        [a + b >= 8 for a, b in pairs],
    ):
        table = "".join(str(int(answer)) for answer in answers)
        for program in _summed(table, list(range(6))):
            assert_every_row("Chicken", table, program=program)
        assert_every_row("Chicken", table + table)
    weights, low = (-3, 6, 3, -2), -5
    outputs = "011010011101001"
    table = "".join(
        outputs[sum(w for i, w in enumerate(weights) if row >> (3 - i) & 1) - low]
        for row in range(16)
    )
    program = _program(outputs, [0, 1, 2, 3], weights=weights, low=low)
    assert_every_row("Chicken", table, program=program)
