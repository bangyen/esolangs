"""Tests for the kxgxyo interpreter."""

import pytest

import esolangs
from esolangs.debugger import make_debugger
from esolangs.exceptions import HaltError
from esolangs.languages.kxgxyo.interpreter import _execute, _Machine
from esolangs.runtime._lifecycle import Completion
from esolangs.runtime.io import ScriptedIO


def _run(code: str, stdin: str = "") -> tuple[str, Completion]:
    io = ScriptedIO(stdin)
    report = _execute(code, io)
    return io.getvalue(), report.kind


def _stack_after(code: str, steps: int, stdin: str = "") -> list[int]:
    machine = _Machine(code, ScriptedIO(stdin))
    for _ in range(steps):
        machine.step()
    return machine.stack


def test_page_stack_example_sums_to_twelve() -> None:
    """The page: ``k 5 k 7 x`` results in ``[12]``."""
    assert _stack_after("k 5\nk 7\nx", 3) == [12]


def test_page_loop_example_keeps_adding_to_the_peeked_top() -> None:
    """The page's ``k 3 z k 1 x r`` never terminates: ``z`` leaves the 3."""
    machine = _Machine("k 3\nz\nk 1\nx\nr", ScriptedIO())
    for _ in range(1 + 4 * 10):
        machine.step()
    assert not machine.halted
    assert machine.stack == [13]


def test_zero_test_skips_past_the_loop_and_peeks() -> None:
    assert _stack_after("k 0 z k 1 r k 2", 3) == [0, 2]


def test_print_and_halt() -> None:
    assert _run("k 72 y k 105 y") == ("Hi", Completion.HALTED)


def test_duplicate_discard_and_negative_literal() -> None:
    assert _stack_after("k -4 g g o x", 5) == [-8]


def test_input_reads_codes_and_eof_pushes_zero() -> None:
    assert _stack_after("a a a", 3, "A") == [65, 0, 0]


def test_comments_run_to_the_end_of_the_line() -> None:
    assert _run("k 49 # y y y\ny") == ("1", Completion.HALTED)


def test_an_empty_spin_is_an_exact_repeat() -> None:
    assert _run("k 49 g y z r") == ("1", Completion.PERIODIC)


def test_a_push_pop_loop_is_an_exact_repeat() -> None:
    assert _run("k 1 z k 5 o r")[1] is Completion.PERIODIC


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("q", "unknown instruction"),
        ("K 1", "unknown instruction"),
        ("kx", "unknown instruction"),
        ("k", "needs a decimal integer"),
        ("k x", "needs a decimal integer"),
        ("k 1.5", "needs a decimal integer"),
        ("z", "unmatched 'z'"),
        ("z z r", "unmatched 'z'"),
        ("r", "unmatched 'r'"),
    ],
)
def test_malformed_programs_are_rejected(code: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _run(code)


@pytest.mark.parametrize("code", ["x", "k 1 x", "g", "y", "o", "z r", "k -1 y"])
def test_short_stacks_and_unprintable_values_halt(code: str) -> None:
    with pytest.raises(HaltError):
        _run(code)


@pytest.mark.parametrize("row", range(4))
def test_generated_spin_carries_replayable_cycle_evidence(row: int) -> None:
    """The run ends at an exact repeat the debugger reproduces step for step."""
    table = "0110"
    bits = [row >> 1, row & 1]
    program = esolangs.generate("kxgxyo", table)
    stdin = esolangs.encode_inputs("kxgxyo", bits, truth_table=table)
    result = esolangs.run("kxgxyo", program, stdin=stdin).unwrap()
    assert esolangs.read_answer("kxgxyo", result.output) == table[row]
    cycle = result.completion.cycle
    assert result.completion.kind is Completion.PERIODIC
    assert cycle is not None
    debugger = make_debugger("kxgxyo", program, stdin=stdin)
    for _ in range(cycle.first_pass):
        debugger.step()
    assert debugger.snapshot() == cycle.state
    for _ in range(cycle.repeat_pass - cycle.first_pass):
        debugger.step()
    assert debugger.snapshot() == cycle.state
    assert not debugger.halted
