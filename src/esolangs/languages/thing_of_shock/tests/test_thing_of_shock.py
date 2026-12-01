"""Tests for the Thing of Shock interpreter, from the page (rev. 204327)."""

import pytest

from esolangs.exceptions import ProgramError
from esolangs.languages.thing_of_shock.interpreter import run
from esolangs.runtime.io import ScriptedIO

#: The page's edge line, its one code example.
_EXAMPLE = "in1 in2 in3 -> out1 out2 out3"


def _output(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def test_the_page_example_connects_every_input_to_every_output() -> None:
    # Three senders at 1 each reach every output: each counts three.
    code = f"{_EXAMPLE}\nin1 in2 in3 = 1\nout1 @ 1\nout2 @ 1\nout3 @ 1\nin1 @ 1"
    assert _output(code) == "3\n3\n3\n0"


def test_the_page_comment_is_ignored() -> None:
    assert _output("#comment\na = 2\na @ 0") == "2"


def test_a_node_in_shock_decrements_each_tick() -> None:
    assert _output("a = 3\na @ 0\na @ 1\na @ 2\na @ 3\na @ 4") == "3\n2\n1\n0\n0"


def test_eureka_leaves_when_the_counter_was_one() -> None:
    # a reaches 1 at tick 2 and sends then: b counts it at tick 3.
    assert _output("a -> b\na = 3\nb @ 2\nb @ 3\nb @ 4") == "0\n1\n0"


def test_edges_are_directed() -> None:
    assert _output("a -> b\nb = 1\na @ 1") == "0"


def test_a_node_in_shock_discards_eureka() -> None:
    # b is at 2 when a sends at tick 0, so the pulse is lost.
    assert _output("a -> b\na = 1\nb = 2\nb @ 1\nb @ 2\nb @ 3") == "1\n0\n0"
    # At 1, b sends and decrements rather than counting a's pulse.
    assert _output("a -> b\na b = 1\nb @ 1") == "0"


def test_a_self_loop_pulses_once() -> None:
    assert _output("a -> a\na = 1\na @ 1\na @ 2") == "0\n0"


def test_two_nodes_in_a_loop_pass_a_pulse_forever() -> None:
    code = "a -> b\nb -> a\na = 1\n" + "\n".join(f"a @ {t}" for t in range(6))
    assert _output(code) == "1\n0\n1\n0\n1\n0"


def test_a_repeated_edge_counts_once() -> None:
    assert _output("a -> b\na -> b\na a -> b b\na = 1\nb @ 1") == "1"


def test_reads_print_in_tick_then_source_order() -> None:
    assert _output("a = 4\nb = 1\na @ 2\nb @ 0\na @ 0") == "1\n4\n2"


def test_no_read_halts_at_once() -> None:
    assert _output("a -> a\na = 1") == ""


@pytest.mark.parametrize(
    "code",
    [
        "a -> b -> c",
        "-> b",
        "a ->",
        "a b",
        "a = 1\na = 2",
        "a = x",
        "a = -1",
        "a @ 1 2",
        "a #b -> c",
        "= -> c",
    ],
)
def test_malformed_lines_raise(code: str) -> None:
    with pytest.raises(ProgramError):
        run(code, ScriptedIO())
