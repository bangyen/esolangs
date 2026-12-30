"""INTERCAL through the shared API, CLI and machinery."""

from pathlib import Path

import pytest

import esolangs
from tests.support.cli_support import call_main, run_cli
from tests.support.witness_tables import witnesses


def test_describe_shows_the_equal_width_answers(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The answers are one width; the old zero ``"_\\n"`` once split its line."""
    out = call_main(["describe", "INTERCAL"], capsys)
    assert "answer: printed output (I for 0, V for 1)" in out


@pytest.mark.medium
def test_cli_feeds_stdin_to_handwritten_source(tmp_path: Path) -> None:
    path = tmp_path / "program.i"
    path.write_text("PLEASE WRITE IN .1\nDO READ OUT .1\nDO GIVE UP")
    result = run_cli("run", "INTERCAL", str(path), stdin="FOUR TWO\n")
    assert (result.returncode, result.stdout, result.stderr) == (0, "XLII\n", "")


@pytest.mark.parametrize("width", [1, 40])
def test_intercal_layout_candidates_answer_every_row(width: int) -> None:
    for inputs in range(1, 4):
        for table in witnesses(inputs):
            program = esolangs.generate("INTERCAL", table, width=width)
            assert all(
                program.evaluate(list(map(int, f"{row:0{inputs}b}"))).answer == bit
                for row, bit in enumerate(table)
            )
