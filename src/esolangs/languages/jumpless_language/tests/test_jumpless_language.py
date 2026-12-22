"""Tests for the Jumpless Language interpreter, against the page's rules."""

import random

import pytest

import esolangs
from esolangs.exceptions import HaltError
from esolangs.languages.jumpless_language.interpreter import _Machine, run
from esolangs.languages.jumpless_language.tests import jumpless_language_model as model
from esolangs.runtime.io import ScriptedIO


def _out(program: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(program, io)
    return io.getvalue()


def test_set_overwrites_on_absolute_and_adds_on_relative() -> None:
    # "If x is absolute, then set ... Otherwise, add"; a sum keeps the
    # relativeness of its first term, here the absolute cell.
    assert _out("Set *5 *72\nOutput *5\nSet *5 33\nOutput *5\nHalt") == "Hi"
    assert _out("Toggle *1\nSet *1 *65\nOutput *1\nHalt") == "A"


def test_input_echoes_and_output_needs_an_absolute_value() -> None:
    assert _out("Input 0\nOutput 0\nHalt", "A") == "A"
    with pytest.raises(HaltError):
        _out("Toggle *1\nOutput *1\nHalt")


def test_bars_read_through_cells_and_relative_cells_follow_the_pointer() -> None:
    # ||*5 is "the value in the cell with address (value in cell 5)".
    assert _out("Set *1 *2\nSet *2 *66\nOutput |*1\nHalt") == "B"
    assert _out("Set *7 *67\nMove *4\nOutput 3\nHalt") == "C"


def test_copy_rewrites_instructions_at_once() -> None:
    # Instruction 1 copies instruction 4 onto 3; instruction 2 halts first.
    assert _out("Copy +2 +3 1\nHalt\nNone\nSet *0 *67\nOutput *0\nHalt") == ""
    # Copying a later line over the Halt lets the run continue.
    assert _out("Copy +1 +2 1\nHalt\nSet *0 *68\nOutput *0\nHalt") == "D"
    with pytest.raises(HaltError):
        _out("Copy +1 +2 *1\nHalt")


def test_argument_sets_adds_or_writes_a_notation() -> None:
    assert _out("Argument +1 *2 *70\nSet *0 *0\nOutput *0\nHalt") == "F"
    assert _out("Argument +1 *2 5\nSet *0 *60\nOutput *0\nHalt") == "A"
    program = "Argument +1 *2 r|*9\nSet *0 *0\nSet *9 *68\nOutput *0\nHalt"
    assert _out(program) == "\x00"
    with pytest.raises(HaltError):
        _out("Argument +1 *2 5\nSet *0 |*9\nHalt")
    with pytest.raises(HaltError):
        _out("Argument +1 2 5\nSet *0 *1\nHalt")


def test_only_an_executed_instruction_is_checked() -> None:
    assert _out("Halt\nSet 1\nOutput r5") == ""
    with pytest.raises(HaltError):
        _out("Set 1")
    with pytest.raises(ValueError, match="not a Jumpless Language instruction"):
        _out("Bogus")


def test_running_past_the_last_instruction_repeats_its_state() -> None:
    machine = _Machine("Set *0 *1", ScriptedIO(""))
    machine.step()
    before = machine.snapshot()
    machine.step()
    assert machine.snapshot() == before


def _value(rng: random.Random) -> str:
    bars = rng.choices(["", "|", "||"], [6, 3, 1])[0]
    number = rng.randint(-3, 6)
    sign = rng.choice(["", "+"]) if number >= 0 else ""
    raw = "r" if rng.random() < 0.05 else ""
    return f"{raw}{bars}{rng.choice(['', '*'])}{sign}{number}"


_WEIGHTED = (
    ("Set", 2, 6),
    ("Output", 1, 2),
    ("Input", 1, 1.5),
    ("Toggle", 1, 2),
    ("Move", 1, 1.5),
    ("Copy", 3, 1.5),
    ("Argument", 3, 1.5),
    ("None", 0, 0.7),
    ("Halt", 0, 1),
)


def _program(rng: random.Random) -> str:
    lines = []
    for _ in range(rng.randint(0, 9)):
        name, count, _ = rng.choices(_WEIGHTED, [w for *_, w in _WEIGHTED])[0]
        args = [_value(rng) for _ in range(count)]
        if name == "Set" and rng.random() < 0.5:
            args[1] = f"*{rng.randint(32, 90)}"
        if name == "Copy" and rng.random() < 0.7:
            args[2] = str(rng.randint(0, 3))
        if name == "Argument" and rng.random() < 0.7:
            args[1] = f"*{rng.randint(1, 3)}"
        if rng.random() < 0.03:
            args = args[:-1] or ["1"]
        lines.append(" ".join([name, *args]) if rng.random() > 0.08 else "")
    return "\n".join(lines)


def _ours(source: str, stdin: str, cap: int) -> tuple[str, str]:
    io = ScriptedIO(stdin)
    try:
        machine = _Machine(source, io)
        for _ in range(cap):
            if machine.halted:
                break
            machine.step()
    except EOFError:
        return "eof", io.getvalue()
    except (HaltError, ValueError):
        return "err", io.getvalue()
    return ("ok" if machine.halted else "cap"), io.getvalue()


def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-22) agrees on 600 random and generated programs.

    A cap past the last instruction is a hang to both; the model stops there.
    """
    rng = random.Random(7)
    for _ in range(600):
        if rng.random() < 0.8:
            source = _program(rng)
        else:
            n = rng.randint(1, 3)
            table = "".join(rng.choice("01") for _ in range(1 << n))
            source = esolangs.generate("Jumpless Language", table).source
        stdin = "".join(rng.choice("01A\n") for _ in range(rng.randint(0, 4)))
        assert _ours(source, stdin, 300) == model.run(source, stdin, 300), source
