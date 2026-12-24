"""Tests for the Jumpless Language Boolean generator."""

import random

import pytest

import esolangs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.jumpless_language.generator import _windowed, jumpless_language
from esolangs.languages.jumpless_language.walk import _repeated, walks
from tests.support.generator_support import assert_every_row
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import row_bits


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "1" * 16):
        assert_every_row("Jumpless Language", table)


def test_the_minority_table_writes_only_the_odd_entries() -> None:
    assert jumpless_language("0" * 63 + "1").count("\nSet ") < 6 * 6 + 8
    assert "Output |0" in jumpless_language("01")


def test_ignored_inputs_share_the_first_ones_cell() -> None:
    """An ignored input past the tenth would otherwise cost another digit."""
    assert jumpless_language("0" * 4096).split("\n")[:12] == ["Input 0"] * 12
    program = jumpless_language("0011" * 1024)  # row bit 1: input 10 alone
    assert program.count("Input 0\n") == 11
    assert program.count("Input 10\n") == 1
    for row in (0, 1, 2, 4095):
        result = esolangs.run("Jumpless Language", program, stdin=f"{row:012b}")
        assert result.unwrap().output == str(row >> 1 & 1)


@pytest.mark.parametrize("b", [1, 2, 3])
def test_windowed_table_answers_every_row(b: int) -> None:
    """Each block width answers, with an ignored input, on majority 1."""
    rng = random.Random(b)
    n = 6
    core = "".join(rng.choice("01") for _ in range(1 << (n - 1)))
    ignored = "".join(core[(row >> 1 & ~0b11) | (row & 0b11)] for row in range(1 << n))
    ones = "".join("1" if rng.random() < 0.8 else "0" for _ in range(1 << n))
    for table in (ignored, ones):
        kept = essential_inputs(table, n)
        program = _windowed(read_at(table, kept, n), n, kept, b)
        for row in range(1 << n):
            bits = row_bits(row, n)
            stdin = esolangs.encode_inputs("Jumpless Language", bits, truth_table=table)
            result = esolangs.run("Jumpless Language", program, stdin=stdin).unwrap()
            assert result.output == table[row], (table, row)
            assert result.input_reads == n


@pytest.mark.medium
def test_every_walk_answers_every_row() -> None:
    """Each order and each way to repeat the lines, with ignored inputs too."""
    rules = (
        lambda row, _: row & row >> 1 > 0,
        lambda row, half: row >> half < row & (1 << half) - 1,
        lambda row, half: (row >> half) + (row & (1 << half) - 1) >= 1 << half,
    )
    shipped = []
    for rule in rules:
        for n, ignored in ((2, []), (3, []), (6, []), (7, []), (8, [2, 5])):
            kept = [i for i in range(n) if i not in ignored]
            size = len(kept)
            half = size // 2
            entries = "".join(str(int(rule(row, half))) for row in range(1 << size))
            programs = list(walks(entries, n, kept))
            assert programs
            for row in range(1 << n):
                bits = row_bits(row, n)
                core = int("".join(str(bits[i]) for i in kept), 2)
                stdin = "".join(map(str, bits))
                for program in programs:
                    result = esolangs.run("Jumpless Language", program, stdin=stdin)
                    got = result.unwrap()
                    assert (got.output, got.input_reads) == (entries[core], n), program
        table = "".join(str(int(rule(row, 5))) for row in range(1 << 10))
        shipped.append(len(jumpless_language(table)))
    assert shipped == [186, 349, 328]


def test_repeated_lines_are_copied_until_they_stand() -> None:
    """The copies leave the same lines to run as writing them all out would."""
    from esolangs.languages.jumpless_language.interpreter import run
    from esolangs.runtime.io import ScriptedIO

    for period in (1, 2, 3):
        for count in range(1, 40):
            lines = [f"Set {i % period} {i % period + 1}" for i in range(count)]
            rest = [f"Set {j} 48" for j in range(period)]
            rest += [f"Output {j}" for j in range(period)] + ["Halt"]
            outputs = []
            for program in ([*lines, *rest], _repeated(lines, period, rest)):
                io = ScriptedIO("")
                run("\n".join(program), io)
                outputs.append(io.getvalue())
            assert outputs[0] == outputs[1], (period, count)
