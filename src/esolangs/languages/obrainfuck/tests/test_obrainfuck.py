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
from esolangs.languages.obrainfuck import generator
from esolangs.languages.obrainfuck.interpreter import ordinal_brackets, run
from esolangs.languages.obrainfuck.tests import obrainfuck_model as model
from esolangs.runtime.io import ScriptedIO
from scripts import plain_audit
from tests.interpreters.oracle_support import broken_copy, generated, match_model
from tests.support.comments import COMMENT_IDS, COMMENTS, assert_comment_takes_no_step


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
@pytest.mark.parametrize(
    "n", [1, 2, 3, 4, 5, *(pytest.param(n, marks=pytest.mark.slow) for n in (8, 9)), 10]
)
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
            programs.append(generator.place_lookup(rows, used, n))
            for summed in signed_sums(input_weights(table, n, essential=used)):
                if len(summed.outputs) < 256:
                    programs += [generator._weighted(summed), generator._horner(summed)]
                    for each in (summed, generator._negated(summed)):
                        if (landed := generator._landed(each)) is not None:
                            programs.append(landed)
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
    assert len(esolangs.generate("oBrainfuck", table).source) == 160


def test_halving_weights_are_one_chain(monkeypatch) -> None:
    """Greater at n=12: the halving weights of each half read as Horner chains."""
    table = plain_audit.benchmark(12)["greater"]
    assert len(generator.obrainfuck(table)) == 355
    monkeypatch.setattr(generator, "_horner", lambda _: "~" * 10**4)
    assert len(generator.obrainfuck(table)) == 428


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


def _added(form: str, value: int, gap: int) -> tuple[int, int]:
    """Run ``form`` on a cell holding ``value``; return the cell and its helper."""
    out = _out(f"{'+' * value}{form}.{'>' * gap}.")
    return ord(out[0]), ord(out[1])


@pytest.mark.parametrize("gap", [1, 2, 3])
def test_every_raced_add_adds(gap: int) -> None:
    """The wrap form :func:`generator.add` races, at every amount, run directly.

    The race test leaves ``add`` here, as it does the shared one's
    (``tests/generators/test_raw_index.py``).
    """
    for amount in range(-128, 128):
        for form in generator._wrap_forms(amount, gap):
            for value in (0, 127, 128, 255):
                assert _added(form, value, gap) == ((value + amount) % 256, 0), form


@pytest.mark.medium
def test_every_wrap_helper_reaches_zero() -> None:
    """Every helper and step of the fixed list, a pass adding one or taking one."""
    for start in generator._UNITS:
        for step in generator._UNITS:
            if start and step and generator._passes(start, step) is not None:
                for each in (-1, 1):
                    form = generator._wrap_form(5, 1, start, step, each)
                    assert _added(form, 0, 1) == (5, 0), form


@pytest.mark.parametrize("comment", COMMENTS, ids=COMMENT_IDS)
def test_a_comment_takes_no_step(comment: str) -> None:
    assert_comment_takes_no_step("oBrainfuck", "~+~+[~>+<-]~>.~", comment)
