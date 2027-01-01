"""Covers :mod:`esolangs.languages.eval.generator`."""

import random

import pytest

import esolangs
from esolangs.languages.eval.generator import PAIR
from esolangs.languages.eval.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import (
    constant_artifacts,
)
from tests.support.witness_tables import row_bits


def _run(program: str) -> str:
    io = ScriptedIO("")
    run(program, io)
    return io.getvalue()


def _every_row(table: str) -> None:
    n = len(table).bit_length() - 1
    template = esolangs.generate("Eval", table)
    for row in range(1 << n):
        program = esolangs.Language("Eval").instantiate(template, row_bits(row, n))
        assert _run(program.source) == table[row], row


def test_constants_print_with_their_inputs_staged() -> None:
    for n, bit, options, template in constant_artifacts("Eval", range(1, 13)):
        assert template.source.count("$") == n
        assert options or len(template.source) == n + 6
        assert template.bindings.setters == (PAIR,) * n
        for bits in ([0] * n, [1] * n):
            program = esolangs.Language("Eval").instantiate(template, bits)
            io = ScriptedIO("7")
            run(program.source, io)
            assert io.getvalue() == bit
            assert io.reads == 0
            assert io.input_char() == ord("7")


def test_the_queue_answers_every_row() -> None:
    """From n=4 it holds a random table; ignored inputs drain."""
    for n in (3, 4, 5, 6, 7):
        table = f"{random.Random(n + 40).getrandbits(1 << n):0{1 << n}b}"
        assert ('"' in esolangs.generate("Eval", table).source) == (n >= 4)
        _every_row(table)
        _every_row(table + table)
        _every_row("".join(bit * 2 for bit in table))


@pytest.mark.medium
def test_a_walk_answers_every_row() -> None:
    """Its string runs once a read input, whichever inputs are ignored."""
    core = [int("11" in f"{row:08b}") for row in range(256)]
    for table in (
        core,
        core * 2,
        [bit for bit in core for _ in range(2)],
        [core[row >> 5 << 4 | row & 15] for row in range(512)],
    ):
        text = "".join(map(str, table))
        assert esolangs.generate("Eval", text).source.startswith('`?~~"')
        _every_row(text)
