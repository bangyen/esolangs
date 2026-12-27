"""Tests for the cheeseburger interpreter, against the page's rules."""

import random

import pytest

import esolangs
from esolangs.languages.cheeseburger.interpreter import _Machine, run
from esolangs.languages.cheeseburger.tests import cheeseburger_model as model
from esolangs.runtime.io import ScriptedIO

#: The page's XKCD Random Number.
_PAGE = "+0\n" * 52 + "~1 -1\n~-1 -1"


def _out(program: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(program, io)
    return io.getvalue()


def test_a_copy_goes_through_both_cells() -> None:
    # **b = **a: cell 1 names cell 1 and cell 2 names cell 2, so 1 is copied to
    # cell 2, which then names cell 1.
    assert _out("+1\n+2\n+2\n~1 2\n+1\n~2 -1\n~-1 -1") == "\x02"


def test_a_read_lands_where_the_cell_names() -> None:
    assert _out("+3\n~-1 3\n~3 -1\n~-7 -9", "A") == "A"
    with pytest.raises(EOFError):
        _out("~-1 0")


def test_output_wraps_and_the_program_starts_again() -> None:
    assert _out("+0\n" * (256 + 65) + "~1 -1\n~-1 -1") == "A"
    machine = _Machine("+5", ScriptedIO(""))
    for _ in range(3):
        machine.step()
    assert machine.memory == {5: 3}


def test_a_program_of_no_instructions_halts_at_once() -> None:
    assert _Machine("\n\n", ScriptedIO("")).halted


@pytest.mark.parametrize("line", ["+-1", "+", "~1", "~1 2 3", "1", "~a b", "+1 2"])
def test_other_lines_are_refused(line: str) -> None:
    with pytest.raises(ValueError, match="not a cheeseburger instruction"):
        _out(line)


def _program(rng: random.Random) -> str:
    lines = []
    for _ in range(rng.randint(1, 14)):
        if rng.random() < 0.6:
            lines.append(f"+{rng.randint(0, 4)}")
        else:
            a, b = (rng.choice((-1, 0, 1, 2, 3, 4)) for _ in range(2))
            lines.append(f"~{a} {b}" if rng.random() > 0.02 else f"~{a}")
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
    except ValueError:
        return "err", io.getvalue()
    return ("ok" if machine.halted else "cap"), io.getvalue()


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model agrees on the page's, random and generated programs."""
    rng = random.Random(7)
    assert _ours(_PAGE, "", 99) == model.run(_PAGE, "", 99) == ("ok", "4")
    seen = set()
    for _ in range(800):
        if rng.random() < 0.9:
            source = _program(rng)
        else:
            table = "".join(rng.choice("01") for _ in range(1 << rng.randint(1, 5)))
            source = esolangs.generate("cheeseburger", table).source
        stdin = "".join(rng.choice("\x00\x01\x0201") for _ in range(rng.randint(0, 6)))
        result = _ours(source, stdin, 900)
        assert result == model.run(source, stdin, 900), source
        seen.add(result[0])
    assert seen == {"ok", "cap", "eof", "err"}
