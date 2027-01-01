"""Every generated S*bleq program answers under every reading the page leaves open."""

import random

import pytest

import esolangs
from esolangs import ExecutionLimits
from tests.support.witness_tables import witnesses

from .readings import READINGS, reading

LANGUAGE = esolangs.Language("S*bleq")
LIMITS = ExecutionLimits(max_steps=20_000)


def _output(program: str, stdin: str, name: str) -> str | None:
    """The run's output under reading ``name``, or None where it fails."""
    with reading(name):
        try:
            return LANGUAGE.run(program, stdin=stdin, limits=LIMITS).unwrap().output
        except esolangs.EsolangError:
            return None


def _wrong(tables: list[str], *, balance: bool, rows: int | None = None) -> dict:
    """Count, by reading, the rows a generated program gets wrong."""
    draw = random.Random(31)
    wrong = dict.fromkeys(READINGS, 0)
    for table in tables:
        n = len(table).bit_length() - 1
        program = str(LANGUAGE.generate(table, balance=balance).source)
        picked = range(len(table))
        if rows is not None and len(table) > rows:
            picked = draw.sample(picked, rows)
        for row in picked:
            for name in READINGS:
                if _output(program, f"{row:0{n}b}", name) != table[row]:
                    wrong[name] += 1
    return wrong


def _sampled(arities: tuple[int, ...], count: int, seed: int) -> list[str]:
    draw = random.Random(seed)
    return [
        "".join(draw.choice("01") for _ in range(1 << n))
        for n in arities
        for _ in range(count)
    ]


@pytest.mark.parametrize("balance", [False, True])
def test_witness_programs_answer_under_every_reading(*, balance: bool) -> None:
    """Each witness through n = 3, every row; n = 6 and 8, eight rows a table."""
    tables = [table for n in range(1, 4) for table in witnesses(n)]
    assert _wrong(tables, balance=balance) == dict.fromkeys(READINGS, 0)
    larger = witnesses(6) + _sampled((8,), 2, 8)
    assert _wrong(larger, balance=balance, rows=8) == dict.fromkeys(READINGS, 0)


@pytest.mark.slow
@pytest.mark.parametrize("balance", [False, True])
def test_every_table_to_n3_answers_under_every_reading(*, balance: bool) -> None:
    """The audit's run: every table to n = 3, six random at n = 4 to 6, two at 10."""
    tables = [f"{v:0{1 << n}b}" for n in (1, 2, 3) for v in range(1 << (1 << n))]
    tables += _sampled((4, 5, 6), 6, 5) + witnesses(4) + witnesses(5)
    assert _wrong(tables, balance=balance) == dict.fromkeys(READINGS, 0)
    large = _sampled((10,), 2, 10)
    assert _wrong(large, balance=balance, rows=24) == dict.fromkeys(READINGS, 0)


#: A program each reading breaks, answering "1" as shipped: a ``-3`` whose
#: jump goes back to the print, a store to ``-2``, a run off the end.
CONTROLS = {
    "print_jumps": ("-3 7 6 3 3 8 0 49 -1", ""),
    "print_subtracts": ("-3 7 6 3 3 8 0 49 -1", ""),
    "input_store_raises": ("-2 9 0 -3 10 3 9 9 3 0 49", "0"),
    "end_runs_on": ("-3 3 0 49", ""),
}


@pytest.mark.parametrize("name", sorted(CONTROLS))
def test_each_reading_changes_a_program_that_leans_on_it(name: str) -> None:
    program, stdin = CONTROLS[name]
    assert _output(program, stdin, "shipped") == "1"
    assert _output(program, stdin, name) != "1"
