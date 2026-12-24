"""Tests for the 1 + i Boolean generator."""

from fractions import Fraction
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.algebraic import parity_bias
from esolangs.languages.one_i import generator
from esolangs.languages.one_i import interpreter as native
from esolangs.languages.one_i.generator import _paired
from esolangs.languages.one_i.tests.witnesses import workspace_witness
from scripts.benchmark import WrittenState
from tests.support import generator_support as checks
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_three_parts,
    assert_two_halves,
    assert_two_numbers,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


@pytest.mark.medium
def test_every_row_prints_its_answer(monkeypatch) -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
            _check_arithmetic_tails()
            # The walk undercuts the straight line, whose text is pinned.
            with monkeypatch.context() as patch:
                patch.setattr(generator, "_walk", lambda *_: None)
                _check_shared_terms()
        checks.assert_every_row("1 + i", table)


def _check_shared_terms() -> None:
    """W equals the measured worst and steps equal L; it wins narrow tables.

    Equality is the positive control: a term one off fails.
    """
    from tests.support.witness_tables import narrow_automaton

    def adjacent_ones(n: int) -> str:
        """Three subtables a level, and no short sum of weighted inputs."""
        return "".join(str(int("11" in f"{row:0{n}b}")) for row in range(1 << n))

    for table, rows in (
        (adjacent_ones(12), (0, 1_365, 2_730, 4_095)),
        (narrow_automaton(8, 4, 1), None),
        (adjacent_ones(16), (0, 21_845, 43_690, 65_535)),
    ):
        n = len(table).bit_length() - 1
        source = generator.one_i(table)
        assert source == generator._shared(table, 1 << 30)
        steps, _bits = checks.measured_worst(
            native._Machine, "1 + i", source, table, rows
        )
        assert steps == len(source)
        if rows is not None:
            assert len(generator._tree(table, n)) == {12: 2_711, 16: 18_753}[n]


@pytest.mark.parametrize(
    ("name", "chars"),
    # Bits of b weigh against those of a; an ignored input lies between them.
    [("less", 48), ("equal", 61), ("ones", 20), ("ignored", 22)],
)
def test_inputs_weigh_against_each_other(name: str, chars: int) -> None:
    n = 7 if name == "ignored" else 6
    answer = {
        "less": lambda row: row >> 3 < row & 7,
        "equal": lambda row: row >> 3 == row & 7,
        "ones": lambda row: (row >> 3).bit_count() > (row & 7).bit_count(),
        "ignored": lambda row: (row >> 4).bit_count() > (row & 7).bit_count(),
    }[name]
    table = "".join(str(int(answer(row))) for row in range(1 << n))
    assert len(generator.one_i(table)) == chars
    checks.assert_every_row("1 + i", table)


def test_numbers_of_either_sign() -> None:
    """-1 is ``ii*``, a character under 1, and each doubling keeps its sign."""
    for k in range(-40, 41):
        code = generator._number(k) + "p"
        assert esolangs.run("1 + i", code).unwrap().output == str(k)
    assert len(generator._number(-1)) + 1 == len(generator._number(1))


def _check_constants() -> None:
    for n, bit, _options, program in checks.constant_programs("1 + i", range(1, 13)):
        for row in ("0" * n, "1" * n):
            io = ReadFirstIO(
                esolangs.encode_inputs("1 + i", [int(b) for b in row]) + "7\n",
                expected=n,
            )
            checks.assert_constant_output(native.run, program, io, bit, n)
            assert io.input_num() == 7


def _check_arithmetic_tails() -> None:
    assert generator._parity_reader("0", [], 2) is None
    assert generator.parity_bias is parity_bias
    with patch.object(
        generator,
        "parity_bias",
        side_effect=lambda table: (
            None if (bias := parity_bias(table)) is None else 1 - bias
        ),
    ) as corrupted:
        assert checks.evaluate_generated("1 + i", "01101001") == "10010110"
        assert corrupted.called

    tables = [f"{v:04b}" for v in range(16)]
    tables += [
        "".join(str(row.bit_count() % 2) for row in range(1 << n)) for n in (3, 7, 8)
    ]
    tables += [
        "".join(str((row & mask).bit_count() % 2) for row in range(1 << n))
        for n, mask in ((6, 32), (8, 129))
    ]
    tables += [
        "".join(
            str(int(bool(row & a) and (bool(row & b) != invert)))
            for row in range(1 << n)
        )
        for n, a, b, invert in ((4, 8, 2, False), (5, 16, 2, True))
    ]
    tables += [workspace_witness(n) for n in range(2, 10)]
    for table in tables:
        n = len(table).bit_length() - 1
        program = esolangs.generate("1 + i", table).source
        for row in (0, (1 << n) // 3, 1 << (n - 1), (1 << n) - 1):
            io = ReadFirstIO(
                esolangs.encode_inputs("1 + i", list(map(int, f"{row:0{n}b}"))) + "7\n",
                expected=n,
            )
            machine = native._Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = 0
            while not machine.halted:
                machine.step()
                written.sample(machine.workspace_snapshot())
                steps += 1
                for value in machine.values:
                    assert isinstance(value, native._Fn) or (
                        isinstance(value, tuple)
                        and all(isinstance(part, Fraction) for part in value)
                    )
            assert io.getvalue() == table[row]
            assert io.past_end == 0
            assert io.input_num() == 7


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 2,600 chars as one lookup."""
    assert_two_halves("1 + i", 547)
    # Three tables of four inputs xored: 430 chars as two lookups.
    assert_three_parts("1 + i", 203)


def test_two_numbers_are_walked_in_step() -> None:
    """Forced walks answer every row; two numbers sharing a 1 pin the size."""
    assert_two_numbers("1 + i", 71, _paired)
