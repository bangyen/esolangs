"""Tests for the Jumpless Language Boolean generator."""

import random

import pytest

import esolangs
from esolangs.generation.projection import WeightedLookup, input_weights
from esolangs.languages.jumpless_language.generator import (
    _looked_up,
    _repeated,
    _summed,
    _walked,
    _windowed,
    jumpless_language,
)
from esolangs.languages.jumpless_language.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import assert_every_row
from tests.support.witness_tables import SMALL_TABLES as TABLES


def _answers(program: str, table: str) -> None:
    n = len(table).bit_length() - 1
    for row, answer in enumerate(table):
        ran = esolangs.run("Jumpless Language", program, stdin=f"{row:0{n}b}").unwrap()
        assert (ran.output, ran.input_reads) == (answer, n), (table, row)


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "1" * 16):
        assert_every_row("Jumpless Language", table)


def test_ignored_inputs_are_read_and_add_nothing() -> None:
    program = jumpless_language("0011" * 1024)  # row bit 1: input 10 alone
    assert program.count("Input 0\n") == 12
    assert program.count("||0") == 1
    for row in (0, 1, 2, 4095):
        result = esolangs.run("Jumpless Language", program, stdin=f"{row:012b}")
        assert result.unwrap().output == str(row >> 1 & 1)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_every_table_form_answers(seed: int) -> None:
    """Each form answers alone, on ones and zeros in the majority, inputs ignored."""
    rng = random.Random(seed)
    core = "".join(rng.choice("0001") for _ in range(32))
    shared = "".join(str(int(row.bit_count() > 3)) for row in range(64))
    ends = "".join(bit * 2 for bit in core), core * 2, "1" * 60 + "0" * 4
    for table in (*ends, shared):
        lookup = input_weights(table, 6)
        programs = [_looked_up(lookup), _windowed(lookup), _summed(lookup)]
        if table != shared:
            programs = programs[:2]
        for program in programs:
            assert program is not None
            _answers(program, table)


def test_a_single_block_has_no_windows() -> None:
    assert _windowed(WeightedLookup((2, 1), "0110")) is None


def test_every_walk_answers() -> None:
    """Walks answer with inputs ignored at either end too."""
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(64))
    for table in ("0110", "01", adjacent, adjacent * 2, "0" * 64 + adjacent):
        program = _walked(table, len(table).bit_length() - 1)
        assert program is not None
        _answers(program, table)
    ends = "".join(bit * 2 for bit in adjacent)
    program = _walked(ends, 7)
    assert program is not None
    _answers(program, ends)
    rng = random.Random(5)
    many = "".join(rng.choice("01") for _ in range(1 << 11))
    assert _walked(many, 11) is None


def test_repeated_lines_are_copied_until_they_stand() -> None:
    """The copies leave the same lines to run as writing them all out would."""
    for period in (1, 2, 3):
        step = [f"Set {i} {i + 1}" for i in range(period)]
        rest = [f"Set {i} 48" for i in range(period)]
        rest += [f"Output {i}" for i in range(period)] + ["Halt"]
        for times in range(1, 40):
            outputs = []
            for program in (step * times + rest, _repeated(step, times, rest)):
                io = ScriptedIO("")
                run("\n".join(program), io)
                outputs.append(io.getvalue())
            assert outputs[0] == outputs[1], (period, times)
