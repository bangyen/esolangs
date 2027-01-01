"""Tests for the | (Vertical bar) interpreter."""

import random

import pytest

from esolangs.languages.vertical_bar.interpreter import _Machine, run
from esolangs.languages.vertical_bar.tests.vertical_bar_model import (
    first_print,
    state_after,
)
from esolangs.runtime.io import ScriptedIO


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def _walk(code: str, steps: int) -> list[tuple[tuple[int, int], list[int]]]:
    machine = _Machine(code, ScriptedIO())
    seen = []
    for _ in range(steps):
        seen.append((machine.ip, machine.memory))
        machine.step()
    return seen


@pytest.mark.parametrize(
    ("code", "out"),
    [
        # The top-right cell runs first, forever on a one-cell grid.
        ("1", "Tape: [1]\nCounter: 0 0\nDirection: right"),
        # An unwritten cell reads 0, so the ``?`` never turns.
        ("?", "Tape: [0]\nCounter: 0 0\nDirection: right"),
        # Passing ``?`` on a 0, writing 1, then four turns round a square.
        ("?1?\n?1?", "Tape: [1]\nCounter: 0 2\nDirection: right"),
        # The pointer moves within the cycle; the print is at its entry, the
        # first configuration a later one repeats.
        (">1<<1>", "Tape: [1] 0 1\nCounter: 0 5\nDirection: right"),
    ],
)
def test_programs_print_the_tape_at_a_repeat(code: str, out: str) -> None:
    assert _out(code) == out


def test_the_counter_starts_top_right_and_wraps_rows() -> None:
    assert [ip for ip, _ in _walk("0>\n00", 3)] == [(0, 1), (0, 0), (0, 1)]


def test_a_turn_moves_in_the_new_heading_on_the_same_step() -> None:
    # (0,1) passes on 0, (0,0) writes 1, (0,1) turns down to (1,1).
    assert _walk("1?\n00", 4) == [
        ((0, 1), [0]),
        ((0, 0), [0]),
        ((0, 1), [1]),
        ((1, 1), [1]),
    ]


def test_turns_go_clockwise_and_wrap_both_axes() -> None:
    # Right to down at (0,0), left at (1,0) wrapping to (1,1), up wrapping
    # from (0,1) to (1,1), then right.
    assert [ip for ip, _ in _walk("?1\n??", 7)] == [
        (0, 1),
        (0, 0),
        (1, 0),
        (1, 1),
        (0, 1),
        (1, 1),
        (1, 0),
    ]


def test_a_final_newline_adds_no_row() -> None:
    assert _Machine("1\n", ScriptedIO()).grid.rows == ("1",)


@pytest.mark.parametrize("code", ["", "\n", "x", "1\t0", "|", "1 0", "10\n1", " "])
def test_malformed_source_raises(code: str) -> None:
    with pytest.raises(ValueError, match=r"grid|instruction|cells"):
        run(code, ScriptedIO())


def _ours(code: str, steps: int) -> tuple[int, tuple[int, ...]]:
    """Return the steps run before ``steps`` or the halt, and the state."""
    machine = _Machine(code, ScriptedIO())
    ran = 0
    while ran < steps and not machine.halted:
        machine.step()
        ran += 1
    (first, cells), pointer, (y, x, heading) = machine.workspace_snapshot().parts
    ones = tuple(first + i for i, cell in enumerate(cells) if cell)
    return ran, (y, x, heading, pointer, ones)


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    rng = random.Random(1221)
    caught = 0
    for _ in range(600):
        width = rng.randint(1, 8)
        rows = [
            "".join(rng.choices("><10?", [3, 3, 3, 3, 4], k=width))
            for _ in range(rng.randint(1, 5))
        ]
        code = "\n".join(rows)
        if not code.strip("\n"):
            continue
        for steps in (7, 60, 300):
            ran, state = _ours(code, steps)
            assert state == state_after(code, ran), (code, steps)
        printed = first_print(code, 120)
        if printed is not None:
            assert _out(code) == printed, code
        # The control never turns.
        caught += state_after(code.replace("?", "!"), 60) != state_after(code, 60)
    assert caught > 50


def test_a_run_stops_where_stepping_does() -> None:
    """``run`` keeps only some configurations, then steps back to the first repeat."""
    rng = random.Random(1847)
    entered = 0
    for _ in range(400):
        width = rng.randint(1, 8)
        rows = [
            "".join(rng.choices("><10?", [3, 3, 3, 3, 4], k=width))
            for _ in range(rng.randint(1, 5))
        ]
        stepped = _Machine("\n".join(rows), ScriptedIO())
        for _ in range(500):
            if stepped.halted:
                break
            stepped.step()
        else:
            continue
        ran = _Machine("\n".join(rows), ScriptedIO())
        ran.finish()
        assert (ran._state, ran.io.getvalue()) == (
            stepped._state,
            stepped.io.getvalue(),
        ), rows
        # The control: the first repeat off a ``?``, which the run steps back to.
        y, x = stepped.ip
        entered += stepped.grid.rows[y][x] != "?"
    assert entered > 50


def test_a_long_tape_steps_instead(monkeypatch: pytest.MonkeyPatch) -> None:
    """Past the cells its keys may hold, the run steps, to the same print."""
    from esolangs.languages.vertical_bar import interpreter

    code = ">" * 60 + "1" + "<" * 60 + "?"
    printed = _out(code)
    monkeypatch.setattr(interpreter, "_FAST_CELLS", 40)
    assert interpreter._first_repeat(interpreter._parse(code)) is None
    assert _out(code) == printed == "Tape: [1]\nCounter: 0 61\nDirection: right"
