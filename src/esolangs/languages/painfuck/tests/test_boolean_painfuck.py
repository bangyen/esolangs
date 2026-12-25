"""painfuck generator tests."""

import pytest

import esolangs
from esolangs.languages.painfuck import generator as boolean
from esolangs.languages.painfuck.generator import _constant, painfuck
from esolangs.languages.painfuck.interpreter import _Machine, run
from esolangs.languages.painfuck.lookup import _moves, _texts
from esolangs.runtime.io import ScriptedIO
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_constant_output,
    constant_programs,
)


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


def test_values_build_their_residues() -> None:
    for start in (0, 7):
        texts = _texts(start)
        assert sorted(texts) == list(range(256))
        for residue, (text, value) in texts.items():
            io = ScriptedIO(f"{start}\n")
            run(boolean._encode(f"i{text}o"), io)
            assert int(io.getvalue()) == value
            assert value % 256 == residue
    for distance, text in enumerate(_moves(60)):
        # The cell reached holds one; stepping back over it finds the start.
        machine = _Machine(boolean._encode(text), ScriptedIO(""))
        while not machine.halted:
            machine.step()
        assert machine.origin == distance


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
