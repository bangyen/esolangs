"""Tests for the 2D-Reverse interpreter: the page's examples and commands."""

from itertools import permutations

import pytest

from esolangs.exceptions import ProgramError
from esolangs.languages.two_d_reverse.descriptor import TEMPLATE_CHAR
from esolangs.languages.two_d_reverse.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO

_SWITCH = "  /+X+\\\n $X \\..@\n  \\.../"
_LEFT = "  /.\\\n $\\1\\@\n  \\./"
# The page's loop with its `*` (the body's placeholder) left empty.
_LOOP = "       /.2..\\\n       =    .\n $2s+s=X....x=2@\n       \\..../"


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def _halted(code: str) -> _Machine:
    machine = _Machine(code, ScriptedIO())
    for _ in range(10_000):
        machine.step()
    assert machine.halted
    return machine


def test_page_switch_turns_zero_into_one() -> None:
    assert _out(_SWITCH) == "1 0\n0 0\n"


def test_page_switch_turns_one_into_zero() -> None:
    # Start one cell west, through a `+` heading east: (1, 0) on arrival.
    assert _out(_SWITCH.replace(" $X", "$+X")) == "0 0\n0 0\n"


def test_page_move_right_and_left() -> None:
    assert _halted("$1@").state[3] == (1, 0)
    assert _halted(_LEFT).state[3] == (-1, 0)


def test_page_loop_halts() -> None:
    machine = _halted(_LOOP)
    assert machine.state[4] == (2, 0)


@pytest.mark.parametrize(
    ("code", "out"),
    [
        ("$+C@", "0 -1\n0 0\n"),  # east: (1, 0) times -i
        ("$\\\n +\n @", "0 -1\n0 0\n"),  # heading south lowers vertical
        ("$+s1+=@", "0 0\n1 0\n"),  # (1, 0) ^= 1 after the swap moved it
        ("$;+;+@", "1 0\n0 0\n"),  # the first + is jumped over
    ],
)
def test_commands(code: str, out: str) -> None:
    assert _out(code) == out


@pytest.mark.parametrize("code", ["$*@", "@", "$$@", ""])
def test_programs_outside_the_commands_are_rejected(code: str) -> None:
    with pytest.raises(ProgramError):
        run(code, ScriptedIO())


@pytest.mark.parametrize("table", ["10110000", "01001111", "10001000"])
def test_workspace_attained_on_each_layout(table: str) -> None:
    """The lookup's W is exact; at n=3 the race ships diagrams instead."""
    from esolangs.generation.projection import essential_inputs
    from esolangs.languages.two_d_reverse.descriptor import PAIR
    from esolangs.languages.two_d_reverse.generator import _lookup, _render
    from esolangs.languages.two_d_reverse.proof_formulas import workspace_terms
    from scripts.benchmark import WrittenState

    template = _render(_lookup(table, 3, essential_inputs(table, 3)))
    peak = 0
    for row, answer in enumerate(table):
        bits = iter(f"{row:03b}")
        source = "".join(
            PAIR[int(next(bits))] if c == "?" else c for c in template.source
        )
        machine = _Machine(source, ScriptedIO())
        written = WrittenState(machine.workspace_snapshot())
        while not machine.halted:
            machine.step()
            written.sample(machine.workspace_snapshot())
        assert machine.io.getvalue().splitlines()[0] == f"{answer} 0"
        peak = max(peak, written.bits)
    assert workspace_terms(3, template.source)["W"] == peak


@pytest.mark.parametrize("commonest", list(permutations(("00", "01", "10", "11"), 2)))
def test_every_choice_of_cheap_pairs_decodes(commonest: tuple[str, str]) -> None:
    """Each two commonest pairs pick their own polarities and lanes."""
    from esolangs.languages.two_d_reverse.generator import _lookup, _render

    rows = ["00", "01", "10", "11", commonest[0], commonest[0], commonest[0]]
    rows = [*rows, commonest[1]]
    table = "".join(row[k] for k in (0, 1) for row in rows)
    template = _render(_lookup(table, 4, [0, 1, 2, 3], paired=True))
    for row in range(16):
        bits = iter(f"{row:04b}")
        code = "".join(
            ("+" if next(bits) == "1" else ".") if ch == TEMPLATE_CHAR else ch
            for ch in str(template.source)
        )
        assert _out(code).startswith(f"{table[row]} 0\n")
