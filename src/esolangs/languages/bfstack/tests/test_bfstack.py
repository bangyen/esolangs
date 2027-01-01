"""Unit tests for the BFStack interpreter."""

import pytest

from esolangs import ExecutionLimits
from esolangs import run as run_public
from esolangs.exceptions import ExecutionCapError, HaltError
from esolangs.languages.bfstack.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import run_until_halt_or_cycle
from tests.interpreters.contract import (
    CycleContract,
    InputCursorContract,
    StateViewContract,
    machine_factory,
    reader_factory,
)
from tests.interpreters.cursorless_io import PositionlessIO
from tests.interpreters.runner import run_lines
from tests.support.comments import COMMENT_IDS, COMMENTS, assert_comment_takes_no_step
from tests.support.raises import assert_rejected_with_hint, raises_message
from tests.support.vm_support import assert_rejected_output_retry

run_and_capture = run_lines(run)


class TestBFStack:
    @pytest.mark.parametrize(
        ("code", "expected"),
        [
            pytest.param(">+.", "\x01", id="push_and_output"),
            # < pops the top of the stack.
            pytest.param(">+>+<.", "\x01", id="pop"),
            # A loop that zeroes its cell executes exactly once.
            pytest.param(">+[>+<-]>+.", "\x01", id="loop"),
            # [ jumps past its matching ] when the top is zero.
            pytest.param(">[>]", "", id="loop_skipped_when_zero"),
            # A skipped loop with nested [ brackets counts both.
            pytest.param(">[[-]]", "", id="loop_skip_nested"),
        ],
    )
    def test_output(self, code: str, expected: str) -> None:
        assert run_and_capture(code) == expected

    def test_a_pop_leaves_everything_below_it(self) -> None:
        """Popping removes one cell, not all but the bottom one."""
        three = ">+" + ">++" + ">+++"
        assert run_and_capture(three + ".") == "\x03"
        assert run_and_capture(three + "<.") == "\x02"
        assert run_and_capture(three + "<<.") == "\x01"

    def test_a_decrement_rebuilds_the_stack_below_the_top(self) -> None:
        """``-`` replaces the top and leaves the rest where they were."""
        three = ">+" + ">++" + ">+++"
        assert run_and_capture(three + "-.") == "\x02"
        assert run_and_capture(three + "-<.") == "\x02"

    @pytest.mark.medium
    def test_input(self) -> None:
        """, pushes Unicode code points onto the stack."""
        assert run_and_capture(">,.", inputs=["Z"]) == "Z"
        for text in ("\ud800\udfff", "\ud800", "\udfff", "\U000103ff"):
            assert (
                run_public("BFStack", ",." * len(text), stdin=text, isolated=True)
                .unwrap()
                .output
                == text
            )
        # The surrogates are comments and take no step, so three commands
        # follow them to pass the two-step cap.
        with pytest.raises(ExecutionCapError):
            run_public(
                "BFStack",
                "\ud800\udfff>>>",
                isolated=True,
                limits=ExecutionLimits(max_steps=2),
            ).unwrap()

    def test_input_adds_a_cell_rather_than_overwriting_one(self, monkeypatch) -> None:
        """``,`` pushes, so what was on top before is still underneath."""
        assert run_and_capture(">+,<.", inputs=["Z"]) == "\x01"

        from esolangs.languages.bfstack import interpreter
        from tests.support.prepared_support import check_image_reuse

        check_image_reuse(
            "BFStack", ">[+],.", interpreter, "_prepare_source", monkeypatch
        )

        assert_rejected_output_retry(
            "BFStack", ">+.", "\x01", "\x01", prefix=2, monkeypatch=monkeypatch
        )

    def test_loop_skip_unmatched(self) -> None:
        """A skipped [ with no closing ] is a malformed program."""
        with raises_message(ValueError, "unmatched '['"):
            run_and_capture(">[")

    @pytest.mark.medium
    def test_operations_on_empty_or_unbalanced_programs_raise(self) -> None:
        """`.` and `<` underflow; `]`, `+` and `-` need a value or a partner."""
        from esolangs.languages.bfstack.tests.oracle_checks import check_raw_bfstack

        check_raw_bfstack()
        for code in (".", "]", ">+]", "<", "+", "-"):
            with pytest.raises(HaltError):
                run_and_capture(code)

    def test_an_unopened_close_falls_through_on_a_zero_top(self) -> None:
        """Page: "] jumps to corresponding [ if the top of the stack isn't 0"."""
        assert run_and_capture(">]+.") == "\x01"

    def test_cells_wrap_at_a_byte(self) -> None:
        """+ and - wrap modulo 256, in both directions."""
        assert run_and_capture(">-.") == "\xff"
        assert run_and_capture(">" + "+" * 256 + ".") == "\x00"
        assert run_and_capture(">" + "+" * 255 + ".") == "\xff"


class TestStepMachine:
    def test_step_tracks_stack_and_cursor(self) -> None:
        machine = _Machine(">+.", ScriptedIO())
        assert (machine.ind, machine.stk) == (0, ())
        machine.step()  # > pushes 0
        assert machine.stk == (0,)
        machine.step()  # + increments the top
        assert machine.stk == (1,)
        machine.step()  # . prints it
        assert machine.io.getvalue() == "\x01"
        assert machine.halted
        machine.step()  # stepping a halted machine is a no-op
        assert machine.ind == 3

    def test_lst_holds_the_positions_of_entered_loops(self) -> None:
        """``lst`` is the loop stack: a ``[`` that is entered records itself."""
        machine = _Machine(">+[", ScriptedIO())
        for _ in range(3):
            machine.step()
        assert machine.lst == (2,)  # the [ at index 2, entered with a 1 on top

    def test_memory_is_empty_because_the_store_is_the_stack(self) -> None:
        """``memory`` and ``stack`` are different views, not one field twice."""
        machine = _Machine(">+", ScriptedIO())
        for _ in range(2):
            machine.step()
        assert not hasattr(machine, "memory")
        assert machine.stack == [1]

    def test_an_unmatched_bracket_leaves_the_machine_halted(self) -> None:
        """The cursor is moved to the end before the error is raised."""
        machine = _Machine(">[", ScriptedIO())
        machine.step()  # > pushes 0
        with raises_message(ValueError, "unmatched '['"):
            machine.step()  # [ scans for a partner and runs off the end
        assert machine.halted
        assert machine.ind == 2


class TestContract(CycleContract, InputCursorContract, StateViewContract):
    """The shared shapes, with this language's own programs."""

    machine = staticmethod(machine_factory(_Machine, ScriptedIO))
    halting_program = ">+."
    looping_program = ">+[]"
    state_views = ("lst", "ip")
    # The loop test's own program: it enters a loop, so the loop stack
    # moves.
    viewing_program = ">+[>+<-]>+."
    reader = staticmethod(reader_factory(_Machine, ScriptedIO))
    reading_program = ">,"  # > pushes 0, then , reads the first byte
    reading_stdin = "A\nB"
    steps_to_read = 2


@pytest.mark.medium
def test_malformed_source_carries_a_repair_hint() -> None:
    assert_rejected_with_hint("BFStack", ">[", "close the loop")


@pytest.mark.parametrize("io_type", [ScriptedIO, PositionlessIO])
def test_cycle_detector_tracks_cursorless_input(io_type) -> None:
    io = io_type("aaaa\0")
    machine = _Machine(",[.<,]", io)
    assert run_until_halt_or_cycle(machine, limit=100)
    assert machine.halted
    assert io.getvalue() == "aaaa"
    assert io.reads == 5


@pytest.mark.parametrize("comment", COMMENTS, ids=COMMENT_IDS)
def test_a_comment_takes_no_step(comment: str) -> None:
    assert_comment_takes_no_step("BFStack", "~>~+~+[~-]~>+.~", comment)
