"""Tests for the Backstroke interpreter: the page's examples and rules."""

import pytest

from esolangs.exceptions import ProgramError
from esolangs.languages.backstroke.interpreter import (
    _advance,
    _dump,
    _Image,
    _initial,
    run,
)
from esolangs.languages.backstroke.tests import backstroke_model as model
from esolangs.runtime import persistent
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model

_A = "[1 8 (5) 9 2 3 4 0 6 7]"
_B = "[(7) 0 4 5 6 2 8 9 1 3]"
_C = "[(0) 2 1]"
_D = "[9 8 1 10 6 11 2 4 (3) 7 0 5]"
_E = "[1 (0)]"
_T = "[(0) 1 3 2]"
_F = "[(0)]"


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def _swim(x: str, steps: int) -> str:
    """Run the page's push swimmer from its tested slot for ``steps`` steps."""
    image = _Image(" ".join([_A, x, _C, _D, _E, _A, _B, _B]))
    tape, lo, _, _, halted = _initial(image)
    ahead = sum(not image.nop[i] for i in image.program[2:])
    state = (tape, lo, 1, ahead, halted)
    for _ in range(steps):
        state = _advance(state, image)
    return _dump(state, image).strip()


def _listed(*texts: str, at: int) -> str:
    """The dump of ``texts`` with the pointer on ``texts[at]``."""
    marked = [f"[{t}]" if k == at else t for k, t in enumerate(texts)]
    return "Instructions: " + " ".join(marked)


def test_page_swimmer_steps_past_a_false() -> None:
    # "9 F 1 A 2 C D E A B B 3": four applications; leading nops not printed.
    # The pointer is back on the slot.
    assert _swim(_F, 4) == _listed(_A, _F, _C, _D, _E, _A, _B, _B, at=1)


def test_page_swimmer_pushes_a_true_and_turns() -> None:
    # "9 B 2 C D E B A A 1 T 3": eight applications.
    assert _swim(_T, 8) == _listed(_B, _F, _C, _D, _E, _B, _A, _A, _F, _T, at=1)


def test_page_infinite_loop_keeps_an_instruction_ahead() -> None:
    image = _Image("[1 (0)] [1 (2) 3 0] [1 (2) 3 0]")
    state = _initial(image)
    for _ in range(1000):
        state = _advance(state, image)
    assert not state[4]
    assert state[3] > 0 or not image.nop[persistent.get(state[0], state[2] - state[1])]


def test_an_instruction_moving_itself_carries_the_pointer() -> None:
    # [(2) 0 1] moves itself two left; the pointer follows, so [1 (0)] runs a
    # second time and ends one further right, the pointer on the nop after it.
    assert _out("[1 (0)] [(0) 1] [(2) 0 1]") == (
        _listed("[(2) 0 1]", "[(0) 1]", _F, _E, _F, at=4) + "\n"
    )


def test_halts_at_the_trailing_nops() -> None:
    # The swap puts [1 (0)] next; it steps right onto the last cell and the
    # nops beyond end the run; the pointer's nop is printed.
    assert _out("[(0) 2 1] [(0) 1] [1 (0)]") == (
        _listed(_C, "[(0) 1]", _E, _F, at=3) + "\n"
    )


@pytest.mark.parametrize(
    "code",
    [
        "[0 1]",
        "[(0) (1)]",
        "[(0) 2]",
        "[(0)] x",
        "[(0) 1)]",
        "[1) (0)]",
        "[(1 (0)]",
        "[(0) (1]",
    ],
)
def test_text_outside_the_grammar_is_rejected(code: str) -> None:
    with pytest.raises(ProgramError):
        run(code, ScriptedIO())


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-19) agrees on random, mutated and generated programs."""
    examples = [
        "[1 (0)] [1 (2) 3 0] [1 (2) 3 0]",
        " ".join([_A, _F, _C, _D, _E, _A, _B, _B]),
        " ".join([_A, _T, _C, _D, _E, _A, _B, _B]),
        "[1 (0)] [(0) 1] [(2) 0 1]",
    ]
    corpus = [*model.programs(203257, 1500, examples), *generated("Backstroke", 1, 60)]
    # One parenthesis is no marked element: ours printed these until 2026-12-26.
    corpus += [(code, "") for code in ("[(0) 1)]", "[1) (0)]", "[(1 (0)]", "[(0) (1]")]
    # Control: a copy whose pointer stays put when its instruction moves.
    broken = broken_copy(model, "self.pos = s + p", "self.pos = s + k")
    kinds = match_model("Backstroke", model.run, corpus, 1500, control=broken)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 50
    assert kinds["caught"] > 500
