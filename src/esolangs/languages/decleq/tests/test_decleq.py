"""Unit tests for the Decleq interpreter."""

from functools import partial

import pytest

import esolangs
from esolangs import run as execute
from esolangs.exceptions import HaltError
from esolangs.languages.decleq.interpreter import _Machine, _written, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.contract import (
    CycleContract,
    EmptyProgramContract,
    SnapshotContract,
    machine_factory,
)
from tests.interpreters.oisc import memory, run_program
from tests.support.vm_support import assert_rejected_output_retry

_run = partial(run_program, run)


class TestCountdown:
    def test_decrements_and_falls_through(self) -> None:
        # cell 10 starts 5; one decrement leaves 4, not <= 0, so the pointer
        # advances to the halt and nothing prints.
        code = memory([[10, 10, 99], [0, 0, 999]], {10: 5})
        assert _run(code) == ""

    def test_jumps_when_it_reaches_zero(self) -> None:
        # cell 10 = 1: after one decrement it is 0, jumping to the output at
        # pc 3 instead of falling through.
        code = memory([[10, 10, 3], [-2, 10, 0], [0, 0, 999]], {10: 1})
        assert _run(code) == "\x00"

    @pytest.mark.medium
    def test_copy_decremented_value_to_another_cell(self) -> None:
        from esolangs.languages.decleq.tests.oracle_checks import check_raw_decleq

        check_raw_decleq()
        # a == 30, b == 31: memory[31] becomes memory[30] - 1 = 4.
        code = memory([[30, 31, 99], [-2, 31, 0], [0, 0, 999]], {30: 5})
        assert _run(code) == "\x04"


class TestIO:
    def test_output(self, monkeypatch) -> None:
        # -2 10 0 outputs memory[10] and falls through to the halt.
        code = memory([[-2, 10, 0], [0, 0, 999]], {10: 65})
        assert _run(code) == "A"
        assert_rejected_output_retry(
            "Decleq",
            "-2 6 0 0 0 999 65",
            "A",
            "A",
            prefix=0,
            monkeypatch=monkeypatch,
            unchanged_if_unwritten=True,
            following_writes=(),
        )

    def test_input(self, monkeypatch) -> None:
        # -1 10 0 reads a byte into memory[10]; -2 10 0 prints it.
        code = memory([[-1, 10, 3], [-2, 10, 0], [0, 0, 999]])
        assert _run(code, "Q") == "Q"
        from esolangs.languages.decleq import interpreter
        from tests.support.prepared_support import check_image_reuse

        check_image_reuse("Decleq", code, interpreter, "_parse", monkeypatch)

    def test_input_running_out_raises_eof(self) -> None:
        io = ScriptedIO("")
        with pytest.raises(EOFError):
            run(memory([[-1, 10, 3], [0, 0, 999]]), io)


class TestHaltAndErrors:
    def test_jump_off_the_end_halts(self) -> None:
        assert _run(memory([[10, 10, 10_000]], {10: 1})) == ""

    def test_a_self_decrementing_loop_never_revisits_a_snapshot(self) -> None:
        """The growth claim the module docstring makes, executed."""
        # a == b == 10 -- the operand cells ARE the instruction, so each
        # pass decrements what it just read and jumps back to itself.
        code = memory([[10, 10, 0]], {})
        machine = _Machine(code, ScriptedIO(""))
        seen = set()
        for _ in range(500):
            assert not machine.halted
            machine.step()
            snapshot = machine.snapshot()
            assert snapshot not in seen
            seen.add(snapshot)

    def test_malformed_token(self) -> None:
        with pytest.raises(ValueError, match="malformed memory token"):
            _run("10 10 x")

    def test_a_write_far_left_names_its_address_in_full(self) -> None:
        """A 5000-digit address parses and is reported whole (a0b2580c)."""
        digits = "9" * 5000
        with pytest.raises(HaltError, match=f"^address -{digits} is "):
            _run(f"0 -{digits} 0")

    def test_comments_and_blank_lines_are_ignored(self) -> None:
        code = "# a comment\n\n1 1 3 # trailing comment\n-2 1 0\n"
        assert _run(code) == "\x00"


class TestOperandRange:
    """The guards on an operand that points outside memory."""

    def test_output_reads_the_first_cell(self) -> None:
        # b == 0 is in range, so this prints memory[0] -- here the -2 of the
        # output instruction itself, & 0xFF.  Raising the guard's floor off
        # zero would print a NUL instead.
        assert _run(memory([[-2, 0, 0], [0, 0, 999]])) == "\xfe"

    def test_output_past_the_end_reads_zero(self) -> None:
        # b == len(memory) is one past the last cell, so the guard's upper
        # bound has to be strict: memory[6] does not exist.
        assert _run(memory([[-2, 6, 0], [0, 0, 999]])) == "\x00"

    @pytest.mark.parametrize(
        ("code", "expected"),
        [
            pytest.param("6 1 99 0 0 0", "", id="source_past_the_end_reads_zero"),
            pytest.param(
                "-2 5 0 9 6 7", "\x07", id="growth_stops_at_the_cell_it_was_for"
            ),
        ],
    )
    def test_out_of_range_operands(self, code: str, expected: str) -> None:
        assert _run(code) == expected

    def test_growing_memory_fills_with_zeros(self) -> None:
        # Writing to cell 20 grows memory to reach it; the cells the growth
        # creates on the way are zero.  Cell 19 is read rather than 20,
        # because the instruction overwrites 20 itself.
        code = memory([[5, 20, 6], [0, 0, 0], [-2, 19, 0], [0, 0, 999]], {5: 1})
        assert _run(code) == "\x00"

    def test_input_growth_stops_at_the_cell_it_was_for(self) -> None:
        # The input branch grows memory with its own copy of the code, so
        # it needs the same boundary as the countdown above.  Memory is
        # five cells; reading into cell 5 makes it exactly six, the output
        # at pc 3 prints what was read, and the fall-through to pc 6 is
        # then one past the end.  Growing further would leave cells for the
        # pointer to keep walking through instead of halting.
        assert _run("-1 5 0 -2 5", "Z") == "Z"

    def test_input_advances_the_pointer_by_three(self) -> None:
        # The advance past an input is relative.  It coincides with an
        # absolute jump to 3 whenever the input sits at pc 0, so this one is
        # reached from a countdown instead: after the read at pc 3 the
        # pointer must fall through to the marker at pc 6, not back to 3.
        # The marker's jump goes back to the read, which then finds no input.
        code = "9 9 3 -1 10 0 -2 11 0 1 0 66 0 0 999"
        assert _run(code, "Z", eof_halts=True) == "B"

    def test_truncated_final_instruction(self) -> None:
        # Memory ends mid-instruction: cell 6 is a lone `7` with no b and no
        # c after it, so both default to zero.  It therefore stores
        # memory[7 - 1] -- itself absent, so 0 -- minus one into memory[0]
        # and jumps to 0.  Reading either operand off the end instead of
        # defaulting raises IndexError, which is what this pins.
        machine = _Machine("5 5 6 0 0 0 7", ScriptedIO(""))
        machine.pc = 6
        machine.step()
        assert (machine.pc, machine.memory[0]) == (0, -1)


class TestStepMachine:
    def test_step_tracks_memory_and_pointer(self) -> None:
        machine = _Machine("-2 5 9 9 9 65 0 0", ScriptedIO())
        assert (machine.pc, list(machine.memory)) == (0, [-2, 5, 9, 9, 9, 65, 0, 0])
        machine.step()  # a=-2 outputs memory[5]
        assert machine.io.getvalue() == "A"
        assert machine.pc == 3
        machine.step()  # the countdown then jumps off the end of memory
        assert machine.halted
        machine.step()  # stepping a halted machine is a no-op
        assert machine.pc == 65


class TestContract(EmptyProgramContract, SnapshotContract, CycleContract):
    """The shared empty-program shape, with this language's data."""

    run = staticmethod(_run)
    machine = staticmethod(machine_factory(_Machine, ScriptedIO))
    stepping_program = "-2 5 9 9 9 65 0 0"
    halting_program = "-2 5 9 9 9 65 0 0"
    looping_program = "3 4 0 0 -1"


class TestNegativeWriteIndex:
    """``_written`` indexes a negative ``b`` from the right, or raises."""

    def test_negative_addr_writes_from_the_right(self) -> None:
        assert _written((1, 2, 3), -1, 9) == (1, 2, 9)
        assert _written((1, 2, 3), -3, 9) == (9, 2, 3)

    @pytest.mark.medium
    def test_negative_addr_past_the_left_end_raises(self) -> None:
        with pytest.raises(HaltError, match="past the left end"):
            _written((1, 2, 3), -4, 9)
        with pytest.raises(HaltError, match="past the left end"):
            _written((), -1, 9)

        api = esolangs.Language("Decleq")
        plan = api.prepare("-2 2 65 -1 -7 0")
        limits = esolangs.ExecutionLimits(max_steps=2)
        expected = esolangs.ExecutionResult("A", 1, 1, 0, steps=1)
        for isolated in (False, True):
            outcome = plan.run(stdin="BC", limits=limits, isolated=isolated)
            assert type(outcome.error) is HaltError
            assert outcome.observation == expected

        debug = plan.make_debugger(stdin="BC")
        with pytest.raises(HaltError, match="past the left end") as initial:
            debug.run(limits=limits)
        saved = debug.snapshot()
        for _ in range(2):
            with pytest.raises(HaltError, match="past the left end") as retry:
                debug.step()
            assert retry.value is not initial.value
            assert retry.value.observation == initial.value.observation == expected
            assert debug.ip == 3
            assert debug.snapshot() == saved

        eof = plan.make_debugger()
        with pytest.raises(esolangs.InputExhaustedError):
            eof.run(limits=limits)
        with pytest.raises(esolangs.InputExhaustedError) as exhausted:
            eof.step()
        assert exhausted.value.observation == esolangs.ExecutionResult(
            "A", 0, 0, 2, steps=1
        )
        valid = api.run("-2 2 65 -1 -1 0", stdin="BC", limits=limits).unwrap()
        assert valid.output == "A"
        assert valid.input_reads == 1


@pytest.mark.medium
def test_a_huge_address_is_refused_before_allocating() -> None:
    """A store grown to whatever the program named thrashed the machine."""
    with pytest.raises(esolangs.InterpreterLimitError, match="grow its store"):
        execute(
            "Decleq",
            "1 100000000000000000000",
            stdin="",
            limits=esolangs.ExecutionLimits(execution_timeout=2),
        ).unwrap()
