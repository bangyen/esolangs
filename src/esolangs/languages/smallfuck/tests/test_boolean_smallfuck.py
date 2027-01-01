"""Executed tests for the Smallfuck pointer walk, its branches and the state walk."""

import random
from itertools import pairwise

import pytest

import esolangs
from esolangs import run as execute
from esolangs.generation.projection import input_weights
from esolangs.languages.smallfuck.generator import _branching, smallfuck
from esolangs.languages.smallfuck.interpreter import run
from esolangs.languages.smallfuck.walk import walk
from esolangs.runtime.io import ScriptedIO


@pytest.mark.parametrize("n", range(1, 4))
def test_first_eight_tables_through_three_inputs(n: int) -> None:
    """The remaining 248 tables killed no additional mutant."""
    width = 1 << n
    for value in range(min(8, 1 << width)):
        table = f"{value:0{width}b}"
        program = smallfuck(table)
        for row, bit in enumerate(table):
            assert _filled(program, row, n) == bit


def _filled(program: str, row: int, n: int) -> str:
    """Run ``program`` with the row's bits as the initial tape."""
    io = ScriptedIO(format(row, f"0{n}b"))
    run(program, io)
    return esolangs.read_answer("Smallfuck", io.getvalue())


def test_constants_read_their_inputs_and_answer() -> None:
    _check_constants()


def test_source_growth_is_linear() -> None:
    # The slack covers a band boundary crossing a level as n grows.
    sizes = [len(smallfuck("0110" * (1 << (n - 2)))) for n in range(2, 13)]
    assert all(right <= 2 * left + 64 for left, right in pairwise(sizes))


def test_narrow_smallfuck_preserves_fitting_and_large_execution() -> None:
    for n in (4, 5, 6):
        table = "0110" * (2 ** (n - 2))
        natural = smallfuck(table)
        assert smallfuck(table, 0) == natural
        assert smallfuck(table, len(natural)) == natural
        program = esolangs.generate("Smallfuck", table, width=1)
        for row in (0, 1, 2, 3, 2**n - 1):
            stdin = format(row, f"0{n}b")
            output = execute("Smallfuck", program, stdin=stdin).unwrap().output
            assert esolangs.read_answer("Smallfuck", output) == table[row]


@pytest.mark.parametrize(
    ("counts", "ignored", "size"),
    [
        ("0000000111111", (), 265),
        ("0101010101", (0, 5, 11), 250),
        ("1", tuple(range(12)), 59),
    ],
    ids=["majority", "parity-ignoring-three", "one"],
)
def test_symmetric_tables_count_ones_with_the_pointer(
    counts: str, ignored: tuple[int, ...], size: int
) -> None:
    """A symmetric table at n=12 tallies its ones beside the input read."""
    n = 12
    kept = [i for i in range(n) if i not in ignored]
    table = "".join(
        counts[sum(row >> (n - 1 - i) & 1 for i in kept)] for row in range(1 << n)
    )
    program = smallfuck(table)
    assert len(program) == size
    for row in range(0, 1 << n, 13):
        assert _filled(program, row, n) == table[row]
    # A dropped clear of the run's last cell miscounts a 0.
    broken = program.replace("<*<[<]", "<<[<]", 1)
    assert broken != program or not kept
    if kept:
        assert any(_filled(broken, row, n) != table[row] for row in range(1 << n))


def test_interchangeable_inputs_share_one_weight() -> None:
    """Two classes of five are a digit of six values each."""
    n = 10
    rng = random.Random(110)
    answers = [rng.choice("01") for _ in range(36)]
    # Even inputs count into one digit of six values, odd ones into the other.
    table = "".join(
        answers[6 * (row & 0x2AA).bit_count() + (row & 0x155).bit_count()]
        for row in range(1 << n)
    )
    program = smallfuck(table)
    assert len(program) == 395
    for row in range(1 << n):
        assert _filled(program, row, n) == table[row]
    broken = program.replace("*>*>*>*>*", "*>*>*>*", 1)
    assert broken != program
    assert any(_filled(broken, row, n) != table[row] for row in range(1 << n))


@pytest.mark.parametrize("dropped", [(), (2,), (0, 5)])
def test_dense_tables_index_rows_with_the_pointer(dropped: tuple[int, ...]) -> None:
    """A dense table is one mark a set row."""
    n = 6
    kept = [i for i in range(n) if i not in dropped]
    rng = random.Random(11)
    dense_rows = "".join(rng.choice("01") for _ in range(1 << len(kept)))
    table = "".join(
        dense_rows[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)]
        for row in range(1 << n)
    )
    program = smallfuck(table)
    for row in range(1 << n):
        assert _filled(program, row, n) == table[row]
    # The last step left the program takes, dropped, reads another row.
    steps = [at for at, command in enumerate(program) if command == "<"][-8:]
    assert any(
        _filled(program[:at] + program[at + 1 :], row, n) != table[row]
        for at in steps
        for row in range(1 << n)
    )


def _check_constants() -> None:
    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Smallfuck", bit * (1 << n), **options)
                # Each input's cell is cleared; no answer is read from them.
                assert program.source.replace("\n", "").count("[*]") == n
                for stdin in ("0" * n, "1" * n):
                    io = ScriptedIO(stdin)
                    run(program.source, io)
                    assert esolangs.read_answer("Smallfuck", io.getvalue()) == bit


@pytest.mark.slow
@pytest.mark.parametrize(("prefix", "most"), [(0, 113), (1, 116)])
def test_exhaustive_four_input_source_size(prefix: int, most: int) -> None:
    # The default layout is the same as in the registry request. Split
    # the census by its first output bit to stay within the time band.
    start = prefix << 15
    maximum = max(
        len(smallfuck(f"{word:016b}")) for word in range(start, start + 32768)
    )
    assert maximum == most


@pytest.mark.parametrize("dropped", [(), (0, 6), (3, 7), (6, 7)])
def test_last_inputs_branch_around_ignored_ones(dropped: tuple[int, ...]) -> None:
    """Flags of ignored inputs stand among the steps, the branches and after them."""
    n = 8
    kept = [i for i in range(n) if i not in dropped]
    rows = f"{random.Random(5).getrandbits(1 << len(kept)):0{1 << len(kept)}b}"
    table = "".join(
        rows[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)] for row in range(1 << n)
    )
    layout = _branching(input_weights(table, n))
    assert layout is not None
    assert layout.source.count("[") > len(kept)  # Two inputs or more branch.
    for row in range(1 << n):
        assert _filled(layout.source, row, n) == table[row]


@pytest.mark.medium
def test_the_walk_answers_around_ignored_inputs() -> None:
    small = "0110100000010111"  # Every input matters and few states answer.
    for kept in ([0, 1, 2, 3], [1, 2, 4, 5], [0, 3, 4, 6]):
        n = 4 if kept[-1] == 3 else 7
        table = "".join(
            small[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)]
            for row in range(1 << n)
        )
        layout = walk(table, n, kept)
        assert layout is not None
        for row, answer in enumerate(table):
            assert _filled(layout.source, row, n) == answer, (kept, row)
