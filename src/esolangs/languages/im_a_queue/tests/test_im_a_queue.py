"""Tests for the im a queue interpreter."""

import random

import pytest

from esolangs.languages.im_a_queue.interpreter import _Machine, run
from esolangs.languages.im_a_queue.tests.im_a_queue_model import simulate
from esolangs.runtime.io import ScriptedIO


def _removed(code: str) -> str:
    """Return the bits a halting run removes, in order; nothing is printed."""
    machine = _Machine(code, ScriptedIO())
    removed = ""
    while not machine.halted:
        front = machine.live[:1]
        removes = machine.program[machine.position] == ";"
        machine.step()
        removed += front if removes else ""
    assert machine.io.getvalue() == ""
    return removed


@pytest.mark.parametrize(
    ("code", "out"),
    [
        # ``1x`` enqueues whatever the first bit is; ``;`` removes from the front.
        ("1011;;;", "01"),
        ("1110;;;", "10"),
        # ``0x`` enqueues if the first bit is 1, and leaves that bit.
        ("1100;;;", "10"),
        ("1001;;", "0"),
        # On an empty queue it does nothing.
        ("01;", ""),
        # ``;`` halts once the queue is empty, in whichever pass.
        ("1110;;;;", "10"),
        # No instruction, so no step to run.
        ("", ""),
        (" 1\n1 ;\t; ", "1"),
    ],
)
def test_commands(code: str, out: str) -> None:
    assert _removed(code) == out


def test_the_queue_outlives_a_pass() -> None:
    machine = _Machine("1101;", ScriptedIO())
    for passes in range(1, 4):
        for _ in range(3):
            machine.step()
        assert (machine.live, machine.position) == ("1" * passes, 0)
    assert not machine.halted


@pytest.mark.parametrize("code", ["2", "1", "11;0", "1;", "1,0"])
def test_malformed_source_raises(code: str) -> None:
    with pytest.raises(ValueError, match=r"bit|instruction"):
        run(code, ScriptedIO())


def test_the_position_points_into_the_source() -> None:
    machine = _Machine("1 1\n;;", ScriptedIO())
    seen = []
    while not machine.halted:
        seen.append((machine.ip, machine.memory))
        machine.step()
    assert seen == [(0, []), (4, [1]), (5, [])]
    machine.step()
    assert machine.io.getvalue() == ""


def _ours(code: str, cap: int) -> tuple[str, str]:
    io = ScriptedIO()
    try:
        machine = _Machine(code, io)
    except ValueError:
        return "err", ""
    for _ in range(cap):
        machine.step()
        if machine.halted:
            return "ok", io.getvalue()
    return "cap", machine.live


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    rng = random.Random(1220)
    pieces = ["10", "11", "00", "01", ";", " ", "1", "x"]
    weights = [20, 30, 20, 30, 60, 3, 1, 1]
    kinds, caught = set(), 0
    for _ in range(1500):
        code = "".join(rng.choices(pieces, weights, k=rng.randint(0, 25)))
        expected = simulate(code, 300)
        assert _ours(code, 300) == expected, code
        kinds.add(expected[0])
        # The control enqueues whatever the first bit is.
        caught += simulate(code.replace("01", "11"), 300) != expected
    assert kinds == {"ok", "err", "cap"}
    assert caught > 150
