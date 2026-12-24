r"""Tests for the ``_@/"`` interpreter and its generated walks."""

import itertools
import random

import pytest

from esolangs.exceptions import InputExhaustedError
from esolangs.generation.grid import grid_area
from esolangs.generation.machine import machine
from esolangs.generation.projection import named_orders, read_at
from esolangs.languages.at_slash_quote.generator import _blocks, at_slash_quote
from esolangs.languages.at_slash_quote.interpreter import (
    _Machine,
    _prepare_tile,
    run,
)
from esolangs.languages.at_slash_quote.walk import walked
from esolangs.runtime.io import ScriptedIO
from esolangs.runtime.randomness import FirstDraw
from esolangs.vm import run_until_halt_or_all_branches_cycle, run_until_halt_or_cycle

_TRUTH_MACHINE = ",1.|^'`\\`\n .   `   `\n     `   `\n      ` `"


def _machine(code: str, stdin: str = "") -> _Machine:
    return _Machine(_prepare_tile(code.split("\n")), ScriptedIO(stdin))


def _out(code: str, stdin: str = "", turn: int = 0) -> str:
    io = ScriptedIO(stdin)
    run(code.split("\n"), io, FirstDraw(turn))
    return io.getvalue()


def test_page_examples() -> None:
    assert _out("4._") == "4"
    io = ScriptedIO("hi\n")
    with pytest.raises(InputExhaustedError):
        run([",."], io)
    assert io.getvalue() == "hi\n"


@pytest.mark.parametrize(("stdin", "printed"), [("0", "0"), ("1", "1.....")])
def test_truth_machine_as_printed(stdin: str, printed: str) -> None:
    """It prints its own ``.`` after the 1, and has no ``_`` to stop on 0."""
    machine = _machine(_TRUTH_MACHINE, stdin)
    for _ in range(300):
        machine.step()
    assert not machine.halted
    output = machine.io.getvalue()
    assert output == printed if stdin == "0" else output.startswith(printed)


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("`x\n ~\n  ^\n   .\n    _", "~"),  # the IP turns and runs diagonally
        ("^._", "."),
        ("~~^._\nx", "x"),
        ("~~~~~~~~^._", "~"),  # eight turns are a full circle
        ("~~/.^._\nx", "x~"),
        ("~\\^._\nx", "x"),  # executes the ~ under the DP for a second turn
        ("a|^._", "|"),
        ("'_4~~^._\n5", "5"),
        ("xyz._", "x"),
    ],
)
def test_commands(code: str, expected: str) -> None:
    assert _out(code) == expected


def test_equal_cells_turn_the_data_pointer() -> None:
    assert _out(",1|^._\n 0", "1") == "0"
    assert _out(",1|^._\n 0", "0") == "1"


def test_random_turn() -> None:
    code = "-._\n ^\n  .\n   _"
    assert _out(code, turn=0) == "-"
    assert _out(code, turn=1) == "."


def test_branch_search_covers_both_turns() -> None:
    machine = _machine("-/,")
    root = machine.branching_snapshot()
    straight, turned = machine.branching_successors(root, 2) or ()
    assert (straight[0], turned[0]) == ((1, 0, 0), (1, 0, 1))
    assert machine.branching_successors(root, 1) is None
    (swapped,) = machine.branching_successors(straight, 1) or ()
    assert swapped[2] == {((0, 0), "/"), ((1, 0), "-")}
    assert machine.branching_successors(swapped, 2) is None  # a read
    assert run_until_halt_or_all_branches_cycle(_machine("-_"))
    assert not run_until_halt_or_cycle(_machine("-"))


def test_a_write_changes_one_cell_of_the_plane() -> None:
    assert _out(",~~^._", "q") == ","  # the origin of the tile below


def test_executing_itself_never_ends() -> None:
    assert not run_until_halt_or_cycle(_machine("\\_"))


def test_a_run_across_blank_tiles_is_a_cycle() -> None:
    assert not run_until_halt_or_cycle(_machine("x "))


@pytest.mark.parametrize("code", ["", "\n\n"])
def test_empty_program(code: str) -> None:
    with pytest.raises(ValueError, match="cannot be empty"):
        run(code.split("\n"), ScriptedIO())


def _shared(table: str) -> str:
    """Return the outputs when a write shows in every tile."""
    tile = _prepare_tile(at_slash_quote(table).split("\n"))
    n = len(table).bit_length() - 1
    answers = []
    for bits in itertools.product("01", repeat=n):
        machine = _Machine(tile, ScriptedIO("".join(bits)))
        while not machine.halted:
            machine.step()
            rows = [list(row) for row in machine.tile]
            for (x, y), char in machine.cells.items():
                rows[y % len(rows)][x % len(rows[0])] = char
            machine.tile = tuple(map("".join, rows))
            machine._cells.clear()
        answers.append(machine.io.getvalue())
    return "".join(answers)


@pytest.mark.medium
def test_answers_do_not_depend_on_where_a_write_shows() -> None:
    rng = random.Random(1)
    tables = [f"{value:0{1 << n}b}" for n in (1, 2) for value in range(1 << (1 << n))]
    tables += ["".join(rng.choices("01", k=1 << n)) for n in (3, 4, 5, 6)]
    tables.append("".join("011010"[row.bit_count()] for row in range(32)))
    live = "".join(rng.choices("01", k=32))
    tables += ["0" * 32 + live, live + "1" * 32, "1" * 32 + tables[-1]]
    tables.append("".join(rng.choices("01", k=128)))
    for table in tables:
        assert _shared(table) == table


@pytest.mark.parametrize("n", [3, 4, 5, 7])
def test_the_block_walk_answers_every_row(n: int) -> None:
    """Every path ends on its own cell, with inputs ignored around the reads."""
    rng = random.Random(n)
    table = "".join(rng.choices("01", k=1 << n))
    used = [1, *range(3, n + 2)]
    code = _blocks(table, used, n + 3)
    assert len(code.split("\n")[0]) == (1 << n - 1) + 14 * n - 5 + 3
    for row in range(1 << n):
        digits = ["1"] * (n + 3)
        for stream, digit in zip(used, f"{row:0{n}b}", strict=True):
            digits[stream] = digit
        assert _out(code, "".join(digits)) == table[row]


def test_a_constant_half_is_folded_from_five_inputs() -> None:
    rng = random.Random(2)
    for n, rows_wide in ((4, 52), (5, 71), (6, 97)):
        live = "".join(rng.choices("01", k=1 << (n - 1)))
        for table in (live + "0" * len(live), "1" * len(live) + live):
            assert at_slash_quote(table).index("\n") == rows_wide
            for row in range(1 << n):
                assert _out(at_slash_quote(table), f"{row:0{n}b}") == table[row]


def test_the_state_walk_takes_its_inputs_in_any_order() -> None:
    """Reads that climb back, with ignored inputs before, between and after."""
    for used, n in (([0, 1, 2, 3], 4), ([1, 2, 4, 5], 7), ([0, 2, 3], 5)):
        half = len(used) // 2
        table = "".join(
            str(
                int(
                    any(
                        bits[a] & bits[b]
                        for a, b in zip(used, used[half:], strict=False)
                    )
                )
            )
            for bits in itertools.product((0, 1), repeat=n)
        )
        for order in named_orders(used):
            found = machine(read_at(table, order[::-1], n))
            assert found is not None
            code = walked(found, order, n)
            for row in range(1 << n):
                assert _out(code, f"{row:0{n}b}") == table[row], (order, row)


def test_two_numbers_are_read_in_step() -> None:
    table = "".join(str(int((row >> 6) & row & 63 != 0)) for row in range(1 << 12))
    code = at_slash_quote(table)
    assert grid_area(code) == 888
    for row in (0, 65, 2080, 4095):
        assert _out(code, f"{row:012b}") == table[row]
