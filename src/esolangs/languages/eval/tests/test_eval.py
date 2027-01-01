"""Unit tests for the Eval interpreter."""

from functools import partial

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.eval.interpreter import _Machine, run
from esolangs.runtime.io import IO, ScriptedIO
from esolangs.vm import run_until_halt_or_ancestor
from tests.interpreters.contract import SnapshotContract
from tests.interpreters.runner import run_printing
from tests.support.comments import COMMENT_IDS, COMMENTS, assert_comment_takes_no_step
from tests.support.vm_support import assert_rejected_output_retry

run_and_capture = partial(run_printing, run)


class TestEval:
    @pytest.mark.parametrize(
        ("code", "expected"),
        [
            pytest.param('"Hello, World!".', "Hello, World!", id="hello_world"),
            # A backtick inside stringmode becomes a double quote.
            pytest.param('"`".', '"', id="stringmode_backtick"),
            # ' wraps the string in double quotes.
            pytest.param("'ab\".", '"ab"', id="charmode"),
            # Two literals in one program stay separate.
            pytest.param(
                '"a"."b".', "ab", id="a_literal_ends_at_the_first_quote_not_the_last"
            ),
            # = moves a value to the other stack; ~ switches the current stack.
            pytest.param("0=~.", "0", id="move_between_stacks"),
            # ! evaluates a pushed string as a program.
            pytest.param('"0+."!', "1", id="eval_string_evaluates_program"),
            # - decrements the top, below zero too.
            pytest.param("0-.", "-1", id="minus_decrements"),
        ],
    )
    def test_output(self, code: str, expected: str) -> None:
        assert run_and_capture(code) == expected

    def test_only_the_two_quotes_start_a_literal(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No other character opens stringmode -- the rest are commands or no-ops."""
        commands = set("`^0+-.=;~*?!\"'")
        for char in map(chr, range(0x20, 0x7F)):
            if char in commands:
                continue
            state = _Machine(char, ScriptedIO())
            state.step()
            assert state.stk == ((), ()), f"{char!r} was not a no-op"
            assert state.ind == 1

        for source, value, prefix in (
            ("0.", 0, 1),
            ('"ab".', "ab", 1),
            ('"0."!', 0, 3),
        ):
            assert_rejected_output_retry(
                "Eval",
                source,
                value,
                str(value),
                prefix=prefix,
                monkeypatch=monkeypatch,
                unchanged_if_unwritten=True,
                following_writes=(),
            )

        io = ScriptedIO()
        machine = _Machine('"ab\n".', io)
        machine.step()
        write = io._write

        def fail_after_acceptance(value: object) -> None:
            write(value)
            raise HaltError("temporary write refusal")

        with monkeypatch.context() as scoped:
            scoped.setattr(io, "_write", fail_after_acceptance)
            with pytest.raises(HaltError, match="write refusal"):
                machine.step()
        machine.step()
        assert io.getvalue() == "ab\n"
        assert io._newline

    def test_reverse_turns_the_stack_over(self) -> None:
        """* reverses the current stack, so the bottom becomes the top."""
        assert run_and_capture("0+0*.") == "1"
        assert run_and_capture("0+0+*..") == "11"

    def test_backtick_pushes_the_stack_index(self) -> None:
        """` pushes which stack is *not* current -- 1 on the first, 0 on the
        second.
        """
        assert run_and_capture("`.") == "1"
        assert run_and_capture("~`.") == "0"

    def test_output_on_empty_stack_halts(self) -> None:
        """Reading a value that is not there is an invalid operation."""
        for code in (".", ";", "^"):
            with pytest.raises(HaltError):
                run(code, IO())

    def test_arithmetic_on_string_halts(self) -> None:
        """+ on a non-numeric top is an invalid operation."""
        with pytest.raises(HaltError):
            run('"abc"+', IO())


class TestFrames:
    """``!`` runs on a frame stack rather than through Python recursion."""

    @pytest.mark.medium
    def test_the_frame_stack_deepens_inside_a_nested_program(self) -> None:
        from .oracle_checks import check_raw_eval

        check_raw_eval()
        """``ip`` reports the depth, which a bare cursor could not."""
        state = _Machine('"0."!', ScriptedIO(""))
        state.step()  # the literal
        assert state.ip[0] == 1
        state.step()  # `!` pushes the nested program
        assert state.ip[0] == 2, "the nested program is a frame of its own"

        assert run_and_capture('"`hello`."!') == "hello"
        assert run_and_capture('"`tail"!.') == "tail"
        assert run_and_capture('0?"a"b".') == "b"

    def test_endless_recursion_is_proved_rather_than_crashing(self) -> None:
        """A self-referential program is decided by the ancestor check."""
        looping = _Machine('"0+.^!"^0+?!0.', ScriptedIO(""))
        assert run_until_halt_or_ancestor(looping) is False

        # A nested program that does terminate still reports as halting.
        finite = _Machine('"0."!', ScriptedIO(""))
        assert run_until_halt_or_ancestor(finite) is True

    def test_the_entry_key_separates_frames_by_their_stacks(self) -> None:
        """Frames share one store, so the key has to carry it."""
        state = _Machine('"0."!', ScriptedIO(""))
        frame = ("0.", 0)
        before = state.frame_entry_key(frame)
        pushed = (*state.stk[state.ptr], 7)
        state.stk = (pushed, state.stk[1]) if state.ptr == 0 else (state.stk[0], pushed)
        assert state.frame_entry_key(frame) != before


class TestStepMachine:
    def test_the_empty_program_starts_halted(self) -> None:
        # `step` has no halted guard of its own -- the caller checks first,
        # which is what the VM's run loop does.
        assert _Machine("", IO()).halted


class TestContract(SnapshotContract):
    machine = staticmethod(lambda code: _Machine(code, IO()))
    stepping_program = "0+."


@pytest.mark.parametrize("comment", COMMENTS, ids=COMMENT_IDS)
def test_a_comment_takes_no_step(comment: str) -> None:
    assert_comment_takes_no_step("Eval", "~0~+~.~", comment)
