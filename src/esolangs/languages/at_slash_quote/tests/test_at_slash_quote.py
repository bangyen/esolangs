r"""Tests for the ``_@/"`` interpreter and its generated walks."""

import itertools
import random

import pytest

import esolangs
from esolangs.exceptions import InputExhaustedError
from esolangs.generation.machine import machine
from esolangs.generation.projection import read_at
from esolangs.languages.at_slash_quote.generator import (
    _climbed,
    _lettered,
    _lettered4,
    _lettered8,
    at_slash_quote,
)
from esolangs.languages.at_slash_quote.interpreter import (
    _Machine,
    _prepare_tile,
    run,
)
from esolangs.languages.at_slash_quote.tests import at_slash_quote_model as model
from esolangs.languages.at_slash_quote.walk import walked
from esolangs.runtime.io import ScriptedIO
from esolangs.runtime.randomness import FirstDraw, Seeded
from esolangs.vm import run_until_halt_or_all_branches_cycle, run_until_halt_or_cycle
from tests.interpreters.oracle_support import broken_copy, generated, match_model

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


@pytest.mark.parametrize("n", [5, 6, 7])
def test_four_rows_answer_as_digits_or_letters(n: int) -> None:
    """Every row is read, and every letter carried, with inputs ignored around.

    The letters' code runs along two rows or four, as :func:`_lettered4` draws it.
    """
    table = "".join(random.Random(n).choices("01", k=1 << n))
    used = [1, *range(3, n + 2)]
    code, digit_code = (f(table, used, n + 3) for f in (_lettered, _climbed))
    four = _lettered4(table, used, n + 3)
    assert four is not None
    assert len(four.split("\n")) == 11
    # Letters the other way round answer other rows.
    letters = "ABCDEFGHIJKLMNOP"
    broken = code.replace(letters, letters[::-1])
    wrong = 0
    for row in range(1 << n):
        digits = ["1"] * (n + 3)
        for stream, digit in zip(used, f"{row:0{n}b}", strict=True):
            digits[stream] = digit
        assert _out(code, "".join(digits)) == table[row]
        assert _out(digit_code, "".join(digits)) == table[row]
        assert _out(four, "".join(digits)) == table[row]
        wrong += _out(broken, "".join(digits)) != table[row]
    assert wrong


def test_two_letter_bands_answer_with_inputs_ignored_around() -> None:
    """The first input picks a band; the race takes the tile from thirteen inputs.

    A handful of rows: the tile only wins at n = 13 and up, and a row takes some
    10 ms.  Flipping the band step's digit swaps the bands, which answers others.
    """
    rng = random.Random(13)
    table = "".join(rng.choices("01", k=1 << 13))
    used = [1, *range(3, 15)]
    code = _lettered8(table, used, 16)
    assert code is not None
    assert len(code.split("\n")) == 15
    shipped = at_slash_quote(table)
    assert len(shipped.split("\n")) == 15
    rows = code.split("\n")
    marker = max(i for i, c in enumerate(rows[6]) if c != " ")
    assert rows[6][marker] == "0"
    rows[6] = rows[6][:marker] + "1" + rows[6][marker + 1 :]
    broken = "\n".join(rows)
    wrong = 0
    for row in [0, (1 << 13) - 1, *rng.sample(range(1 << 13), 6)]:
        digits = ["1"] * 16
        for stream, digit in zip(used, f"{row:013b}", strict=True):
            digits[stream] = digit
        assert _out(code, "".join(digits)) == table[row]
        assert _out(shipped, f"{row:013b}") == table[row]
        wrong += _out(broken, "".join(digits)) != table[row]
    assert wrong


def test_the_state_walk_reads_past_ignored_inputs() -> None:
    """Ignored inputs before, between and after the ones it walks."""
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
        found = machine(read_at(table, used[::-1], n))
        assert found is not None
        code = walked(found, used, n)
        for row in range(1 << n):
            assert _out(code, f"{row:0{n}b}") == table[row], (used, row)


def _seeded(seed: int, source: str, stdin: str, cap: int) -> tuple[str, str]:
    """Run ours on ``seed``'s draws, kinds as ``match_model`` names them."""
    outcome = esolangs.Language('_@/"').run(
        source, stdin=stdin, seed=seed, limits=esolangs.ExecutionLimits(max_steps=cap)
    )
    error = outcome.error
    if error is None:
        kind = "cap" if outcome.completion.kind.value == "periodic" else "ok"
    elif isinstance(error, esolangs.ExecutionBudgetError):
        kind = "cap"
    else:
        kind = "eof" if isinstance(error, EOFError) else "err"
    return kind, outcome.observation.output


def _modeled(seed: int, source: str, stdin: str, cap: int) -> tuple[str, str, int]:
    """Run the model on the same draws: ``-`` turns when ``randbelow(2)`` is 1.

    The third item counts the draws.
    """
    draws, drawn = Seeded(seed), [0]

    def coin() -> bool:
        drawn[0] += 1
        return draws.randbelow(2) == 1

    return *model.run(source, stdin, cap, coin=coin), drawn[0]


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-10) agrees on random, mutated and generated programs.

    ``match_model`` runs ours unseeded, so its corpus holds no ``-``; the
    programs with one run on a shared seed, ours through ``seed=`` and the
    model on the same ``Seeded`` draws.
    """
    examples = ["4._", ",.", _TRUTH_MACHINE, "~~^^^~~~~~~^^\\\\/~~~~~~^^^~~\n ^"]
    corpus = [*model.programs(206378, 1200, examples), *generated('_@/"', 1, 60)]
    # Control: a copy whose `'` skips nothing.
    broken = broken_copy(model, "n = 2", "n = 1")
    kinds = match_model('_@/"', model.run, corpus, 300, control=broken)
    assert min(kinds["ok"], kinds["cap"], kinds["eof"]) > 100
    assert kinds["caught"] > 100
    drew = 0
    for seed, (source, stdin) in enumerate(model.programs(7, 400, examples, coin=True)):
        ours, (*theirs, draws) = (
            _seeded(seed, source, stdin, 300),
            _modeled(seed, source, stdin, 300),
        )
        if (ours[0] == "cap") != (theirs[0] == "cap"):
            ours = _seeded(seed, source, stdin, 3000)
            *theirs, draws = _modeled(seed, source, stdin, 3000)
        theirs = tuple(theirs)
        if ours[0] == theirs[0] == "cap":
            short, long = sorted((ours[1], theirs[1]), key=len)
            assert long.startswith(short), (source, stdin, ours, theirs)
        else:
            assert ours == theirs, (source, stdin, ours, theirs)
        drew += draws > 1
    assert drew > 50
