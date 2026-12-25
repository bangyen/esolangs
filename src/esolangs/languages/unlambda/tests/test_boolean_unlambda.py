"""unlambda generator tests."""

import pytest

import esolangs
from esolangs.languages.unlambda import generator as boolean
from scripts.benchmark import WrittenState
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_a_heavy_class,
    constant_programs,
)


def test_a_constant_reads_every_input() -> None:
    from esolangs.languages.unlambda.interpreter import _Machine

    for n, bit, options, program in constant_programs("Unlambda", range(1, 13)):
        if not options:
            assert len(program) == 4 * n + 2
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("Unlambda", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "7", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = count_steps(machine, 999, written=written)
            assert io.getvalue() == bit
            assert io.past_end == 0
            assert io.input_char() == ord("7")
            if not options:
                assert steps == 14 * n + 2


@pytest.mark.medium
def test_parity_attains_the_pair_list_ceiling(monkeypatch) -> None:
    """Parity with row 1 flipped ships the list at T + 35n - 2.

    Interchangeable inputs ship a list by count, and few states a walk, so
    those are withdrawn.
    """
    monkeypatch.setattr(boolean, "machine", lambda _: None)
    monkeypatch.setattr(boolean, "signed_lookups", lambda _: [])
    for n in range(3, 8):
        table = "".join(str(row.bit_count() & 1 ^ (row == 1)) for row in range(1 << n))
        program = esolangs.generate("Unlambda", table)
        assert len(program.source) == (1 << n) + 35 * n - 2
        assert _evaluate("Unlambda", program, inputs=n) == table


@pytest.mark.medium
def test_the_list_reads_past_ignored_inputs() -> None:
    """Every placement of ignored inputs, four characters each."""
    for n in (2, 3, 4, 5):
        for mask in range(1, 1 << n):
            used = [i for i in range(n) if mask >> i & 1]
            rows = "".join(str(row.bit_count() & 1) for row in range(1 << len(used)))
            table = "".join(
                rows[int("".join(f"{row:0{n}b}"[i] for i in used), 2)]
                for row in range(1 << n)
            )
            program = boolean._pair_list(rows, n, used)
            full = boolean._pair_list(rows, len(used), range(len(used)))
            assert len(program) == len(full) + 4 * (n - len(used))
            assert _evaluate("Unlambda", program, inputs=n) == table


def test_a_weight_can_be_a_large_part_of_the_table() -> None:
    """The numeral once recursed a unit at a time."""
    assert_a_heavy_class("Unlambda")


def test_one_step_repeats_for_every_input() -> None:
    """Two adjacent ones: the numeral alone grows."""
    adjacent = "".join(str(int("11" in f"{row:012b}")) for row in range(1 << 12))
    assert len(esolangs.generate("Unlambda", adjacent).source) == 166
    for divisor in (3, 5):
        table = "".join(str(int(row % divisor == 0)) for row in range(64))
        found = boolean.machine(table)
        assert found is not None
        assert _evaluate("Unlambda", boolean._walk(found, 6), inputs=6) == table
