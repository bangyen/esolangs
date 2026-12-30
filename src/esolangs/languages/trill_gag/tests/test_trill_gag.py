"""Tests for the Trill Gag interpreter and generator."""

import random

import pytest

from esolangs.exceptions import ProgramError
from esolangs.languages.trill_gag import generator
from esolangs.languages.trill_gag.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def _walk(code: str, steps: int) -> list[tuple[int, list[int]]]:
    machine = _Machine(code, ScriptedIO())
    seen = []
    for _ in range(steps):
        seen.append((machine.ip, machine.memory))
        machine.step()
    return seen


def test_a_nonzero_front_appends_and_moves_two_a_zero_is_deleted() -> None:
    # 2 at ip 0: decremented, 7 appended, ip 2; then 1: 9 appended, ip 4;
    # then the 0 is deleted, ip 5; then 0 deleted, ip 6.
    assert _walk("2 0 | 7 8 9 8 6 5 4 0", 5) == [
        (0, [2, 0]),
        (2, [1, 0, 7]),
        (4, [0, 0, 7, 9]),
        (5, [0, 7, 9]),
        (6, [7, 9]),
    ]


@pytest.mark.parametrize(
    ("code", "out"),
    [
        # [1] on 1s repeats every lap.
        ("1 | 1 1 1", "Queue: 1\nPointer: 0"),
        ("1 1 | 1 1 1", "Queue: 1 1\nPointer: 0"),
        # The generator's two answer cycles, read at a lap boundary.
        ("0 0 0 0 4 | 0 0 0 0 0 0 0 0 0 0 4 0", "Queue: 0 0 0 0 4\nPointer: 0"),
        ("1 0 0 0 4 | 0 0 0 0 0 0 0 0 0 0 4 0", "Queue: 1 0 0 0 4\nPointer: 0"),
    ],
)
def test_runs_print_the_queue_at_a_repeated_lap(code: str, out: str) -> None:
    assert _out(code) == out


@pytest.mark.parametrize("code", ["1 1 1", "1 | 1 | 1", "1 | ", "x | 1", "1 | -1"])
def test_malformed_programs(code: str) -> None:
    with pytest.raises(ValueError, match=r"Trill Gag|empty|decimal"):
        run(code, ScriptedIO())


@pytest.mark.parametrize(
    ("code", "message"),
    [("0 | 1 1", "empty queue"), ("0 1 | 1 1", "last value")],
)
def test_the_pages_open_cases_raise(code: str, message: str) -> None:
    with pytest.raises(ProgramError, match=message):
        run(code, ScriptedIO())


def _fill(table: str, row: int) -> str:
    layout = generator._layout(table)
    assert generator.trill_gag(table) == layout.source
    n = len(table).bit_length() - 1
    out, pos = [], 0
    for i, (start, end) in enumerate(layout.spans):
        out += [layout.source[pos:start], "4" if row >> (n - 1 - i) & 1 else "0"]
        pos = end
    return "".join([*out, layout.source[pos:]])


def _majority(n: int) -> str:
    return "".join("01"[2 * row.bit_count() > n] for row in range(1 << n))


def _random(n: int) -> str:
    rng = random.Random(n)
    return "".join(rng.choice("01") for _ in range(1 << n))


@pytest.mark.parametrize(
    "table",
    [
        *map(_random, [1, 2, 3, 5]),
        _majority(5),
        "01101001",
        "0" * 16,
    ],
)
def test_every_row_answers(table: str) -> None:
    for row, answer in enumerate(table):
        assert _out(_fill(table, row)) == f"Queue: {answer} 0 0 0 4\nPointer: 0"


@pytest.mark.parametrize("n", range(1, 13))
def test_the_index_is_a_bijection_onto_the_table(n: int) -> None:
    ranked, _ = generator._indices(n, counted=False)
    assert sorted(ranked) == list(range(1 << n))
    counted, lanes = generator._indices(n, counted=True)
    assert counted == [row.bit_count() for row in range(1 << n)]
    assert lanes == [0] * (n + 1)


def test_the_clean_room_model_agrees_step_by_step() -> None:
    from esolangs.languages.trill_gag.tests.trill_gag_model import programs, trace

    for queue, program in programs(400, 208658):
        machine = _Machine(
            f"{' '.join(map(str, queue))} | {' '.join(map(str, program))}"
        )
        states = [(machine.ip, tuple(machine.memory))]
        kind = "cap"
        try:
            while len(states) <= 60 and not machine.halted:
                machine.step()
                states.append((machine.ip, tuple(machine.memory)))
        except ProgramError as error:
            kind = "err"
            if "last value" in str(error):
                # The model wraps where the interpreter raises.
                ip, front = states[-1][0], states[-1][1][0]
                assert ip == len(program) - 1, (queue, program)
                assert front, (queue, program)
                continue
        # One more step than ran shows the model's own empty-queue error.
        expected_kind, expected = trace(queue, program, len(states) - (kind == "cap"))
        assert states == expected, (queue, program)
        assert kind == expected_kind, (queue, program)


@pytest.mark.parametrize("item", ["1", "2", "3"])
def test_an_input_below_four_breaks_the_lap_readout(item: str) -> None:
    """[setters] closest: an item v needs 3v = 0 mod 12; 1 to 3 step off the queue."""
    template = generator.trill_gag("01")
    assert _out(template.replace("$", "4")) == "Queue: 1 0 0 0 4\nPointer: 0"
    with pytest.raises(ProgramError, match="empty queue"):
        _out(template.replace("$", item))
