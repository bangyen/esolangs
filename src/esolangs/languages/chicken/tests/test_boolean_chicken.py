"""Tests for the Chicken Boolean generator."""

import pytest

import esolangs
from esolangs.languages.chicken.generator import _line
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
                # Blank lines exit on the pad's 0; an add pops it into a 1.
                assert program == (_line(2) + "\nchicken" if bit == "1" else "\n")
                for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                    io = ReadFirstIO(f"{row:0{n}b}")
                    machine = _Machine(program, io)
                    written = WrittenState(machine.workspace_snapshot())
                    steps = count_steps(machine, 1 + int(bit), written=written)
                    assert steps == 1 + int(bit)
                    assert io.getvalue() == bit
                    assert written.bits == 8 * n + 6 + 3 * int(bit)
                    assert io.past_end == 0
    assert three_input_corpus_size("Chicken") == 304885


@pytest.mark.medium
def test_every_route_answers_every_row() -> None:
    """A gap keeps the loop out, and a walk reads inputs it ignores."""
    from esolangs.languages.chicken.generator import _lookup, _loop, _walk

    table = "0110100110110010"
    used = [0, 1, 2, 3]
    assert _loop(table, [0, 1, 3, 4]) is None
    looped, walked = _loop(table, used), _walk(table, 4)
    assert looped is not None
    assert walked is not None
    for program in (_lookup(table, used), looped, walked):
        assert_every_row("Chicken", table, program=program)
    for wide in (table + table, "".join(bit * 2 for bit in table)):
        assert_every_row("Chicken", wide)


@pytest.mark.medium
def test_a_counted_down_loop_starts_from_its_first_line() -> None:
    """The first line is the counter, whatever its count runs as: a push, an opcode
    popping the pad and a blank line, a char, or (load, store) a stored counter."""
    from esolangs.languages.chicken.generator import _loop

    rows = "0111"
    for stop in range(2, 11):
        used = [stop - 2, stop - 1]
        table = "".join(
            rows[int("".join(f"{row:0{stop}b}"[at] for at in used), 2)]
            for row in range(1 << stop)
        )
        program = _loop(rows, used)
        assert program is not None
        assert program.startswith(_line(stop)) == (stop not in (6, 7))
        assert_every_row("Chicken", table, program=program.removesuffix("\n"))


@pytest.mark.medium
def test_a_scanned_table_answers_from_either_first_row() -> None:
    """The scan starts one row early when row 0 is a 1, and a short input reads 0s."""
    from esolangs.languages.chicken.generator import _scan

    used = list(range(10))
    assert _scan("01" * 256, used[:9]) is None
    assert _scan("01" * 512, [*used[1:], 10]) is None
    table = "0110100110110010111" * 53 + "01101100011101001"
    for rows in (table, "1" + table[1:]):
        program = _scan(rows, used)
        assert program is not None
        program = program.removesuffix("\n")
        for row in (0, 1, 2, 3, 511, 512, 513, 1022, 1023, *range(5, 1000, 97)):
            text = f"{row:010b}"
            result = run("Chicken", program, stdin=text, timeout=20)
            assert result.output == rows[row]
        for prefix in ("", "0", "1", "011"):
            row = int(prefix.ljust(10, "0"), 2)
            result = run("Chicken", program, stdin=prefix, timeout=20)
            assert result.output == rows[row]
