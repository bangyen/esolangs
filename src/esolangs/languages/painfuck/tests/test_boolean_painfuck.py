"""painfuck generator tests."""

import random
from collections.abc import Iterable

import pytest

import esolangs
from esolangs.generation.projection import essential_inputs
from esolangs.languages.painfuck import generator as boolean
from esolangs.languages.painfuck.generator import _constant, painfuck
from esolangs.languages.painfuck.held import held_walks
from esolangs.languages.painfuck.interpreter import _Machine, run
from esolangs.languages.painfuck.lookup import _VALUES, _moves, word_lookup
from esolangs.runtime.io import ScriptedIO
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_constant_output,
    assert_three_parts,
    assert_two_halves,
    constant_programs,
)
from tests.support.held_walks import check_walks


class TestPainfuck:
    @pytest.mark.medium
    def test_commands_are_preshifted_for_the_trans_table(self) -> None:
        """The interpreter shifts commands through its cycles, so the source
        must be the inverse shift; the translated commands are the BF moves."""
        from esolangs.languages.painfuck.interpreter import _translate

        _check_constants()
        _check_one_odd_row()
        program = boolean.painfuck("0110")
        translated = _translate(program)
        assert "a" in translated  # [ loops
        assert "b" in translated  # ] loops
        assert translated.count("a") == translated.count("b")
        assert "eb" in translated  # the one arm halts before the loop closes
        assert "vri" in _translate(painfuck("1110"))


def test_two_input_stream_tails() -> None:
    longest = set()
    max_steps = 0
    for mask in range(16):
        table = f"{mask:04b}"
        tail = boolean._last_two(table)
        assert len(tail) <= 10
        if len(tail) == 10:
            longest.add(table)
        for row, answer in enumerate(table):
            machine = _Machine(
                boolean._encode(tail), ScriptedIO(" ".join(f"{row:02b}"))
            )
            steps = 0
            while not machine.halted:
                machine.step()
                steps += 1
            assert machine.io.getvalue() == answer
            max_steps = max(max_steps, steps)
    assert longest == {"0110", "0111", "1000", "1001", "1011", "1101"}
    assert max_steps == 9


def test_values_build_their_residues() -> None:
    for residue, text in enumerate(_VALUES):
        io = ScriptedIO("")
        run(boolean._encode(text + "o"), io)
        assert (int(io.getvalue()) - residue) % 16 == 0
        assert len(text) + len(_VALUES[(residue + 8) % 16]) <= 7
    for distance, text in enumerate(_moves(60)):
        # The cell reached holds one; stepping back over it finds the start.
        machine = _Machine(boolean._encode(text), ScriptedIO(""))
        while not machine.halted:
            machine.step()
        assert machine.origin == distance


def _lookup_answers(table: str, rows: Iterable[int]) -> None:
    n = len(table).bit_length() - 1
    program = boolean._encode(word_lookup(table, n))
    for row in rows:
        io = ScriptedIO("\n".join(f"{row:0{n}b}") + "\n7\n")
        machine = _Machine(program, io)
        steps = 0
        while not machine.halted:
            machine.step()
            steps += 1
        assert io.getvalue() == table[row], (table, row)
        assert steps <= 5 * n * n + 9 * n + 60
        assert io.input_num() == 7


@pytest.mark.medium
def test_lookup_answers_every_small_table() -> None:
    """Two inputs use no address move; ignored inputs are read in place."""
    for n in (2, 3):
        for mask in range(1 << (1 << n)):
            table = f"{mask:0{1 << n}b}"
            if len(essential_inputs(table, n)) > 1:
                _lookup_answers(table, range(1 << n))


@pytest.mark.medium
@pytest.mark.parametrize("n", [5, 8, 9, 11])
def test_lookup_forks_and_ignored_inputs(n: int) -> None:
    rng = random.Random(n)
    table = "".join(rng.choices("01", k=1 << n))
    rows = [0, (1 << n) - 1, *(rng.randrange(1 << n) for _ in range(30))]
    _lookup_answers(table, rows)
    half = 1 << (n - 1)
    _lookup_answers(table[:half] * 2, rows)
    _lookup_answers("".join(bit * 2 for bit in table[:half]), rows)
    # Equal halves under a fork read their bit without one.
    quarter = table[: half // 2]
    _lookup_answers(table[:half] + quarter * 2, rows)


def _check_constants() -> None:
    for n, bit, _options, program in constant_programs("Painfuck", range(1, 13)):
        for row in ("0" * n, "1" * n):
            io = ReadFirstIO(
                esolangs.encode_inputs("Painfuck", [int(b) for b in row]) + "7\n",
                expected=n,
            )
            assert_constant_output(run, program, io, bit, n)
            assert io.input_num() == 7

    for n in (6, 7, 8, 13, 14, 48, 49, 50, 342, 343, 344, 511, 512):
        for bit in (0, 1):
            io = ScriptedIO("1\n" * n + "7\n")
            run(_constant(n, bit), io)
            assert io.getvalue() == str(bit)
            assert io.reads == n
            assert io.input_num() == 7


def _check_one_odd_row() -> None:
    for n in range(1, 9):
        for table in ("0" + "1" * ((1 << n) - 1), "1" + "0" * ((1 << n) - 1)):
            program = painfuck(table)
            for row in (0, 1, (1 << n) - 1):
                io = ScriptedIO("\n".join(f"{row:0{n}b}") + "\n7\n")
                machine = _Machine(program, io)
                steps = 0
                while not machine.halted:
                    machine.step()
                    steps += 1
                assert io.getvalue() == table[row]
                assert io.reads == n
                assert io.input_num() == 7
    table = "00001000"
    program = painfuck(table)
    machine = _Machine(program, ScriptedIO("1\n0\n0\n"))
    steps = 0
    while not machine.halted:
        machine.step()
        steps += 1
    assert machine.io.getvalue() == "1"


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 3,358 chars as one lookup."""
    assert_two_halves("Painfuck", 285)
    # Three tables of four inputs xored: 377 chars as two lookups.
    assert_three_parts("Painfuck", 242)


@pytest.mark.medium
def test_a_held_walk_answers_in_every_order() -> None:
    check_walks("Painfuck", lambda *at: map(boolean._encode, held_walks(*at)), 3)
