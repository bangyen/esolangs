"""Unit tests for the Collatz Multiverse interpreter."""

import re
from functools import partial

import pytest

from esolangs import (
    ArgumentError,
    ExecutionLimits,
    HaltError,
    InputExhaustedError,
    Language,
)
from esolangs.debugger import Debugger
from esolangs.languages.collatz_multiverse.interpreter import _Machine, run
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime.io import ScriptedIO
from tests.interpreters import runner
from tests.interpreters.contract import (
    CycleContract,
    EmptyProgramContract,
    SnapshotContract,
    machine_factory,
)

run_program = partial(runner.run_program, run, suppress_eof=False)


# Sets up one=1, two=2, three=3 from the auto-initialized 0 and negativeOne=-1.
CONSTANTS = "\n".join(
    [
        "one = negativeOne x + negativeOne, NOT PRINT.",
        "one = negativeOne x + zero, NOT PRINT.",
        "two = negativeOne x + negativeOne, NOT PRINT.",
        "two = negativeOne x + one, NOT PRINT.",
        "three = negativeOne x + one, NOT PRINT.",
        "three = one x + two, NOT PRINT.",
    ]
)


def _lines(*lines: str) -> str:
    """``CONSTANTS`` followed by ``lines``."""
    return "\n".join([CONSTANTS, *lines])


_ARR_TWO_IS_THREE = "arr[two] = negativeOne x + three, NOT PRINT."


@pytest.mark.parametrize(
    ("program", "stdin", "expected"),
    [
        pytest.param(
            # n: 0 -> 3 (copy) -> 7 (3*2+1), then 7 is odd -> 22, then
            # 22 is even -> halved to 11
            _lines(
                "n = negativeOne x + three, NOT PRINT.",
                "n = two x + one, NOT PRINT.",
                "n = three x + one, DO PRINT.",
                "n = three x + one, DO PRINT.",
            ),
            "",
            "\x16\x0b",
            id="odd_rule_multiplies_and_adds",
        ),
        pytest.param(
            # x: 0 -> -1, -1 is odd -> (-1)*(-1)+1 = 2, 2 is even -> 1
            _lines(
                "x = negativeOne x + negativeOne, NOT PRINT.",
                "x = negativeOne x + one, NOT PRINT.",
                "x = one x + one, DO PRINT.",
            ),
            "",
            "\x01",
            id="even_rule_halves",
        ),
        pytest.param(
            # x = 1, then 1 is odd -> 1*1+0 = 1
            _lines(
                "x = negativeOne x + one, NOT PRINT.", "x = one x + zero, DO PRINT."
            ),
            "",
            "\x01",
            id="not_suppresses_output",
        ),
        # x starts 0, treated as odd: 0*(-1)+(-1) = -1 -> low byte is 255
        pytest.param(
            "x = negativeOne x + negativeOne, DO PRINT.", "", "\xff", id="wraps"
        ),
        pytest.param(
            "x = negativeOne x + negativeOne, NOT PRINT.", "", "", id="silent"
        ),
        pytest.param(
            # arr[-1] = 1, arr[0] = 0
            _lines(
                "arr[negativeOne] = negativeOne x + one, DO PRINT.",
                "arr = negativeOne x + zero, DO PRINT.",
            ),
            "",
            "\x01\x00",
            id="indexed_and_zero_elements_are_distinct",
        ),
        pytest.param(
            # Wiki: "arr can also be used as a variable, but it acts like arr[0]".
            _lines(
                "arr = negativeOne x + one, NOT PRINT.",
                "x = negativeOne x + arr[zero], DO PRINT.",
                "brr[zero] = negativeOne x + two, NOT PRINT.",
                "y = negativeOne x + brr, DO PRINT.",
            ),
            "",
            "\x01\x02",
            id="bare_name_is_cell_zero",
        ),
        pytest.param(
            # line 1 -> a = 1, line 2 -> b = 2
            "a = negativeOne x + lineNumber, DO PRINT.\n"
            "b = negativeOne x + lineNumber, DO PRINT.",
            "",
            "\x01\x02",
            id="reads_current_line",
        ),
        pytest.param(
            # Wiki: "moves it to that line number, but doesn't execute it".
            # line 7 (odd) -> 7*1+1 = 8; line 8 is skipped, line 9 runs
            _lines(
                "lineNumber = one x + one, NOT PRINT.",
                "x = negativeOne x + zero, DO PRINT.",
                "x = negativeOne x + one, DO PRINT.",
            ),
            "",
            "\x01",
            id="assignment_skips_the_target_line",
        ),
        pytest.param(
            # line 1 (odd) -> 1*1+1 = 2, the last line; advancing leaves
            "lineNumber = lineNumber x + lineNumber, NOT PRINT.\n"
            "x = negativeOne x + negativeOne, DO PRINT.",
            "",
            "",
            id="moving_to_the_last_line_halts",
        ),
        # ``arr[input]`` takes the subscript from stdin, not just the value.
        *[
            pytest.param(
                _lines(_ARR_TWO_IS_THREE, "y = negativeOne x + arr[input], DO PRINT."),
                stdin,
                expected,
                id=f"index_read_from_input_{stdin}",
            )
            for stdin, expected in (("2", chr(3)), ("0", chr(0)))
        ],
        pytest.param(
            _lines(
                "arr[input] = negativeOne x + three, NOT PRINT.",
                "y = negativeOne x + arr[two], DO PRINT.",
            ),
            "2",
            chr(3),
            id="index_written_from_input",
        ),
        pytest.param(
            # One line can name ``input`` twice: the index is read first.
            _lines(_ARR_TWO_IS_THREE, "y = input x + arr[input], DO PRINT."),
            "5\n2",
            chr(3),
            id="index_read_before_the_operand",
        ),
        pytest.param(
            CONSTANTS + "\n\nx = negativeOne x + one, DO PRINT.\n",
            "",
            "\x01",
            id="blank_lines_are_skipped",
        ),
    ],
)
def test_output(program: str, stdin: str, expected: str) -> None:
    assert run_program(program, stdin) == expected


def test_sparse_register_and_array_lookups_return_zero(monkeypatch) -> None:
    """Absent names and cells are semantic zeroes, not stored entries."""
    machine = _Machine(
        "seen = absent x + missing[lineNumber], NOT PRINT.\n"
        "seen = absent x + a[lineNumber], NOT PRINT.",
        ScriptedIO(),
    )
    machine.state = (1, (("x", 4),), (("a", ((1, 9), (3, 7))),))
    saved = machine.state
    machine.step()
    machine.step()
    assert machine.registers == {"x": 4, "seen": 0}
    assert machine.arrays == {"a": {1: 9, 3: 7}}
    assert saved[1] == (("x", 4),)

    from esolangs.languages.collatz_multiverse import interpreter
    from tests.support.prepared_support import check_image_reuse

    check_image_reuse(
        "Collatz Multiverse",
        "a = negativeOne x + lineNumber, DO PRINT.",
        interpreter,
        "_prepare_source",
        monkeypatch,
        cases=(("", "\x01"),) * 3,
    )


def test_input_cannot_be_assigned() -> None:
    """``input`` is read-only; assigning to it is a malformed program."""
    message = "input cannot be redefined"
    program = "input = negativeOne x + negativeOne, NOT PRINT."
    with pytest.raises(ValueError, match=re.escape(message)) as caught:
        run(program, ScriptedIO("5"))
    assert str(caught.value) == message


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        ("this is not a valid line at all", "malformed line"),
        ("foo = 3 x + one, NOT PRINT.", "malformed line"),
        ("input = two x + three, DO PRINT.", "input cannot be redefined"),
    ],
)
def test_malformed_cases_agree_on_unreachable_lines(bad: str, message: str) -> None:
    """All three documented malformed cases are rejected, even past a jump."""
    with pytest.raises(ValueError, match=message):
        run(f"lineNumber = x x + arr, DO PRINT.\n{bad}", ScriptedIO("5"))


@pytest.mark.parametrize(
    "program",
    [
        "x = 3 x + 1, DO PRINT.",
        "x = y x + 3, DO PRINT.",
        "x = y x + z.",
        "x = y x + z, MAYBE PRINT.",
        "hello world",
    ],
)
def test_malformed(program: str) -> None:
    with pytest.raises(ValueError, match="malformed"):
        run_program(program)


def test_input_running_out_raises_eof() -> None:
    from .oracle_checks import check_raw_collatz_multiverse

    check_raw_collatz_multiverse()
    with pytest.raises(EOFError):
        run_program("x = negativeOne x + input, NOT PRINT.", "")


class TestStepMachine:
    def test_step_tracks_registers_and_pointer(self) -> None:
        machine = _Machine("x = negativeOne x + negativeOne, DO PRINT.", ScriptedIO())
        assert (machine.ip, machine.registers) == (1, {"negativeOne": -1})
        machine.step()  # x = 0*(-1)+(-1) = -1, printed as a byte
        assert machine.io.getvalue() == "\xff"
        assert machine.registers == {"negativeOne": -1, "x": -1}
        assert machine.halted
        machine.step()  # stepping a halted machine is a no-op
        assert machine.ip == 2

    def test_snapshot_carries_the_array_cells(self) -> None:
        """A populated array reaches the snapshot, and distinguishes states."""
        program = _lines(
            "arr[negativeOne] = negativeOne x + one, NOT PRINT.",
            "arr[one] = negativeOne x + one, NOT PRINT.",
        )
        machine = _Machine(program, ScriptedIO())
        seen = [machine.snapshot()]
        while not machine.halted:
            machine.step()
            seen.append(machine.snapshot())

        assert machine.arrays == {"arr": {-1: 1, 1: 1}}
        assert hash(seen[-1]) is not None
        assert seen[-1] != seen[0]
        assert len(set(seen)) == len(seen)


class TestContract(EmptyProgramContract, SnapshotContract, CycleContract):
    """The shared empty-program shape, with this language's data."""

    run = staticmethod(run_program)
    machine = staticmethod(machine_factory(_Machine, ScriptedIO))
    stepping_program = "x = y x + z, DO PRINT."
    halting_program = "x = y x + z, DO PRINT."
    # A line that jumps to itself, so the state repeats rather than advancing.
    looping_program = (
        "z = z x + z, NOT PRINT.\nlineNumber = lineNumber x + z, NOT PRINT."
    )


_TWO_INPUTS = "x = x x + input, NOT PRINT.\nx = input x + input, DO PRINT."


def test_a_rejected_operand_does_not_advance_on_retry() -> None:
    lang = Language("Collatz Multiverse")
    dbg = lang.make_debugger(_TWO_INPUTS, stdin="3 20 bad 21 3")
    dbg.step()
    with pytest.raises(ArgumentError, match="got 'bad'") as caught:
        dbg.step()
    first = caught.value
    assert first.observation == dbg.observation
    result = dbg.observation
    assert (result.output, result.input_position, result.input_reads, result.steps) == (
        "",
        8,
        3,
        1,
    )
    pending = ((20,), "input must be an integer, got 'bad'")
    assert dbg.snapshot()[-1] == pending
    workspace = _capture_workspace(dbg.vm).parts[2]
    assert workspace.kind == "pending_input"
    assert workspace.values == (2, *pending)

    original_notes = tuple(first.__notes__)
    first.add_note("first observer only")
    second = Debugger(dbg.vm)
    with pytest.raises(ArgumentError, match="got 'bad'") as retried:
        second.step()
    assert retried.value is not first
    assert tuple(retried.value.__notes__) == original_notes
    assert retried.value.observation == second.observation
    assert second.observation.steps == 0
    assert first.observation == result
    assert (second.ip, second.observation.input_reads) == (2, 3)
    assert second.snapshot()[-1] == pending
    control = lang.run(
        _TWO_INPUTS, stdin="3 20 5", limits=ExecutionLimits(max_steps=2)
    ).unwrap()
    assert (control.output, control.input_reads, control.steps) == ("A", 3, 2)


def test_an_existing_operand_survives_an_eof_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lang = Language("Collatz Multiverse")
    dbg = lang.make_debugger(_TWO_INPUTS, stdin="3 20")
    dbg.step()
    for attempts in (1, 2):
        with pytest.raises(InputExhaustedError):
            dbg.step()
        assert (dbg.observation.input_reads, dbg.observation.input_past_end) == (
            2,
            attempts,
        )
        assert dbg.snapshot()[-1] == ((20,), None)

    class ReadBecomesAvailable(ScriptedIO):
        attempts = 0

        def input_num(self, prompt: str = "Input: ") -> int:
            self.attempts += 1
            if self.attempts == 3:
                raise EOFError
            return super().input_num(prompt)

    port = ReadBecomesAvailable("3 20 5")
    machine = _Machine(_TWO_INPUTS, port)
    machine.step()
    with pytest.raises(EOFError):
        machine.step()
    machine.step()
    assert machine.halted
    assert port.getvalue() == "A"
    assert port.attempts == 4

    write = ScriptedIO._write

    def check(accepted: str) -> None:
        attempts = []

        def refuse(io: ScriptedIO, value: object) -> None:
            attempts.append(value)
            if len(attempts) == 1:
                write(io, accepted)
                raise HaltError("sink unavailable")
            write(io, value)

        data = "3 20 5 99"
        expected = lang.run(
            _TWO_INPUTS, stdin=data, limits=ExecutionLimits(max_steps=2)
        ).unwrap()
        with monkeypatch.context() as patch:
            patch.setattr(ScriptedIO, "_write", refuse)
            dbg = lang.make_debugger(_TWO_INPUTS, stdin=data)
            with pytest.raises(HaltError, match="sink unavailable"):
                dbg.run(limits=ExecutionLimits(max_steps=2))
            assert (dbg.ip, dbg.observation.steps, dbg.observation.input_reads) == (
                2,
                1,
                3,
            )
            assert dbg.observation.output == accepted
            assert dbg.run(limits=ExecutionLimits(max_steps=2)) == "halted"
            assert dbg.observation == expected
            assert attempts == (["A"] if accepted else ["A", "A"])

    for accepted in ("", "A"):
        check(accepted)
