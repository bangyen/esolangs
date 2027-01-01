"""Unit tests for the BrainIf interpreter."""

from typing import ClassVar

import pytest

import esolangs
import esolangs.debugger as debugger_api
from esolangs import run as execute
from esolangs.languages.brainif.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import make_vm, run_until_halt
from tests.interpreters.contract import (
    CycleContract,
    InputCursorContract,
    StateViewContract,
    machine_factory,
    reader_factory,
)
from tests.interpreters.runner import run_lines
from tests.support.raises import assert_rejected_with_hint, raises_message
from tests.support.vm_support import assert_rejected_output_retry

run_and_capture = run_lines(run)


class TestBrainIfBasicCommands:
    def test_conditional_execution(self) -> None:
        # The output line is only executed when the cell holds 1
        assert run_and_capture(["if 1 output"]) == ""

    def test_cells_are_wrapping_bytes_in_both_engines(self) -> None:
        """brainfuck's tape ("identical memory tape"): 255 + 1 is 0."""
        code = "\n".join(f"if {k} increment" for k in range(256)) + "\nif 0 output"
        assert run_and_capture(code.splitlines()) == "\x00"
        vm = make_vm("BrainIf", code, stdin="")
        while not vm.halted:
            vm.step()
        assert vm.output == "\x00"

    def test_input_preserves_newlines(self, monkeypatch) -> None:
        """Input stores a newline rather than skipping it."""
        assert run_and_capture(["if 0 input", "if 10 output"], inputs=["", "A"]) == "\n"
        assert_rejected_output_retry(
            "BrainIf",
            "if 0 input\nif 10 output",
            "\n",
            "\n",
            prefix=1,
            monkeypatch=monkeypatch,
            stdin="\n",
            unchanged_if_unwritten=True,
            following_writes=(),
        )

    def test_move_left_of_cell_zero_is_a_fresh_zero_cell(self) -> None:
        code = ["if 0 increment", "if 1 move left", "if 0 output", "if 1 output"]
        assert run_and_capture(code) == "\x00"

    def test_left_of_zero_and_back_keeps_both_cells(self) -> None:
        """The grown cell and the start cell are distinct, in both engines."""
        code = [
            "if 0 increment",  # start cell -> 1
            "if 1 move left",  # grow: a new cell 0
            "if 0 move left",  # grow again
            "if 0 increment",
            "if 1 increment",  # leftmost -> 2
            "if 2 move right",
            "if 0 move right",  # back on the start cell
            "if 1 output",
        ]
        assert run_and_capture(code) == "\x01"
        machine = _Machine(code, ScriptedIO())
        while not machine.halted:
            machine.step()
        assert (machine.tape, machine.ptr) == ((2, 0, 1), 2)

    def test_a_write_keeps_the_cell_to_its_right(self) -> None:
        """Writing one cell rebuilds the tape around it, dropping nothing."""
        code = [
            "if 0 increment",  # cell 0 -> 1
            "if 1 move right",  # to cell 1
            "if 0 increment",  # cell 1 -> 1
            "if 1 increment",  # cell 1 -> 2
            "if 2 move left",  # back to cell 0
            "if 1 increment",  # cell 0 -> 2, rebuilding the tape around it
            "if 2 move right",
            "if 2 output",  # cell 1 must still hold 2
        ]
        assert run_and_capture(code) == "\x02"

    def test_the_walk_out_and_back(self) -> None:
        """Walk out to cell 3 and back, marking each cell on the return."""
        code = [
            "if 0 move right",  # cell 1
            "if 0 move right",  # cell 2
            "if 0 move right",  # cell 3
            "if 0 increment",  # cell 3 = 1
            "if 1 move left",  # cell 2
            "if 0 increment",  # cell 2 = 1
            "if 1 move left",  # cell 1
            "if 0 increment",  # cell 1 = 1
            "if 1 move left",  # cell 0, untouched
            "if 0 output",
            "if 0 move right",  # cell 1 again
            "if 1 output",
        ]
        assert run_and_capture(code) == "\x00\x01"


class TestBrainIfGeneratedHelloWorld:
    def test_long_climb_prints_two_characters(self) -> None:
        """A 107-line climb: one cell walked up to 72, printed, then to 105."""
        code = [f"if {n} increment" for n in range(72)]
        code.append("if 72 output")
        code += [f"if {n} increment" for n in range(72, 105)]
        code.append("if 105 output")
        assert run_and_capture(code) == "Hi"

    def test_truth_machine_zero(self) -> None:
        """A 0 input prints 0 and halts."""
        program = [
            "if 0 input",
            "if 48 output",
            "if 48 goto 6",
            "if 49 output",
            "if 49 goto 2",
        ]
        assert run_and_capture(program, inputs=["0"]) == "0"

    def test_unknown_instruction_rejected(self) -> None:

        for value in (0, 1):
            with pytest.raises(ValueError, match="unknown BrainIf command"):
                run_and_capture([f"if {value} frobnicate"])

    def test_embedded_command_names_do_not_execute(self) -> None:

        for command in ("incidental", "incrementoutput", "XinputY", "moveright"):
            with pytest.raises(ValueError, match="unknown BrainIf command"):
                run_and_capture([f"if 0 {command}", "if 0 output"])

    def test_missing_value_rejected(self) -> None:
        """A line without a value operand is malformed."""

        with raises_message(ValueError, "malformed BrainIf line: if"):
            run_and_capture(["if"])

    def test_a_value_with_no_command_is_rejected(self) -> None:

        with pytest.raises(ValueError, match="unknown BrainIf command"):
            run_and_capture(["if 0", "if 0 output"])


class TestStepMachine:
    def test_step_tracks_cells_and_cursor(self) -> None:
        machine = _Machine(["if 0 increment", "if 1 output"], ScriptedIO())
        assert (machine.ind, machine.cells) == (0, (0,))
        machine.step()  # cell 0 is 0: increment
        assert machine.cells == (1,)
        machine.step()  # cell 1 is 1: output
        assert machine.io.getvalue() == "\x01"
        assert machine.halted
        machine.step()  # stepping a halted machine is a no-op
        assert machine.ind == 2

    def test_the_read_lands_in_the_cell(self) -> None:
        """``input`` puts the byte where the language says it goes."""
        machine = _Machine(["if 0 input"], ScriptedIO("A"))
        machine.step()
        assert machine.cells == (ord("A"),)

    def test_a_read_above_a_byte_wraps_modulo_256(self) -> None:
        machine = _Machine(["if 0 input"], ScriptedIO("\u0100"))
        machine.step()
        assert machine.cells == (0,)


@pytest.mark.medium
def test_a_blank_line_is_skipped() -> None:
    from .oracle_checks import check_raw_brainif

    check_raw_brainif()
    """A line with nothing on it advances the counter and does no work."""
    assert run_and_capture(["if 0 increment", "", "if 1 output"]) == "\x01"
    assert run_and_capture(["if 0 increment", "", "   ", "if 1 output"]) == "\x01"

    machine = _Machine(["", "if 0 output"], ScriptedIO())
    machine.step()
    assert machine.ind == 1


def test_run_reuses_a_parsed_line_after_a_backward_goto() -> None:
    code = ["if 1 increment", "if 0 increment", "if 1 goto 1"]
    assert run_and_capture(code) == ""


class TestContract(CycleContract, InputCursorContract, StateViewContract):
    """The shared shapes, with this language's own programs."""

    machine = staticmethod(machine_factory(_Machine, ScriptedIO))
    reader = staticmethod(reader_factory(_Machine, ScriptedIO))
    reading_program: ClassVar[list[str]] = ["if 0 input"]
    reading_stdin = "A"
    halting_program: ClassVar[list[str]] = ["if 0 output"]
    looping_program: ClassVar[list[str]] = ["if 0 goto 1"]
    state_views: ClassVar[tuple[str, ...]] = ("ptr", "ip", "memory")
    viewing_program: ClassVar[list[str]] = ["if 0 move right", "if 0 output"]


def test_malformed_command_lines_are_rejected() -> None:

    for line in (
        "garbage 0 output",
        "if 0 output junk",
        "if 0 frobnicate output",
        "if 0 goto 1 junk",
        "if 0 move up",
        "if 0 move right junk",
    ):
        with pytest.raises(ValueError, match="malformed BrainIf line"):
            run_and_capture([line])


def test_canonical_move_commands_remain_valid() -> None:
    assert (
        run_and_capture(
            [
                "if 0 increment",
                "if 1 move right",
                "if 0 output",
                "if 0 move left",
                "if 1 output",
            ]
        )
        == "\x00\x01"
    )


@pytest.mark.parametrize("word", ["inc", "right", "left"])
def test_words_the_page_lacks_are_errors(word: str) -> None:
    """Page: "Any other other instructions that aren't just an empty line will
    throw an error"; only ``increment`` and ``move left/right`` are listed."""
    with pytest.raises(esolangs.ProgramError):
        execute("BrainIf", f"if 0 {word}\nif 1 output").unwrap()


@pytest.mark.parametrize("line", ["if 0 frobnicate", "if 1 move up", "if 0 goto 0"])
def test_a_malformed_line_the_run_never_reaches_raises_at_load(line: str) -> None:
    """The docstring's "even on a false guard" covers unreached lines too: the
    ``goto`` jumps past the bad line, yet the program is refused before it runs
    (it was parsed lazily before, and printed)."""
    code = f"if 0 goto 3\n{line}\nif 0 output"
    with pytest.raises(esolangs.ProgramError):
        execute("BrainIf", code).unwrap()
    # Control: the same program with a valid line there runs and prints.
    valid = "if 0 goto 3\nif 0 output\nif 0 output"
    assert execute("BrainIf", valid).unwrap().output == "\x00"


def test_nonpositive_goto_targets_are_rejected_by_run_and_vm() -> None:

    for target in (0, -1):
        for guard in (0, 1):
            code = f"if {guard} goto {target}"
            with pytest.raises(esolangs.ProgramError, match="positive line number"):
                execute("BrainIf", code).unwrap()
            # The VM refuses it at load, before any step (lines parse at load).
            with pytest.raises(esolangs.ProgramError, match="positive line number"):
                debugger_api.make_vm("BrainIf", code)


def test_positive_goto_targets_match_run_and_vm() -> None:
    for code, expected in (
        ("if 0 goto 3\nif 0 output\nif 0 increment\nif 1 output", "\x01"),
        ("if 0 goto 2", ""),
    ):
        assert execute("BrainIf", code).unwrap().output == expected
        vm = debugger_api.make_vm("BrainIf", code)
        assert run_until_halt(vm, limit=4)
        assert vm.output == expected


def test_a_condition_past_the_int_str_digit_cap_parses() -> None:
    """Pins parse_integer: a 5001-digit condition used to raise."""
    big = "1" + "0" * 5000
    assert run_and_capture([f"if {big} output", "if 0 output"]) == "\x00"


def test_goto_without_a_target_is_rejected() -> None:

    with pytest.raises(ValueError, match="goto requires a target line"):
        run_and_capture(["if 0 goto"])


def test_moving_right_over_an_existing_cell_does_not_grow_the_tape() -> None:
    machine = _Machine(
        ["if 0 move right", "if 0 move left", "if 0 move right"], ScriptedIO()
    )
    for _ in range(3):
        machine.step()
    assert (machine.ptr, machine.cells) == (1, (0, 0))


@pytest.mark.medium
@pytest.mark.parametrize(
    ("source", "hint"),
    [
        ("if 0 move up", "move left or move right"),
        ("if 0 incremnt", "did you mean 'increment'"),
    ],
)
def test_malformed_source_carries_a_repair_hint(source: str, hint: str) -> None:
    assert_rejected_with_hint("BrainIf", source, hint)
