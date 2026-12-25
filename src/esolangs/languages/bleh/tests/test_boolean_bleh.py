"""Tests for the Bleh Boolean generator."""

import random

import pytest

import esolangs
from esolangs import run
from esolangs.exceptions import HaltError
from esolangs.generation.machine import machine
from esolangs.languages.bleh.generator import _walk
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_every_row,
    measure_run,
)

#: Nonconstant one- and two-input tables; a diagram's folding bugs show here first.
TABLES = [format(i, f"0{2**n}b") for n in (1, 2) for i in range(1, 2**2**n - 1)]


def test_every_row_prints_its_answer() -> None:
    assert_analysis_complement("Bleh", "decision_layers")
    for table in [*TABLES, "00010111", "01101001", "11101000"]:
        program = esolangs.generate("Bleh", table).source
        assert_every_row("Bleh", table, program=program)


@pytest.mark.medium
def test_constants_read_first_within_bounds_and_keep_a_sentinel() -> None:
    from esolangs.languages.bleh.interpreter import _Machine

    for n in (*range(1, 13), 19, 20, 21):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Bleh", bit * (1 << n), **options).source
                if not options:
                    if n == 8:
                        assert len(program) == 97
                    assert program.count("a::next()") == 1
                    assert program.count("2()") == n
                rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
                for row in rows:
                    stdin = esolangs.encode_inputs(
                        "Bleh", list(map(int, format(row, f"0{n}b")))
                    )
                    io = ReadFirstIO(stdin + "Q", expected=n)
                    machine = _Machine(program, io)
                    steps, _written = measure_run(machine, limit=12 * n + 6)
                    assert machine.halted
                    assert io.getvalue() == bit
                    assert steps == 11 * n + row.bit_count() + 6
                    assert io.reads == n
                    assert not io.past_end
                    assert io.input_char() == ord("Q")
    assert (
        sum(len(esolangs.generate("Bleh", format(v, "08b")).source) for v in range(256))
        == 27336
    )

    from esolangs.languages.bleh.tests.oracle_checks import check_accounting_bleh

    check_accounting_bleh()


def test_skipped_reads_reject_eof() -> None:
    for table, stdin in (("00", ""), ("0011", "0"), ("0101", ""), ("01", "")):
        with pytest.raises(HaltError, match="no branch"):
            run("Bleh", esolangs.generate("Bleh", table).source, stdin=stdin).unwrap()


def test_node_names_avoid_the_entrypoint_and_the_selectors() -> None:
    from esolangs.languages.bleh.generator import _name
    from esolangs.languages.bleh.packed import LETTERS

    index = 0
    for letter in "main":
        index = index * len(LETTERS) + LETTERS.index(letter) + 1
    assert _name(index - 1) == "mai0"
    names = [_name(i) for i in range(5000)]
    assert len(set(names)) == len(names)
    assert not {"o", "s", "u", "z"} & set(names)


def test_few_states_pass_through_one_transition_an_input() -> None:
    """Random machines, some with states or bits that go one way: every row."""
    rng = random.Random(3)
    for _ in range(20):
        n, states = rng.randint(3, 6), rng.randint(2, 6)
        moves = [[rng.randrange(states) for _ in "01"] for _ in range(states)]
        answers, table = rng.choices("01", k=states), ""
        for row in range(1 << n):
            state = 0
            for bit in f"{row:0{n}b}":
                state = moves[state][int(bit)]
            table += answers[state]
        if len(set(table)) > 1:
            found = machine(table)
            assert found is not None
            assert_every_row("Bleh", table, program=_walk(found, n))
