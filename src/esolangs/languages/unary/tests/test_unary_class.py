"""Two-counter machines in Unary: docs/proofs/turing-completeness.md.

A compiled program is about ``8^1000`` zeros, which no file holds.  So the machines
run from the Brainfuck that the zeros spell, and the spelling has its own test.
"""

from __future__ import annotations

from itertools import product

from esolangs.compressed import CompressedText
from esolangs.languages.unary import COMMANDS
from esolangs.languages.unary.interpreter import _drive, decode
from esolangs.runtime.brackets import BracketProgram
from esolangs.runtime.io import ScriptedIO
from tests.support.bit_tape import BRAINFUCK, lower
from tests.support.counter_machine import Machine, check_compiler


def _zeros(code: str) -> int:
    """Return how many zeros spell a Brainfuck program."""
    count = 1
    for command in code:
        count = 8 * count + COMMANDS.index(command)
    return count


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the Brainfuck that the program spells."""
    return lower(machine, start, BRAINFUCK)


def _run(code: str) -> str:
    io = ScriptedIO()
    _drive(BracketProgram.parse(code), io)
    return io.getvalue()


def test_every_brainfuck_program_is_a_count_of_zeros() -> None:
    for size in range(5):
        for commands in product(COMMANDS, repeat=size):
            code = "".join(commands)
            assert decode(CompressedText.repeated("0", _zeros(code))) == code


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)
