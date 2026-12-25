"""Tests for the Monotonic Boolfuck Boolean generator."""

import pytest

import esolangs
from esolangs.generation.projection import essential_inputs
from esolangs.languages.monotonic_boolfuck.walk import walk
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_native_rows,
    three_input_corpus_size,
)
from tests.support.held_walks import check_walks
from tests.support.witness_tables import SMALL_TABLES as TABLES


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
        from esolangs.languages.monotonic_boolfuck.interpreter import run

        program = esolangs.generate("Monotonic Boolfuck", table).source
        assert_native_rows("Monotonic Boolfuck", table, program, run, sentinel="Q")


def _check_constants() -> None:
    from esolangs.languages.monotonic_boolfuck.interpreter import _Machine

    for n in range(1, 13):
        for bit in "01":
            # From two inputs a loop reads a byte a pass.
            length = 20 if n == 1 else 3 * n + 19 + 2 * int(bit)
            taken = 20 if n == 1 else 14 * n + 9 + 2 * int(bit)
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate(
                    "Monotonic Boolfuck", bit * (1 << n), **options
                ).source
                source = "".join(program.split())
                assert len(source) == length
                for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                    io = ReadFirstIO(f"{row:0{n}b}" + "Q", expected=n)
                    machine = _Machine(source, io)
                    assert count_steps(machine, taken) == taken
                    assert io.getvalue() == bit
                    assert (machine.state.remaining, io.past_end) == (0, 0)
                    assert io.input_char() == ord("Q")
    assert three_input_corpus_size("Monotonic Boolfuck") == 21439
    check_walks(
        "Monotonic Boolfuck",
        lambda table, n: [walk(table, essential_inputs(table, n), n) or ""],
        1,
    )
