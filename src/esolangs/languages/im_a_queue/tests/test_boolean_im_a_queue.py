"""im a queue generator tests."""

import random

import pytest

import esolangs
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.generation.machine import machine as machine_of
from esolangs.generation.projection import read_at
from esolangs.generation.template import InputSlot
from esolangs.languages.im_a_queue import generator
from esolangs.languages.im_a_queue.descriptor import PAIR
from esolangs.languages.im_a_queue.interpreter import _Machine, run
from esolangs.languages.im_a_queue.walk import looped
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
    runs = [(row, *_run(table, row)) for row in rows]
    assert [answer for _, answer, _, _ in runs] == [table[row] for row in rows]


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


def _walks(layout_source: str, n: int, row: int) -> str | None:
    """Return a walk's answer, or None where it has not halted in time."""
    io = ScriptedIO()
    source = fill_runs(layout_source, TEMPLATE_CHAR, [PAIR] * n, row_bits(row, n))
    machine = _Machine(source, io)
    for _ in range(60_000):
        if machine.halted:
            return io.getvalue()
        # The page leaves 0x on an empty queue open; no walk gets there.
        assert machine.data or machine.program[machine.position][0] != "0"
        machine.step()
    return None


@pytest.mark.medium
def test_walks_answer_and_halt() -> None:
    """Random machines, some whose start no 0 leads to and so has its own cell."""
    rng = random.Random(9)
    own = 0
    for _ in range(40):
        n, states = rng.randint(2, 8), rng.randint(2, 6)
        moves = [[rng.randrange(states) for _ in "01"] for _ in range(states)]
        answers = rng.choices("01", k=states)
        table = ""
        for row in range(1 << n):
            state = 0
            for bit in row_bits(row, n):
                state = moves[state][bit]
            table += answers[state]
        found = machine_of(table)
        if len(set(table)) < 2 or found is None:
            continue
        own += found.start not in found.moves[0]
        source = looped(found, n, InputSlot(1, PAIR)).source
        for row in rng.sample(range(1 << n), 4):
            assert _walks(source, n, row) == table[row], (table, row)
    assert own >= 2


@pytest.mark.medium
def test_two_halves_are_walked_in_step() -> None:
    """Random machines over the halves in step; the control swaps the halves."""
    rng = random.Random(11)
    own = most = caught = 0
    for _ in range(40):
        n, states = rng.choice((2, 4, 6, 8)), rng.randint(2, 6)
        moves = [[rng.randrange(states) for _ in "01"] for _ in range(states)]
        answers = rng.choices("01", k=states)
        table = ""
        for row in range(1 << n):
            state, bits = 0, row_bits(row, n)
            for pair in zip(bits[: n // 2], bits[n // 2 :], strict=True):
                for bit in pair:
                    state = moves[state][bit]
            table += answers[state]
        order = [at for pair in range(n // 2) for at in (pair, n // 2 + pair)]
        found = machine_of(read_at(table, order, n))
        if len(set(table)) < 2 or found is None:
            continue
        own += found.start not in found.moves[0]
        most = max(most, len(found.answers))
        source = looped(found, n, InputSlot(1, PAIR), halves=True).source
        low = (1 << n // 2) - 1
        for row in rng.sample(range(1 << n), 4):
            assert _walks(source, n, row) == table[row], (table, row)
            caught += table[row] != table[(row & low) << n // 2 | row >> n // 2]
    assert own >= 2
    assert most > 9
    assert caught > 10


def test_two_numbers_race_the_walk() -> None:
    below = "".join(str(int(row >> 6 < row & 63)) for row in range(1 << 12))
    program = generator.im_a_queue(below)
    assert len(program) == 1708
    for row in (0, 1, 64, 65, 2047, 2048, 4032, 4095):
        assert _walks(program, 12, row) == below[row]


def test_a_walk_with_a_state_moved_answers_wrong() -> None:
    """The control: the last state cell's marker lands two late."""
    table = "".join(str(int(row & row >> 1 > 0)) for row in range(64))
    found = machine_of(table)
    assert found is not None
    last = len(found.answers) - 1
    zero, one = found.moves
    moves = (zero, (*one[:-1], (last + 1) % len(found.answers)))
    broken = type(found)(moves=moves, answers=found.answers, start=found.start)
    right, wrong = (looped(m, 6, InputSlot(1, PAIR)).source for m in (found, broken))
    assert "".join(str(_walks(right, 6, row)) for row in range(64)) == table
    assert "".join(str(_walks(wrong, 6, row)) for row in range(64)) != table
