"""Covers :mod:`esolangs.languages.eval.generator`."""

import random

import pytest

import esolangs
from esolangs._bindings import TEMPLATE_CHAR
from esolangs.languages.eval import generator
from esolangs.languages.eval.generator import PAIR
from esolangs.languages.eval.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import (
    assert_halves_in_step,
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


def test_every_fill_has_one_width() -> None:
    """The template holds one run per input, and folding never leaks a bit."""
    for table in ("0110", "0001", "11110000", "11001100", "00001101"):
        n = len(table).bit_length() - 1
        template = esolangs.generate("Eval", table)
        assert template.source.count(TEMPLATE_CHAR) == n * len(PAIR[0])
        assert template.source.startswith(TEMPLATE_CHAR * n * len(PAIR[0]))
        fills = [
            esolangs.Language("Eval").instantiate(template, row_bits(row, n)).source
            for row in range(1 << n)
        ]
        assert {len(fill) for fill in fills} == {len(template.source)}


def test_constants_print_with_their_inputs_staged() -> None:
    for n, bit, options, template in constant_artifacts("Eval", range(1, 13)):
        assert template.source.count("$") == 2 * n
        assert options or len(template.source) == 2 * n + 2
        assert template.bindings.setters == (PAIR,) * n
        for bits in ([0] * n, [1] * n):
            program = esolangs.Language("Eval").instantiate(template, bits)
            io = ScriptedIO("7")
            run(program.source, io)
            assert io.getvalue() == bit
            assert io.reads == 0
            assert io.input_char() == ord("7")


def test_the_lookup_answers_with_and_without_string_drops() -> None:
    """A string first drops entries at six inputs; an ignored input is drained."""
    for n in (3, 4, 5, 6):
        table = f"{random.Random(n + 40).getrandbits(1 << n):0{1 << n}b}"
        source = esolangs.generate("Eval", table).source
        assert ('"' in source) == (n >= 6)
        _every_row(table)
        _every_row(table + table)


def test_every_drop_pops_its_entries() -> None:
    for size in (1, 2, 3, 8, 24, 32, 128, 1024):
        drop = generator._drop(size)
        assert len(drop) <= size
        assert _run("0+" + "0" * size + drop + ".") == "1"
        assert _run("0+0" + "0" * size + drop + ".") == "0"


@pytest.mark.medium
def test_a_walk_answers_every_row() -> None:
    """Its string runs once a read input, whichever inputs are ignored."""
    core = [int("11" in f"{row:06b}") for row in range(64)]
    for table in (
        core,
        core * 2,
        [bit for bit in core for _ in range(2)],
        [core[row >> 4 << 3 | row & 7] for row in range(128)],
    ):
        text = "".join(map(str, table))
        assert esolangs.generate("Eval", text).source.startswith('"')
        _every_row(text)


def test_two_numbers_are_compared() -> None:
    assert_halves_in_step("Eval", 396)
