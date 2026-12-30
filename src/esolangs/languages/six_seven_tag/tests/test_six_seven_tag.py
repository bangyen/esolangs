"""Tests for the 67tag interpreter and generator."""

import itertools

import pytest

from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.languages.six_seven_tag.generator import six_seven_tag
from esolangs.languages.six_seven_tag.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO


def _passes(code: str, k: int) -> list[int]:
    machine = _Machine(code)
    for _ in range(k * machine.commands_per_pass):
        machine.step()
    return machine.memory


def _answer(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def test_enqueue_and_skip() -> None:
    # 2 skips "7 8": one pass enqueues 5 and 9 behind the 1.
    assert _passes("2 1 | 5 / 7 8 9", 1) == [1, 5, 9]
    # A 0 skips nothing.
    assert _passes("0 | / 4", 1) == [4]


def test_a_skip_onto_the_end_ends_the_pass() -> None:
    assert _passes("1 | 1 / 7", 1) == [1]
    assert _passes("1 | 1 / 7", 2) == [1]


def test_run_prints_the_queue_at_a_repeated_boundary() -> None:
    # [1] -> [1]: the fixed point prints.
    assert _answer("1 | 1 / 7") == "Queue: 1\nPointer: 0\nSkip: 0\n"
    # [] stays []: nothing enqueued, nothing printed.
    assert _answer(" | 0 /") == "Queue:\nPointer: 0\nSkip: 0\n"
    # No | is an empty queue; an empty program repeats at once.
    assert _answer("0 /") == "Queue:\nPointer: 0\nSkip: 0\n"
    assert _answer("1 2 |") == "Queue: 1 2\nPointer: 0\nSkip: 0\n"
    assert _answer("") == "Queue:\nPointer: 0\nSkip: 0\n"


def test_a_stop_mid_pass_prints_the_pointer_and_the_skip() -> None:
    # / dequeues the 1 and leaves one instruction to skip at position 1.
    io = ScriptedIO()
    machine = _Machine("1 | / 7 8", io)
    machine.step()
    machine.interrupt()
    machine.step()
    assert io.getvalue() == "Queue:\nPointer: 1\nSkip: 1\n"


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("| /", "empty queue"),
        ("2 | / 1", "past the end"),
        ("1 2 | x", "unknown instruction"),
        ("a | 1", "not a decimal"),
        ("1 | 2 | 3", "one \\|"),
        ("1 | -1", "unknown instruction"),
    ],
)
def test_errors(code: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        run(code, ScriptedIO())


def test_every_table_through_three_inputs() -> None:
    for n in (1, 2, 3):
        for bits in itertools.product("01", repeat=1 << n):
            table = "".join(bits)
            template = six_seven_tag(table)
            for row in range(1 << n):
                inputs = [int(c) for c in f"{row:0{n}b}"]
                code = fill_runs(template, TEMPLATE_CHAR, (("0", "1"),) * n, inputs)
                assert _answer(code) == f"Queue: {table[row]}\nPointer: 0\nSkip: 0\n", (
                    table,
                    row,
                )


def test_the_clean_room_model_agrees_pass_by_pass() -> None:
    from esolangs.languages.six_seven_tag.tests.six_seven_tag_model import (
        passes,
        programs,
    )

    for program, queue in programs(400, 67):
        machine = _Machine(" ".join(map(str, queue)) + "|" + program)
        states: list[list[int]] = []
        kind = "ok"
        try:
            for _ in range(5):
                for _ in range(machine.commands_per_pass):
                    machine.step()
                states.append(machine.memory)
        except ValueError:
            kind = "err"
        assert (kind, states) == passes(program, queue, 5), (program, queue)
