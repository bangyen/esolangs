"""im a queue generator tests."""

import random

import pytest

import esolangs
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.languages.im_a_queue import generator
from esolangs.languages.im_a_queue.descriptor import PAIR
from esolangs.languages.im_a_queue.interpreter import _Machine, run
from esolangs.languages.im_a_queue.tests.formulas import workspace_terms
from esolangs.runtime.io import ScriptedIO
from tests.support.evaluation import _evaluate
from tests.support.witness_tables import row_bits


def _run(table: str, row: int) -> tuple[str, int, int]:
    """Return the answer, the steps and the longest queue."""
    n = len(table).bit_length() - 1
    io = ScriptedIO()
    source = fill_runs(
        generator.im_a_queue(table), TEMPLATE_CHAR, [PAIR] * n, row_bits(row, n)
    )
    machine = _Machine(source, io)
    steps = peak = 0
    while not machine.halted:
        # The page leaves 0x on an empty queue open; no program gets there.
        assert machine.data or machine.program[machine.position][0] != "0"
        machine.step()
        steps, peak = steps + 1, max(peak, len(machine.data))
    # The halt is in the first pass, so no input is enqueued twice.
    assert steps <= len(machine.program)
    return io.getvalue(), steps, peak


def test_every_small_table_is_right_on_every_row() -> None:
    for n in (1, 2, 3):
        for code in range(1 << (1 << n)):
            table = f"{code:0{1 << n}b}"
            for row in range(1 << n):
                assert _run(table, row)[0] == table[row], (table, row)


def _bounded(table: str, rows) -> None:
    terms = workspace_terms(len(table).bit_length() - 1, "")
    runs = [(row, *_run(table, row)) for row in rows]
    assert [answer for _, answer, _, _ in runs] == [table[row] for row in rows]
    assert len(generator.im_a_queue(table)) <= terms["S"]
    assert 2 * max(steps for *_, steps, _ in runs) <= terms["S"] + terms["D"]
    assert max(peak for *_, peak in runs) <= terms["Q"]


@pytest.mark.medium
@pytest.mark.parametrize("n", [4, 5, 7, 9, 10])
def test_dense_and_sparse_tables_are_right_within_the_bounds(n: int) -> None:
    rng = random.Random(n)
    size = 1 << n
    rows = range(size) if n < 8 else [0, 1, size - 1, *rng.sample(range(size), 40)]
    for zeros in (1, 4, 20):
        _bounded("".join(rng.choices("01", [zeros, 1], k=size)), rows)
    for width in (2, 4, 8):
        # Words one entry long at some split, so that split is cheap.
        _bounded(("1" + "0" * (width - 1)) * (size // width - 1) + "1" * width, rows)


@pytest.mark.parametrize("n", [3, 4, 6])
def test_every_split_is_right(n: int) -> None:
    """Both ways of realigning, with words cut by none, one or more."""
    rng = random.Random(n)
    used = tuple(range(n))
    for zeros in (1, 2, 12):
        table = "".join(rng.choices("01", [zeros, 1], k=(1 << n) - 1)) + "1"
        sizes = {}
        for high in range(n):
            for ones in (False, True):
                body = generator._body(table, used, n, high, ones=ones)
                cost = generator._cost(table, high, ones=ones)
                sizes[high, ones] = cost[0] - len(body)
                machine_table = "".join(
                    _answer("".join(f"1{b}" for b in row_bits(row, n)) + body)
                    for row in range(1 << n)
                )
                assert machine_table == table, (high, ones)
        # The cost leaves out what every split has.
        assert len(set(sizes.values())) == 1, sizes


def _answer(source: str) -> str:
    io = ScriptedIO()
    run(source, io)
    return io.getvalue()


def test_the_zeros_bring_the_word_into_place() -> None:
    """The control: with none in the cells, later rows read the wrong entry."""
    table, used = "10110100" * 2, (0, 1, 2, 3)
    body = generator._body(table, used, 4, 2, ones=False)
    source = "10" * 4
    assert _answer(source + body) == table[0] == "1"
    assert _answer(source + body.replace("000000", "", 1)) == "0"


def test_symmetric_tables_count() -> None:
    for n in (2, 5, 8):
        for profile in ("1" * n + "0", "0" * n + "1", "1" + "01" * 8):
            table = "".join(profile[row.bit_count()] for row in range(1 << n))
            for row in {0, 1, (1 << n) - 1, (1 << n) // 3}:
                assert _run(table, row)[0] == table[row]
            assert len(generator.im_a_queue(table)) <= 9 * n + 10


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


@pytest.mark.parametrize("bit", "01")
def test_constants_enqueue_their_answer_last(bit: str) -> None:
    table = bit * 8
    template = esolangs.generate("im a queue", table)
    assert template.source == "1$1$1$1" + bit + ";" * 5
    for options in ({}, {"width": 4}, {"balance": True}):
        program = esolangs.generate("im a queue", table, **options)
        assert _evaluate("im a queue", program, inputs=3) == table
