"""Tests for the 1-866-025-4037 interpreter."""

import pytest

from esolangs import ExecutionLimits, Language
from esolangs.languages.one_866_025_4037.interpreter import _Machine, run
from esolangs.languages.one_866_025_4037.tests import one_866_025_4037_model as model
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model
from tests.support.vm_support import assert_rejected_input_retry

TRUTH_MACHINE = (
    "``?``````rrrq````rrr`````rrrq`o`kkr````rrr`````rrrq`o`kkr```rrrk"
    "`````rrrq```rrr`````rrrq`o`kkr```rrrq10"
)
LIMITS = ExecutionLimits(max_steps=2000)


def test_the_truth_machine_prints_1_forever_on_input_1() -> None:
    outcome = Language("1-866-025-4037").run(TRUTH_MACHINE, stdin="1", limits=LIMITS)
    printed = outcome.observation.output
    assert len(printed) > 20
    assert set(printed) == {"1"}


def test_a_bare_bit_head_prints_before_halting() -> None:
    """The truth machine's 0 branch is a bare ``0``, with no argument."""
    io = ScriptedIO("0")
    run(TRUTH_MACHINE, io)
    assert io.getvalue() == "0"
    io = ScriptedIO()
    run("1", io)
    assert io.getvalue() == "1"


def test_the_infinite_loop_prints_nothing_and_keeps_running() -> None:
    outcome = Language("1-866-025-4037").run("``o`kk`o`kk", limits=LIMITS)
    assert outcome.error is not None
    assert outcome.observation.output == ""


def test_w_reads_a_bit_and_continues_with_its_argument() -> None:
    """The page's W applied to ``?`` and X is ``??XX``: X on either bit."""
    w = "``r``qr`o`kkr"
    for stdin in "01":
        io = ScriptedIO(stdin)
        run(f"``{w}?`1`kk", io)
        assert io.getvalue() == "1"
    machine = _Machine(f"``{w}?`1`kk", ScriptedIO("1"))
    while machine.stack[0] != "?":
        machine.step()
    assert machine.stack[1:] == [("1", ("k", "k"))] * 2


def test_only_the_head_is_rewritten() -> None:
    machine = _Machine("`k``o`kk`o`kk", ScriptedIO())
    machine.step()
    assert machine.halted


@pytest.mark.medium
def test_rejected_input_stays_with_the_failed_step() -> None:
    assert_rejected_input_retry(
        "1-866-025-4037",
        "``?`1`kk`0`kk",
        "20",
        "0",
        "0",
        position=1,
        reads=1,
        rejected="2",
    )


def test_whitespace_is_ignored_and_parse_errors_are_named() -> None:
    io = ScriptedIO()
    run(" ` 1\n`k k ", io)
    assert io.getvalue() == "1"
    with pytest.raises(ValueError, match="at least one combinator"):
        run(" \n", ScriptedIO())
    with pytest.raises(ValueError, match="missing a term"):
        run("``kk", ScriptedIO())
    with pytest.raises(ValueError, match="left over"):
        run("`kkk", ScriptedIO())


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-03) agrees on random, mutated and generated programs."""
    examples = [
        "``o`kk`o`kk",
        TRUTH_MACHINE,
        "``rrr",
        "`kk",
        "`o`kk",
        "``r``qr`o`kkr",
        "````r``qr`o`kkr?`1`kk",
    ]
    corpus = [
        *model.programs(205496, 1500, examples),
        *generated("1-866-025-4037", 1, 60),
    ]
    # Control: a copy whose `?` reads 1 as 0.
    broken = broken_copy(
        model,
        'res = args[0] if b == "1" else args[1]',
        'res = args[1] if b == "1" else args[0]',
    )
    kinds = match_model("1-866-025-4037", model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 10
    assert kinds["caught"] > 100
