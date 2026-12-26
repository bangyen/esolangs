"""Tests for the oBrainfuck interpreter."""

import random
from pathlib import Path

import pytest

import esolangs
from esolangs import ExecutionLimits, Language
from esolangs.exceptions import ExecutionCapError
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    input_weights,
    read_at,
    readings,
    signed_sums,
)
from esolangs.generation.raw_index import place_lookup
from esolangs.languages.obrainfuck import generator
from esolangs.languages.obrainfuck.interpreter import ordinal_brackets, run
from esolangs.languages.obrainfuck.tests import obrainfuck_model as model
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model


def _out(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


def test_kth_opener_pairs_with_kth_closer() -> None:
    # Nested pairing would skip both prints at a zero cell; ordinal pairing
    # jumps from the first ``[`` to the first ``]`` and runs on.
    assert ordinal_brackets(",[.[-].]") == {1: 5, 5: 1, 3: 7, 7: 3}
    assert _out(",[.[-].]", "\0") == "\0"
    # Nonzero: ``]``1 returns to the first print, counting the cell down.
    assert _out(",[.[-].]", "\3") == "\3\2\1\0"
    # The page: "][ is a valid program that falls into an infinite loop".
    with pytest.raises(ExecutionCapError):
        Language("oBrainfuck").run(
            "][", limits=ExecutionLimits(max_steps=1000)
        ).unwrap()
    for code, position in (("[[]", 1), ("[]]", 2), ("]", 0)):
        with pytest.raises(ValueError, match=f"at position {position}"):
            ordinal_brackets(code)
    with pytest.raises(EOFError):
        _out(",")


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 8, 9, 10])
def test_every_program_answers_under_ordinal_pairing(n: int) -> None:
    """Every program raced, ignored inputs at either end or inside included."""
    size = 1 << n
    for ignored in [(), (0,), (n - 1,), (n // 2,)]:
        mask = sum(1 << (n - 1 - i) for i in ignored)
        draws = random.Random(n).choices("01", k=size)
        table = "".join(draws[row & ~mask] for row in range(size))
        programs = []
        for used in readings(table, n):
            rows = read_at(table, used, n)
            programs.append(place_lookup(rows, used, n))
            programs += [
                generator._weighted(summed)
                for summed in signed_sums(input_weights(table, n, essential=used))
                if len(summed.outputs) < 256
            ]
            if len(used) > 1:
                programs.append(generator._grouped(rows, used, n))
        if found := machine(table):
            programs.append(generator._walk(found, n))
        rows = range(size) if n < 5 else (0, 1, size // 3, size - 2, size - 1)
        for program in programs:
            for row in rows:
                assert _out(program, f"{row:0{n}b}") == table[row], program


def test_few_states_are_walked_in_one_loop() -> None:
    """Two adjacent ones at n=12."""
    table = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert len(esolangs.generate("oBrainfuck", table).source) == 165


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-25) agrees on random, mutated and generated programs."""
    examples = [
        "][",
        ",[.[-].]",
        (Path(__file__).parents[1] / "obrainfuck.txt").read_text(),
    ]
    corpus = [*model.programs(163644, 1500, examples), *generated("oBrainfuck", 1, 60)]
    # Control: a copy whose `[` jumps past its `]` instead of to its test.
    broken = broken_copy(
        model,
        "pc = match[pc]  # goto Rk: land on the ']' check",
        "pc = match[pc] + 1",
    )
    kinds = match_model("oBrainfuck", model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"], kinds["eof"]) > 10
    assert kinds["caught"] > 100
