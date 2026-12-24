"""Covers :mod:`esolangs.languages.six_five.generator`."""

import random
from itertools import permutations

import pytest

import esolangs
from esolangs import run as execute
from esolangs.generation.examples import BOOLEAN_EXAMPLES
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    signed_sums,
)
from esolangs.generation.wrap import _six_five
from esolangs.languages.six_five import generator as boolean
from esolangs.languages.six_five.generator import (
    _LABELS,
    _six_five_const,
    _six_five_packed,
    _six_five_walk,
)
from esolangs.languages.six_five.walk import walked
from esolangs.runtime.io import ScriptedIO
from tests.generators.boolean_runners import _runner
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import assert_constant_output, constant_programs
from tests.support.witness_tables import dense as _dense

run_six_five = _runner("six_five")


def _full(n: int) -> tuple[int, ...]:
    return tuple(1 << n - 1 - i for i in range(n))


@pytest.mark.parametrize("n", range(1, 8))
def test_every_route_answers_every_row(n: int) -> None:
    rng = random.Random(n)
    rules = [
        lambda _: False,
        lambda _: True,
        # Few states whatever n: the loop's own kind.
        lambda row: "11" in f"{row:0{n}b}",
        # The first and last inputs, where there are others, are ignored.
        lambda row: (row & (1 << n - 1) - 1) >> 1 & 5 == 1,
        lambda row: row >> n // 2 < row & (1 << n // 2) - 1,
        lambda _: rng.random() < 0.5,
    ]
    for rule in rules:
        table = "".join("01"[rule(row)] for row in range(1 << n))
        weights, read = input_weights(table, n)
        sums = signed_sums(WeightedLookup(weights, read))
        programs = [
            boolean.six_five(table),
            walked(table, n, 35, _LABELS),
            *(route(_full(n), table) for route in (_six_five_walk, _six_five_packed)),
            *(route(weights, read) for route in (_six_five_walk, _six_five_packed)),
            *(_six_five_walk(summed.weights, summed.outputs) for summed in sums),
        ]
        for program in filter(None, programs):
            for row, bit in enumerate(table):
                assert run_six_five(program, list(f"{row:0{n}b}")) == bit


def test_the_plain_walk_takes_over_past_the_labels(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Past 29 inputs only the walk that needs no label is left."""
    table = _dense(6)
    monkeypatch.setattr(boolean, "signed_sums", lambda _: [])
    assert boolean.six_five(table) == _six_five_packed(_full(6), table)
    monkeypatch.setattr(boolean, "_SIX_FIVE_MAX_LABEL", 11)
    assert boolean.six_five(table) == _six_five_walk(_full(6), table)
    assert _six_five_walk(_full(6), table).count("4") == 0


def test_a_weighted_sum_steps_along_its_answers() -> None:
    """``a < b`` on two numbers of six bits, 3,437 chars as rows two a cell."""
    table = "".join("01"[row >> 6 < row & 63] for row in range(1 << 12))
    program = boolean.six_five(table)
    assert len(program) == 817
    for row in range(5, 1 << 12, 97):
        assert run_six_five(program, list(f"{row:012b}")) == table[row]


def test_the_constant_encoder() -> None:
    assert _six_five_const(5) == "5"
    assert _six_five_const(11) == "65"
    # Below the 5k <= value window: ``6``s, then ``62`` pairs.
    assert _six_five_const(1) == "62"
    assert _six_five_const(7) == "662"


def test_six_five_keeps_an_operand_with_its_command() -> None:
    """``7``/``8`` take the next character, so a break never lands between."""
    program = "657812A"
    for width in range(2, 10):
        for line in _six_five(program, width).split("\n"):
            assert not line.endswith(("7", "8")), f"width {width} split an operand"


def test_six_five_keeps_a_guard_with_the_instruction_it_skips() -> None:
    """``7n`` skips the next *token*, and a newline is one."""
    program = "70621A"
    stdin = BOOLEAN_EXAMPLES["6-5"].stdin
    unwrapped = execute("6-5", program, stdin=stdin).unwrap().output
    for width in range(2, 12):
        assert (
            execute("6-5", _six_five(program, width), stdin=stdin).unwrap().output
            == unwrapped
        )


@pytest.mark.parametrize("table", ["0000", "1111", "0001", "0110"])
def test_generated_routes_execute_halt(table: str) -> None:
    from esolangs.languages.six_five.interpreter import _Machine

    source = boolean.six_five(table)
    for row, answer in enumerate(table):
        stream = ScriptedIO(f"{row:02b}Q")
        machine = _Machine(source, stream)
        last = ""
        while not machine.halted:
            last = machine.toks[machine.ind]
            machine.step()
        assert last == "0" or machine.ind >= len(machine.toks)
        assert stream.getvalue() == answer
        assert stream.input_char() == ord("Q")


def _check_constants() -> None:
    from esolangs.languages.six_five.interpreter import run

    for n, bit, _options, program in constant_programs("6-5", range(1, 13)):
        for row in ("0" * n, "1" * n):
            io = ReadFirstIO(row + "7", expected=n)
            assert_constant_output(run, program, io, bit, n)
            assert io.input_char() == ord("7")


@pytest.mark.parametrize("n", [6, 7, 8])
def test_marked_walk_size(n: int) -> None:
    """Every pair of answers as often as another ships the marked walk."""
    blocks = (
        "".join(f"{pair:02b}" for pair in order)
        for order in random.Random(n).sample([*permutations(range(4))] * 2, 1 << n - 3)
    )
    table = "".join(blocks)
    program = str(esolangs.generate("6-5", table).source)
    assert program == _six_five_packed(_full(n), table)
    for row, bit in enumerate(table):
        assert run_six_five(program, list(f"{row:0{n}b}")) == bit


def test_every_loop_count_answers(monkeypatch: pytest.MonkeyPatch) -> None:
    """Any split between seeking and stepping agrees, and the shipped is shortest."""
    n = 9
    table = _dense(n)
    shipped = len(_six_five_packed(_full(n), table))
    for loops in range(n):
        monkeypatch.setattr(boolean, "_six_five_loops", lambda _, loops=loops: loops)
        program = _six_five_packed(_full(n), table)
        assert len(program) >= shipped
        for row in range(0, 1 << n, 7):
            assert run_six_five(program, list(f"{row:0{n}b}")) == table[row]


def test_marked_walk_stays_within_the_labels() -> None:
    """Loops give way to steps so every walk through 29 inputs has its labels."""
    for inputs in range(1, 29):
        loops = boolean._six_five_loops(inputs)
        assert inputs + loops + boolean._PACKED_LABELS <= boolean._SIX_FIVE_MAX_LABEL
