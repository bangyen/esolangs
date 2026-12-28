"""collatz_multiverse generator tests."""

import random

import pytest

import esolangs
from esolangs.generation.wrap import balance_score
from esolangs.languages.collatz_multiverse import generator as boolean
from esolangs.languages.collatz_multiverse.generator import (
    _cm_constant_program,
    _cm_layout,
)
from tests.generators.boolean_runners import _runner, assert_runner_rows
from tests.support.event_io import ReadFirstIO, count_steps

run_collatz_multiverse = _runner("collatz_multiverse", newline=True)


class TestCollatzMultiverse:
    @pytest.mark.parametrize("n", [4, 5, 6])
    @pytest.mark.medium
    def test_sampled_wider_tables(self, n: int) -> None:
        """Every row of sampled tables, with ignored inputs among them."""
        rng = random.Random(n)
        for _ in range(4):
            table = "".join(rng.choice("01") for _ in range(2**n))
            # An ignored first input, so the essential projection is exercised.
            for shape in (table, table[: 2 ** (n - 1)] * 2):
                program = boolean.collatz_multiverse(shape)
                assert_runner_rows(run_collatz_multiverse, program, shape)

    @pytest.mark.parametrize("n", [5, 8, 10])
    def test_narrow_renaming_preserves_larger_decoders(self, n: int) -> None:
        rng = random.Random(20260930 + n)
        for table in (
            "".join(str(row.bit_count() & 1) for row in range(2**n)),
            "".join(rng.choice("01") for _ in range(2**n)),
        ):
            for width in (1, 29, 40, 80):
                program = boolean.collatz_multiverse(table, width)
                assert_runner_rows(
                    run_collatz_multiverse,
                    program,
                    table,
                    rows=rng.sample(range(2**n), 12),
                )


def test_cm_constants_print_the_right_value() -> None:
    """The published 110 example and the byte convention cover every byte."""
    for value in range(256):
        program = _cm_constant_program(1, value)
        expected = "A" if value == 110 else chr(value)
        assert run_collatz_multiverse(program, ["0"]) == expected


@pytest.mark.medium
def test_layouts_keep_a_programs_meaning() -> None:
    """Compact and aliased spellings of one program answer alike."""
    original = _cm_constant_program(1, 48)
    spaced = "\n".join("  " + line for line in original.splitlines())
    assert _cm_layout(spaced, max(map(len, original.splitlines()))) == original
    narrowed = _cm_layout(original, len("_=z x+negativeOne,NOT PRINT."))
    assert narrowed.startswith("_=z x+negativeOne,NOT PRINT.\n")
    for source in (original, spaced, narrowed):
        result = esolangs.run("Collatz Multiverse", source, stdin="1").unwrap()
        assert result.output == "0"
        assert result.input_position == 1


def test_balance_accepts_a_supplied_default() -> None:
    """Balancing from a supplied default never scores worse than it."""
    rng = random.Random(4)
    for n in (1, 2, 3, 4, 5):
        for _ in range(6):
            table = format(rng.getrandbits(1 << n), f"0{1 << n}b")
            default = esolangs.generate("Collatz Multiverse", table).source
            balanced = boolean.balance_collatz_multiverse(table, default)
            assert balance_score(balanced) <= balance_score(default), table


def test_balance_improves_the_supplied_default() -> None:
    """Shrink the rendered side without changing the truth table."""
    table = "00000000"
    default = esolangs.generate("Collatz Multiverse", table).source
    balanced = boolean.balance_collatz_multiverse(table, default)

    assert balance_score(balanced)[0] < balance_score(default)[0]
    assert_runner_rows(run_collatz_multiverse, balanced, table)


@pytest.mark.parametrize("n", [3, 5, 8, pytest.param(10, marks=pytest.mark.medium)])
def test_quotient_cells_answer(n: int) -> None:
    """One cell or several, repeated or not, under an ignored input."""
    from esolangs.languages.collatz_multiverse.interpreter import _Machine
    from esolangs.languages.collatz_multiverse.quotients import quotient_cells

    rng = random.Random(n)
    half = f"{rng.getrandbits(1 << (n - 1)):0{1 << (n - 1)}b}"
    tables = (f"{rng.getrandbits(1 << n):0{1 << n}b}", half * 2, "0" * (1 << n))
    for table in tables:
        skip = rng.randrange(n + 1)
        inputs = [i + (i >= skip) for i in range(n)]
        program = quotient_cells(table, n + 1, inputs)
        last = (1 << n) - 1
        picked = range(1 << n) if n <= 5 else (0, last, *rng.sample(range(last), 3))
        for row in picked:
            bits = f"{row:0{n}b}"
            io = ReadFirstIO(" ".join(bits[:skip] + "1" + bits[skip:]), expected=n + 1)
            count_steps(_Machine(program, io), 10_000_000)
            assert io.getvalue() == table[row], row


@pytest.mark.parametrize("n", [5, 8])
def test_pooled_cell_answers(n: int) -> None:
    """The one-cell table whose constants follow the setup, under an ignored input."""
    from esolangs.languages.collatz_multiverse.interpreter import _Machine
    from esolangs.languages.collatz_multiverse.quotients import pooled_cell

    rng = random.Random(n)
    for table in (f"{rng.getrandbits(1 << n):0{1 << n}b}", "0" * (1 << n)):
        skip = rng.randrange(n + 1)
        inputs = [i + (i >= skip) for i in range(n)]
        program = pooled_cell(table, n + 1, inputs)
        last = (1 << n) - 1
        picked = range(1 << n) if n <= 5 else (0, last, *rng.sample(range(last), 5))
        for row in picked:
            bits = f"{row:0{n}b}"
            io = ReadFirstIO(" ".join(bits[:skip] + "1" + bits[skip:]), expected=n + 1)
            count_steps(_Machine(program, io), 10_000_000)
            assert io.getvalue() == table[row], row
