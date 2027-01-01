"""im a queue generator tests."""

import random

import pytest

import esolangs
from esolangs import vm
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.languages.im_a_queue import generator
from esolangs.languages.im_a_queue.descriptor import PAIR
from esolangs.languages.im_a_queue.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.evaluation import _evaluate
from tests.support.witness_tables import row_bits


def _run(table: str, row: int) -> tuple[str, int, int]:
    """Return the answer (0 halts, 1 repeats), the steps and the longest queue."""
    n = len(table).bit_length() - 1
    io = ScriptedIO()
    source = fill_runs(
        generator.im_a_queue(table), TEMPLATE_CHAR, [PAIR] * n, row_bits(row, n)
    )
    machine = _Machine(source, io)
    steps = peak = 0
    while not machine.halted and not (steps and machine.position == 0):
        # The page leaves 0x on an empty queue open; no program gets there.
        assert machine.data or machine.program[machine.position][0] != "0"
        machine.step()
        steps, peak = steps + 1, max(peak, len(machine.data))
    # One pass decides: a halt, or back at the start with the queue empty,
    # the state the run began in.
    assert machine.halted or not machine.data
    assert steps <= len(machine.program)
    assert io.getvalue() == ""
    return "0" if machine.halted else "1", steps, peak


def test_every_small_table_is_right_on_every_row() -> None:
    for n in (1, 2, 3):
        for code in range(1 << (1 << n)):
            table = f"{code:0{1 << n}b}"
            for row in range(1 << n):
                assert _run(table, row)[0] == table[row], (table, row)


def _bounded(table: str, rows) -> None:
    runs = [(row, *_run(table, row)) for row in rows]
    assert [answer for _, answer, _, _ in runs] == [table[row] for row in rows]


@pytest.mark.parametrize(
    "n",
    [
        *(pytest.param(n, marks=pytest.mark.medium) for n in (4, 5, 7, 9)),
        pytest.param(10, marks=pytest.mark.slow),
    ],
)
def test_dense_and_sparse_tables_are_right_within_the_bounds(n: int) -> None:
    rng = random.Random(n)
    size = 1 << n
    rows = range(size) if n < 8 else [0, 1, size - 1, *rng.sample(range(size), 40)]
    for zeros in (1, 4, 20):
        _bounded("".join(rng.choices("01", [zeros, 1], k=size)), rows)
    for width in (2, 4, 8):
        # Words one entry long at some split, so that split is cheap.
        _bounded(("1" + "0" * (width - 1)) * (size // width - 1) + "1" * width, rows)


def _answer(source: str) -> str:
    """Return 0 if ``source`` halts, 1 if it repeats a state."""
    machine = vm.make_vm("im a queue", source)
    return "0" if vm.run_until_halt_or_cycle(machine, limit=10**5) else "1"


def test_the_zeros_bring_the_word_into_place() -> None:
    """The control: with none in the cells, later rows read the wrong entry."""
    table = "10110100" * 2
    body = generator._split(table, [8, 4, 2, 1], 2)
    source = "10" * 4
    assert _answer(source + body) == table[0] == "1"
    assert _answer(source + body.replace("000000", "", 1)) == "0"


def test_symmetric_tables_count() -> None:
    for n in (2, 5, 8):
        for profile in ("1" * n + "0", "0" * n + "1", "1" + "01" * 8):
            table = "".join(profile[row.bit_count()] for row in range(1 << n))
            for row in {0, 1, (1 << n) - 1, (1 << n) // 3}:
                assert _run(table, row)[0] == table[row]
            # Termination: a 0 entry must run dry and a 1 must empty its
            # leftover by 01; units, 7W + 3 for W = n + 1 (2027-01-01).
            assert len(generator.im_a_queue(table)) <= 14 * n + 12


@pytest.mark.parametrize("used", [(0, 2), (1, 3, 4), (0, 2, 3, 5)])
def test_an_ignored_input_costs_three_characters(used: tuple[int, ...]) -> None:
    n, core = 6, "1" + "0" * ((1 << len(used)) - 3) + "10"
    table = "".join(
        core[int("".join(str(row_bits(row, n)[i]) for i in used), 2)]
        for row in range(1 << n)
    )
    for row in range(1 << n):
        assert _run(table, row)[0] == table[row]
    small = len(generator.im_a_queue(core))
    assert len(generator.im_a_queue(table)) == small + 3 * (n - len(used))


def test_a_planted_wrong_row_is_caught() -> None:
    """Positive control: a program for a table with one row flipped."""
    table = format(random.Random(5).getrandbits(64), "064b")
    for row in (0, 21, 63):
        flipped = table[:row] + "10"[int(table[row])] + table[row + 1 :]
        source = fill_runs(
            generator.im_a_queue(flipped), TEMPLATE_CHAR, [PAIR] * 6, row_bits(row, 6)
        )
        assert _answer(source) != table[row]


@pytest.mark.parametrize("bit", "01")
def test_constants_remove_their_inputs(bit: str) -> None:
    table = bit * 8
    template = esolangs.generate("im a queue", table)
    assert template.source == "1$1$1$" + ";" * (3 + (bit == "0"))
    for options in ({}, {"width": 4}, {"balance": True}):
        program = esolangs.generate("im a queue", table, **options)
        assert _evaluate("im a queue", program, inputs=3) == table
