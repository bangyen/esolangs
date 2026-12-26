"""Tests for the IRC trench interpreter, one per command and decision."""

import pytest

from esolangs.exceptions import ArgumentError, HaltError
from esolangs.languages.irc_trench.interpreter import run
from esolangs.languages.irc_trench.tests import irc_trench_model as model
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model


def _out(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


def test_commands(subtests: pytest.Subtests) -> None:
    for code, stdin, out in [
        # Pushes, an empty pop's 0, and leaving the row's end halting.
        ("1~0~", "", "10"),
        ("~", "", "0"),
        # ``?`` reads a 0/1 character, and pushes 0 at EOF.
        ("??~~", "1", "01"),
        # ``#`` skips the next cell on a popped 0 only.
        ("0#1~", "", "0"),
        ("1#1~", "", "1"),
        # ``@`` always skips on layer 0.
        ("@1~", "", "0"),
        # ``,`` skips once layer 1 runs; ``.`` skips while it is halted.
        (",1~", "", "1"),
        (",,1~", "", "0"),
        (".1~", "", "0"),
        (",.1~", "", "1"),
        # ``^`` moves layer 1 only while it runs; ``!`` pushes its cell.
        ("10,^!~", "", "0"),
        ("10^,!~", "", "1"),
        # `````` turns layer 0; ``_`` halts the run.
        ("`\n1\n~", "", "1"),
        ("_1~", "", ""),
        # Other characters do nothing, and ragged lines pad with spaces.
        ("x1~", "", "1"),
        ("`\n\n1\n~", "", "1"),
    ]:
        with subtests.test(code=code, stdin=stdin, out=out):
            assert _out(code, stdin) == out


def test_bang_runs_the_cell_as_the_upper_layer() -> None:
    # Layer 1 turns down at (0, 1) and steps onto the 1 below it.  Were the
    # turn layer 0's, layer 0 would walk down into padding and print nothing.
    assert _out("@`,^!^!~\n 1") == "1"


def test_bang_chains_one_layer_per_hop() -> None:
    # Layer 1 sits on the ``!`` at column 2, so layer 2's cell 0 runs.
    assert _out("1@!,^^!~~") == "11"


def test_an_upper_pointer_leaving_the_grid_halts() -> None:
    assert _out("@`,^!^1~") == ""


def test_a_skip_above_layer_0_raises() -> None:
    with pytest.raises(HaltError, match="layer 1"):
        _out("@.,^!")


def test_input_other_than_a_bit_raises() -> None:
    with pytest.raises(ArgumentError):
        _out("?", "2")


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-19) agrees on random, mutated and generated programs."""
    name = (
        "Would you rather read IRC logs while dying in a trench"
        " or die in a trench while reading IRC logs?"
    )
    # The page has no examples: these are this file's and irc-trench.txt.
    examples = ["001?#,^.0?#,^,0!~", "@`,^!^!~\n 1", "1@!,^^!~~", "10^,!~", "`\n\n1\n~"]
    corpus = [*model.programs(207309, 1500, examples), *generated(name, 1, 60)]
    # Control: a copy whose ` turns counter-clockwise.
    broken = broken_copy(model, "(s[2] + 1) % 4", "(s[2] + 3) % 4")
    kinds = match_model(name, model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 50
    assert kinds["caught"] > 100
