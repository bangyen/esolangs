"""What the CLI suites share: the examples directory, a bound, and both streams."""

import shlex
import subprocess
import sys
from dataclasses import replace
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pytest

from esolangs.cli import main
from esolangs.registry import LANGUAGES, Catalog, _table
from esolangs.registry._contracts import InputShape
from tests.support.reference import REFERENCE

PACKAGE = Path(__file__).resolve().parents[2] / "src/esolangs"


#: The bound a test gives a program it expects to *not finish*.  These
#: assert an exit code or a message, never an elapsed time, so the value is
#: only how long the suite sits still waiting for the alarm -- the runs it
#: is used on (`+[]`, and 123 on a row it answers by looping) are already
#: looping when the clock starts.  The floor is the slowest *halting* run,
#: which would be misread as a loop if cut short; measured across this
#: suite's corpus that is 0.296s, and these programs do not halt at all.
_LOOPS = "0.5"


def _program(tmp_path: Path, source: str) -> str:
    """Write ``source`` to a file and return its path."""
    path = tmp_path / "prog.b"
    path.write_text(source)
    return str(path)


def call_both(
    args: list[str], capsys: pytest.CaptureFixture[str], stdin: str = ""
) -> tuple[str, str]:
    """Run ``main`` and return both streams."""
    with (
        patch.object(sys, "argv", ["esolangs", *args]),
        patch.object(sys, "stdin", StringIO(stdin)),
    ):
        main()
    captured = capsys.readouterr()
    return str(captured.out), str(captured.err)


def _failure(
    args: list[str],
    capsys: pytest.CaptureFixture[str],
    code: int = 2,
    stdin: str = "",
) -> tuple[str, str]:
    """Run a command that must exit with ``code``; return both streams."""
    with pytest.raises(SystemExit) as caught:
        call_both(args, capsys, stdin)
    assert caught.value.code == code
    captured = capsys.readouterr()
    return captured.out, captured.err


def _refused(
    command: str, tmp_path: Path, capsys: pytest.CaptureFixture[str], stdin: str = ""
) -> str:
    """Run shell-quoted ``command``, which must exit 2; return its stderr.

    A ``prog:SRC`` word stands for a program file holding SRC.
    """
    args = [
        _program(tmp_path, word[5:]) if word.startswith("prog:") else word
        for word in shlex.split(command)
    ]
    return _failure(args, capsys, stdin=stdin)[1]


def run_cli(*args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "esolangs.cli", *args],
        capture_output=True,
        text=True,
        input=stdin,
        check=False,
    )


def call_main(
    args: list[str], capsys: pytest.CaptureFixture[str], stdin: str = ""
) -> str:
    """Run main and return stdout; call_both retains stderr too."""
    return call_both(args, capsys, stdin)[0]


def scoped_input_shape(monkeypatch: pytest.MonkeyPatch, shape: InputShape) -> str:
    """Make the CLI's catalog the reference language alone, reading ``shape``.

    For a shape the CLI spells out that no registered language has yet, so
    its words are still checked; returns the language's name.
    """
    original = LANGUAGES[REFERENCE]
    contract = replace(original.contract, input_shape=shape)
    monkeypatch.setattr(
        _table, "CATALOG", Catalog([replace(original, contract=contract)])
    )
    return original.name
