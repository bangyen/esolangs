"""Unit tests for the Back interpreter."""

import gzip
import subprocess
import sys
from functools import partial
from pathlib import Path
from typing import ClassVar

import pytest

from esolangs.languages.back import interpreter as native
from esolangs.languages.back.interpreter import _Machine as Back
from esolangs.languages.back.interpreter import run
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import run_until_halt_or_growth
from tests.interpreters.contract import CycleContract, SnapshotContract
from tests.interpreters.runner import run_printing
from tests.support.prepared_support import check_image_reuse
from tests.support.raises import raises_message
from tests.support.vm_support import assert_rejected_output_retry

run_and_capture = partial(run_printing, run)


class TestBack:
    @pytest.mark.medium
    def test_grid_file_terminators_and_blank_rows(self, tmp_path: Path) -> None:
        message = "Back program cannot be empty"
        with raises_message(ValueError, message):
            run_and_capture(["\n"])
        with raises_message(ValueError, message):
            run_and_capture(["   ", "\t"])

        path = tmp_path / "grid"
        row = b"+*>>-<+"
        column = b"\\*\n+\n*\n>\n>\n-\n<\n+"
        for source, output in (
            (row, b"Tape: 0 [0] 1\nDirection: right"),
            (row + b"\n", b"Tape: 0 [0] 1\nDirection: right"),
            (gzip.compress(row + b"\r\n", mtime=0), b"Tape: 0 [0] 1\nDirection: right"),
            (column + b"\n\n", b"Tape: 0 0 [1] 1\nDirection: right"),
            (column + b"\n  \n", b"Tape: 0 [0] 1\nDirection: right"),
            (b"", None),
            (b"  \n", None),
        ):
            path.write_bytes(source)
            for args, error_status in (
                (["esolangs", "run", "Back"], 2),
                ([native.__name__], 1),
            ):
                result = subprocess.run(
                    [sys.executable, "-m", *args, str(path)],
                    input=b"",
                    capture_output=True,
                    check=False,
                    timeout=5,
                )
                if output is None:
                    assert (result.returncode, result.stdout) == (error_status, b"")
                    assert message.encode() in result.stderr
                else:
                    assert (result.returncode, result.stdout, result.stderr) == (
                        0,
                        output,
                        b"",
                    )


class TestStepMachine:
    def test_step_tracks_beam_tape_and_direction(self, monkeypatch) -> None:
        machine = Back(["-*"], ScriptedIO())
        assert (machine.row, machine.col, machine.a, machine.b) == (0, 0, 0, 1)
        assert machine.tape == (0,)
        machine.step()  # - flips the current bit
        assert machine.tape == (1,)
        before = machine.workspace_snapshot()
        machine.step()  # * halts the beam
        stopped = machine.workspace_snapshot()
        assert stopped.parts[:6] == before.parts[:6]
        assert stopped.parts[6:8] == (True, False)
        assert machine.halted
        assert machine.io.getvalue() == ""  # the dump is the next step's
        machine.step()  # the post-halt step prints the tape
        assert machine.io.getvalue() == "Tape: [1]\nDirection: right"
        dumped = machine.workspace_snapshot()
        assert dumped.parts[:7] == stopped.parts[:7]
        assert dumped.parts[7] is True
        machine.step()  # stepping again is a no-op; the dump fires once
        assert machine.io.getvalue() == "Tape: [1]\nDirection: right"
        assert machine.row == 0

        assert_rejected_output_retry(
            "Back",
            "->*",
            "Tape: 1 [0]\nDirection: right",
            "Tape: 1 [0]\nDirection: right",
            prefix=3,
            monkeypatch=monkeypatch,
            unchanged_if_unwritten=True,
            following_writes=(),
        )

    def test_moving_left_from_cell_zero_grows_the_tape_left(self) -> None:
        """``<`` at the leftmost cell adds a zero cell there, not an underflow."""
        machine = Back(["-<-*"], ScriptedIO())
        machine.step()  # "-" flips the start cell
        machine.step()  # "<" grows a new cell 0 and lands on it
        assert (machine.cell, machine.tape) == (0, (0, 1))
        machine.step()  # "-" flips the new cell, not the start cell
        assert machine.tape == (1, 1)

    def test_left_of_zero_and_back_keeps_both_cells(self) -> None:
        """The grown cell is distinct from the start cell, and both dump."""
        assert run_and_capture(["-<<>>-*"]) == "Tape: 0 0 [0]\nDirection: right"
        assert run_and_capture(["-<>*"]) == "Tape: 0 [1]\nDirection: right"

    def test_moving_right_grows_the_tape_only_at_its_end(self) -> None:
        """``>`` appends a cell when it steps past the last one, once."""
        machine = Back([">>*"], ScriptedIO())
        assert machine.tape == (0,)
        machine.step()  # past the end: the tape grows
        assert machine.tape == (0, 0)
        machine.step()  # past the new end: it grows again
        assert machine.tape == (0, 0, 0)

        # Re-entering a cell that already exists leaves the tape alone.
        revisit = Back(["><>*"], ScriptedIO())
        revisit.step()  # ">" grows to two cells
        assert revisit.tape == (0, 0)
        revisit.step()  # "<" back to cell 0
        revisit.step()  # ">" onto the cell that already exists
        assert revisit.tape == (0, 0), "no cell appended for known ground"


def _machine(code: object) -> object:
    return Back(code, ScriptedIO())


class TestContract(SnapshotContract, CycleContract):
    """The shared shapes, with this language's own programs."""

    machine = staticmethod(_machine)
    stepping_program: ClassVar[list[str]] = ["-*"]
    halting_program: ClassVar[list[str]] = ["-*"]
    looping_program: ClassVar[list[str]] = ["-"]


@pytest.mark.medium
def test_the_heading_is_part_of_the_code_position(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Back's position is (row, col, a, b): two visits to one square
    # travelling different ways are not the same point in the program.
    machine = Back([">"], ScriptedIO())
    assert isinstance(machine.ip, tuple)
    assert len(machine.ip) == 4
    assert run_until_halt_or_growth(machine) is False
    from .oracle_checks import check_raw_back

    check_raw_back()
    check_image_reuse(
        "Back",
        "-*\n ",
        native,
        "_prepare_grid",
        monkeypatch,
        cases=(("", "Tape: [1]\nDirection: right"),) * 3,
    )
