"""Unit tests for Minsky Swap interpreter."""

import io
from contextlib import redirect_stdout

import pytest

from esolangs.languages.minsky_swap.interpreter import _Machine, run
from esolangs.runtime.io import IO
from tests.interpreters.contract import (
    CycleContract,
    SnapshotContract,
    StateViewContract,
)
from tests.interpreters.runner import run_printing
from tests.support.raises import raises_message
from tests.support.vm_support import assert_rejected_output_retry


def _capture(code: str) -> str:
    with redirect_stdout(io.StringIO()) as f:
        run(code, io=IO())
    return f.getvalue()


def _regs(first: int, second: int, selected: int = 0) -> str:
    """The dump: both registers, the selected one bracketed."""
    values = [str(first), str(second)]
    values[selected] = f"[{values[selected]}]"
    return f"Register 1: {values[0]}\nRegister 2: {values[1]}\n"


class TestMinskySwapBasicCommands:
    @pytest.mark.parametrize(
        ("code", "expected", "code2", "expected2"),
        [
            pytest.param("+", _regs(1, 0), "++", _regs(2, 0), id="increment_command"),
            pytest.param(
                "*+", _regs(0, 1, 1), "+*+", _regs(1, 1, 1), id="swap_command"
            ),
            # ~ jumps to command 2 (the +) since the register is zero
            pytest.param(
                "+~\n1", _regs(0, 0), "~+\n2", _regs(1, 0), id="decrement_jump_command"
            ),
        ],
    )
    def test_command_pairs(self, code, expected, code2, expected2) -> None:
        assert _capture(code) == expected
        assert _capture(code2) == expected2

    @pytest.mark.medium
    def test_jump_targets_and_padding(self, monkeypatch) -> None:
        from esolangs.languages.minsky_swap.tests.oracle_checks import check_raw_minsky

        check_raw_minsky()
        assert _capture("~+~\n2 1") == _regs(0, 0)
        # The page's ``~Y * ~X`` from a counter of n: Y adds 1, X swaps back.
        for n, left in enumerate((_regs(1, 0, 1), _regs(0, 0), _regs(1, 0))):
            code = "+" * n + "~*~" + "+*~" + "*"
            assert _capture(f"{code}\n{n + 4} {n + 7} {n + 8}") == left
        # Padding is removed, rather than replaced with something inert.
        assert _capture(" ~++\n3") == _regs(1, 0)

        from esolangs.languages.minsky_swap import interpreter
        from tests.support.prepared_support import check_image_reuse

        check_image_reuse(
            "Minsky Swap",
            " ~++\n3",
            interpreter,
            "_prepare_source",
            monkeypatch,
            cases=(("", _regs(1, 0)),) * 3,
        )

        from tests.support.execution import assert_digit_cap_independent

        target = "9" * 641
        for program in (f"~+\n{target}", f"decnz({target});\ninc();"):
            assert_digit_cap_independent("Minsky Swap", program, "", _regs(0, 0))


class TestMinskySwapReadableNotation:
    def test_swap_command_readable(self) -> None:
        assert run_printing(run, "swap();\ninc();") == _regs(0, 1, 1)

    @pytest.mark.parametrize(
        "code",
        [
            "inc();swap();",
            "inc(); swap();",
            "inc(); +",
            "inc();\n+",
            "inc(1+2);\ninc();",
            "inc(5);",  # the page's inc(); takes no argument
        ],
    )
    def test_readable_notation_requires_one_command_per_line(self, code: str) -> None:
        with raises_message(ValueError, "RMSN requires one command per line"):
            run(code, io=IO())

    def test_readable_commands_and_blank_lines(self) -> None:
        # Each ``inc()``/``swap()`` becomes one command, not a run of them.
        assert _capture("decnz(5);\ninc();\nswap();\ninc();\ninc();") == _regs(1, 0)
        # Blank lines between readable commands are skipped.
        assert run_printing(run, "inc();\ninc();") == run_printing(
            run, "inc();\n\n  \ninc();"
        )

    def test_rmsn_text_inside_a_code_line_is_ignored(self) -> None:
        """Only a first line starting ``inc(`` and the like is RMSN."""
        assert _capture("+ comment inc( here\n") == _regs(1, 0)

    def test_a_bare_decnz_jumps_to_the_first_line(self) -> None:
        """``decnz();`` with no argument targets line 1."""
        machine = _Machine("decnz();", IO())
        machine.step()  # zero register, so the tilde jumps
        assert machine.ind == 0, "the jump returned to the first command"
        assert not machine.halted


class TestMinskySwapProgramFlowAndEdges:
    def test_simple_loop_and_conditional_jump(self) -> None:
        assert _capture("+++~\n1") == _regs(2, 0)
        assert _capture("++~+~\n2 1") == _regs(1, 0)

    def test_empty_line_and_out_of_range_jump(self) -> None:
        assert _capture("+\n") == _regs(1, 0)
        assert run_printing(run, "~\n999") == _regs(0, 0)

    def test_jump_numbers_are_ascii_digits(self) -> None:
        with raises_message(ValueError, "unmatched '~' with no jump target"):
            run("~\n\u0663", io=IO())

    def test_tilde_without_target_rejected(self) -> None:
        """A ~ with no matching jump-line number is malformed."""
        with raises_message(ValueError, "unmatched '~' with no jump target"):
            run("~~\n1", io=IO())


class TestStepMachine:
    def test_the_register_dump_happens_once(self, monkeypatch) -> None:
        """Stepping a halted machine again does not re-print the registers."""
        machine = _Machine("+", IO())
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            while not machine.halted:
                machine.step()
            machine.step()  # the dump
            machine.step()  # once halted and dumped, a no-op
        assert buffer.getvalue() == _regs(1, 0)

        assert_rejected_output_retry(
            "Minsky Swap",
            "+",
            _regs(1, 0),
            _regs(1, 0),
            prefix=1,
            monkeypatch=monkeypatch,
            unchanged_if_unwritten=True,
            following_writes=(),
        )

    def test_a_decrement_targeting_line_zero_falls_through(self) -> None:
        """A jump target of ``0`` is falsy, so ``~`` advances instead."""
        machine = _Machine("~\n0", IO())  # zero register, target line 0
        machine.step()
        assert machine.reg == (0, 0), "nothing to decrement"
        assert machine.ind == 1, "the cursor advanced rather than jumping"


def _machine(code: object) -> object:
    return _Machine(code, IO())


class TestContract(SnapshotContract, CycleContract, StateViewContract):
    """The shared shapes, with this language's own programs."""

    machine = staticmethod(_machine)
    stepping_program = "+"
    halting_program = "+"
    looping_program = "~\n1"
    # `dumped` only flips on the step *after* the halt, where this language
    # prints its registers, so the contract's run-to-halt leaves it False.
    # It is still read either side, which is what the view is here to pin;
    # `reg` and `ip` are what move.
    state_views = ("ptr", "reg", "dumped", "ip", "memory")
    # `*` swaps the register pair, so the pointer moves as well as the
    # register.  `dumped` latches on the step past the halt, which the
    # check does not take.
    viewing_program = "*+"
    constant_views = frozenset({"dumped"})


class TestStateViewValues:
    """The named views read the slots they claim, not one another."""

    def test_ptr_is_the_register_pointer_not_the_cursor(self) -> None:
        """The swap moves the pointer once; the cursor moves every step."""
        machine = _machine("*+")
        while not machine.halted:
            machine.step()
        assert machine.ptr == 1
        assert machine.ip == 2
