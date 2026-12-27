"""BFStack through the shared API, CLI and machinery."""

from typing import Any
from unittest.mock import patch

import pytest

import esolangs.debugger as debugger_api
from tests.support.input_convention import assert_echoes_a_newline
from tests.support.reference import REFERENCE
from tests.support.screen_support import audit
from tests.support.screen_support import resource_corpus as corpus


def test_cli_echoes_a_surrogate_to_a_text_stdout(tmp_path: Any) -> None:
    """An in-process StringIO took "\\ud800" escaped after round 9.

    Compared as bytes: a surrogate in a failure report crashes xdist.
    """
    import io
    import sys
    from io import StringIO

    from esolangs.cli import main

    path = tmp_path / "p.txt"
    path.write_text(",.")
    out = io.StringIO()
    with (
        patch.object(sys, "argv", ["esolangs", "run", "BFStack", str(path)]),
        patch.object(sys, "stdin", StringIO("\ud800")),
        patch.object(sys, "stdout", out),
    ):
        main()
    assert out.getvalue().encode("utf-8", "surrogatepass") == b"\xed\xa0\x80"


class TestEdges:
    """The bounds and the slot arithmetic, pinned where they turn over."""

    def test_bounds_around_the_first_cell(self) -> None:
        """``stdin`` defaults to nothing; the cell past the end is absent."""
        dbg = debugger_api.make_debugger(REFERENCE, ",")
        with pytest.raises(EOFError):
            dbg.step()
        # One past the end, where a widened bound indexes out of range
        # instead of reporting the cell does not exist yet.
        dbg = debugger_api.make_debugger(REFERENCE, "+")
        history = dbg.watch_cell(1)
        dbg.step()
        assert history == [None]
        dbg = debugger_api.make_debugger(REFERENCE, "+")
        dbg.break_on_cell(1, 0)
        dbg.run()
        assert dbg.halted

    def test_watching_and_breaking_below_the_top(self) -> None:
        """Slot 1 is the second value down, not the bottom of the stack."""
        dbg = debugger_api.make_debugger("BFStack", ">+>++>+++")
        history = dbg.watch_stack(1)
        dbg.run()
        assert dbg.stack == [1, 2, 3]
        assert history[-1] == 2

        dbg = debugger_api.make_debugger("BFStack", ">+>++>+++")
        dbg.break_on_stack(1, 2)
        dbg.run()
        assert not dbg.halted
        assert dbg.stack[-2] == 2

    def test_watching_the_slot_just_past_the_stack_is_absent(self) -> None:
        dbg = debugger_api.make_debugger("BFStack", ">+")
        history = dbg.watch_stack(1)
        dbg.step()
        dbg.step()
        assert history == [None, None]


def test_character_input_preserves_newline() -> None:
    assert_echoes_a_newline("BFStack", ",.")


def _bounds(profile: dict[str, Any]) -> None:
    """The construction bounds the resource audit holds this generator to."""
    n, units = profile["inputs"], profile["source_units"]
    commands = profile["worst_row_commands"]
    memory = profile["peak_memory_cells"]
    stack = profile["peak_stack_items"]
    # Prefix arms cost <100 each. The <=8-bit leaf normalizes <=8
    # bytes, adds <=255 weights and visits <=256 cascade guards;
    # even charging 256 iterations for every final byte loop fits 8192.
    assert commands <= 100 * n + 8192
    assert memory == 0
    # A code for each two rows and a marker between groups of them, or the answer,
    # a code, an index or sentinel; the 0 under them and the input over them.  A
    # shared read has a header between leaves, at most 2**(n-1) - 1, and a pass value.
    groups = 1 << max(0, n - 3) // 2
    assert stack <= max(4, 2**n // 2 + max(groups - 1, 2 ** (n - 1)) + 2)
    # Each eight-bit cascade nests one loop per listed row, plus its
    # outer loop and payload; each prefix branch adds one live loop.
    assert profile["peak_control_stack_items"] <= max(n - 8, 0) + 2 ** min(n, 8) + 2
    assert profile["peak_integer_bits"] <= max(8, units.bit_length())
    assert profile["peak_machine_bits"] <= (
        8 * 4 + (max(n - 8, 0) + 2 ** min(n, 8) + 3) * units.bit_length()
    )


@pytest.mark.medium
def test_resource_bounds() -> None:
    """The resource audit counts a UTF-8 byte per source unit."""
    result = audit("BFStack", 8, corpus(8)["dense"], _bounds)
    assert result["source_utf8_bits"] == 8 * result["source_units"]
