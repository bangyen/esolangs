"""Executed tests for the Fish boolean generator."""

import random

import pytest

import esolangs
from esolangs.generation.projection import input_weights
from esolangs.generation.wrap import balance_score
from esolangs.languages.fish.generator import (
    _column,
    _folded,
    _packed,
    _packed_folded,
    _squared,
    balance_fish,
    fish,
)
from esolangs.languages.fish.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.evaluation import _evaluate
from tests.support.generator_support import (
    assert_saved_rows,
    constant_layouts,
    constant_runs,
    evaluate_generated,
    run_lines,
)
from tests.support.witness_tables import witnesses


def _fish_tables():
    return [table for inputs in (1, 6) for table in witnesses(inputs)]


def _run(table: str, row: int, width: int | None = None) -> tuple[str, int]:
    bits = f"{row:0{len(table).bit_length() - 1}b}"
    return run_lines(run, fish(table, width), bits)


@pytest.mark.medium
@pytest.mark.parametrize("width", [1, 3, 4, 7, 13, 40])
def test_folded_lookup_executes_every_three_input_table(width: int) -> None:
    for table in witnesses(3):
        program = fish(table, width)
        assert max(map(len, program.split("\n"))) <= max(3, width)
        for row, expected in enumerate(table):
            assert _run(table, row, width) == (expected, 3)


@pytest.mark.medium
@pytest.mark.parametrize("table", _fish_tables())
def test_fish_balance_matches_all_power_of_two_folds(table) -> None:
    default = fish(table)
    balanced = balance_fish(table, default)
    n = len(table).bit_length() - 1
    weights, reduced = input_weights(table, n)
    reads = "".join("i68*-$2*+" if weight else "i~" for weight in weights)
    # Folds run past the table's width: it then sits in one row.
    layouts = [default, fish(table, 1)] + [
        _folded(reads, reduced, 1 << exponent)
        for exponent in range(len(reads).bit_length() + 1)
    ]
    # The packed row folds at any width; four of them are balance's candidates.
    assert balance_score(balanced) <= min(map(balance_score, layouts))
    layouts += [_packed_folded(reads, reduced, columns) for columns in range(4, 65)]
    optimum = min(layouts, key=balance_score)
    assert balance_score(balanced)[0] <= 1.05 * balance_score(optimum)[0]
    assert esolangs.generate("Fish", table, balance=True).source == balanced
    assert _evaluate("Fish", balanced, inputs=len(table).bit_length() - 1) == table


def test_packed_programs_execute_seeded_random_tables(monkeypatch) -> None:
    # The witness tables' packed forms lose the race or cancel out; a
    # plain random table's packed row is decoded against _BASE and the
    # complemented bits, and both must hold.
    rng = random.Random(20261024)
    for n in (4, 5, 6):
        for _ in range(3):
            table = "".join(rng.choice("01") for _ in range(1 << n))
            assert _evaluate("Fish", fish(table), inputs=n) == table
    _check_precision_guards(monkeypatch)
    _check_walks()


def test_a_constant_uses_one_column_when_narrow() -> None:
    language = esolangs.Language("Fish")
    for witness in construction_boundaries(language.name)[
        "constant_vertical_to_fold_floor"
    ]:
        table = witness.table()
        for width, first_row in ((2, "v"), (3, ">iv")):
            artifact = language.generate(table, width=width)
            assert artifact.source.splitlines()[0] == first_row
            assert_saved_rows(language, artifact, table, range(len(table)))

    _check_constants()
    assert fish("00", 1) == "v\ni\n~\n0\nn\n;"


def test_the_column_literal_caps_at_225_then_doubles() -> None:
    # f*k reaches 225 in three cells; the next column is a power of two.
    assert _column(211) == (225, "ff*")
    assert _column(225) == (225, "ff*")
    assert _column(226) == (256, "12*2*2*2*2*2*2*2*")


def test_the_last_three_inputs_build_the_divisor() -> None:
    # Random n=8: the high five read raw, one literal takes their 48s and
    # the column off, and the low three square their way to 2**b.
    table = f"{random.Random(1847).getrandbits(256):0256b}"
    line = _squared((1,) * 8, "x" * 32)
    assert line.startswith("i2*i+2*i+2*i+2*i+")
    assert line.index("x") == len(line) - 32
    assert "0gi'/'-:*i'/'-*:*i'/'-*,2%1(n;" in line
    assert _squared((1, 1, 1), "x") == ""
    # Three kept inputs split the row at 8 and keep the eight powers.
    split = _packed((1, 0, 1, 1), "x")
    assert ":8%:@-8," in split
    assert evaluate_generated("Fish", table) == table


def test_the_fold_height_past_225_doubles_from_the_body_length() -> None:
    # 226 rows of code: too many for an a*b literal (cap 225), so the
    # height doubles to 512 and the literal spells it with 2* nine times.
    rows = _folded("r" * 204, "01" * 128, 1).split("\n")
    assert len(rows) == 768
    assert rows.count("") == 270


def _check_constants() -> None:
    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Fish", bit * (1 << n), **options).source
                if not options:
                    assert len(program) == 2 * n + 3
                for steps, written in constant_runs(
                    "Fish",
                    lambda program, io: _Machine(program.splitlines(), io),
                    program,
                    n,
                    bit,
                    limit=2000,
                    token=False,
                    strip=False,
                ):
                    if not options:
                        assert steps == 2 * n + 3
                        assert written <= 7 + (2 * n + 3).bit_length() + n.bit_length()

            for width, source in constant_layouts(
                fish, balance_fish, bit * (1 << n)
            ).items():
                assert max(map(len, source.splitlines())) <= width


def _check_precision_guards(monkeypatch) -> None:
    from esolangs.languages.fish import generator
    from esolangs.languages.fish.generator import _integer_coordinates

    # Force every precision fallback on small tables, including ignored bits.
    monkeypatch.setattr(generator, "_EXACT", 0)
    for table in ("00110110", "01011010", "00000001", "11111110"):
        for options in ({}, {"balance": True}, {"width": 1}, {"width": 3}):
            program = esolangs.generate("Fish", table, **options).source
            assert _evaluate("Fish", program, inputs=3) == table
    # Logical large addresses need only the coordinate prefix, not a huge table.
    for n, columns, row in (
        (53, 1, (1 << 53) - 1),
        (108, 1 << 54, (1 << 108) - 1),
    ):
        prefix = _integer_coordinates("i68*-$2*+" * n, columns)
        io = ScriptedIO(f"{row:0{n}b}")
        machine = _Machine([prefix + "n;"], io)
        while not machine.halted:
            machine.step()
        assert io.getvalue() == str(row // columns)
        assert machine.stack == [row % columns]


def _check_walks() -> None:
    """Two adjacent ones, and runs of ones by threes, at n=10 in characters.

    At n=8 the packed row, 83, takes both.
    """
    for rule, size in (
        (lambda row: row & row >> 1 > 0, 91),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, 100),
    ):
        table = "".join(str(int(rule(row))) for row in range(1024))
        assert len(esolangs.generate("Fish", table).source) == size
        assert evaluate_generated("Fish", table) == table
    # The third of eight inputs is ignored; the rest have two adjacent ones.
    kept = [row >> 6 << 5 | row & 31 for row in range(256)]
    table = "".join(str(int(row & row >> 1 > 0)) for row in kept)
    assert evaluate_generated("Fish", table) == table
