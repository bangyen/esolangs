"""Executed tests for the Smallfuck pointer walk, its branches and the state walk."""

import random
import re
from itertools import pairwise

import pytest

import esolangs
from esolangs import run as execute
from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.projection import input_weights
from esolangs.languages.smallfuck.generator import _branching, smallfuck
from esolangs.languages.smallfuck.interpreter import run
from esolangs.languages.smallfuck.walk import walk
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import run_filled


@pytest.mark.parametrize("n", range(1, 4))
def test_first_eight_tables_through_three_inputs(n: int) -> None:
    """The remaining 248 tables killed no additional mutant."""
    width = 1 << n
    for value in range(min(8, 1 << width)):
        table = f"{value:0{width}b}"
        template = smallfuck(table)
        for row, bit in enumerate(table):
            assert _filled(template, row, n) == bit


def _filled(template: str, row: int, n: int) -> str:
    output = run_filled(run, template, [("x", "*")] * n, row, n)
    return esolangs.read_answer("Smallfuck", output)


def test_setters_are_equal_width_and_embedded_once() -> None:
    _check_constants()
    for n in range(1, 8):
        assert smallfuck("01" * (1 << (n - 1))).count(TEMPLATE_CHAR) == n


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
        for row in (0, 1, 2, 3, 2**n - 1):
            bits = [int(bit) for bit in format(row, f"0{n}b")]
            template = esolangs.generate("Smallfuck", table, width=1)
            output = (
                execute(
                    "Smallfuck",
                    esolangs.Language("Smallfuck").instantiate(template, bits),
                )
                .unwrap()
                .output
            )
            assert esolangs.read_answer("Smallfuck", output) == table[row]


@pytest.mark.parametrize(
    ("counts", "ignored", "source"),
    [
        (
            "0000000111111",
            (),
            ">$[*>]$[*>]$[*>]$[*>]$[*>]$[*>]$[*>]$[*>]$[*>]$[*>]$[*>]$[*>]"
            "<<<<<<<<*<*>*<<*>*<<*>*<<*>*<<*>*<",
        ),
        (
            "0101010101",
            (0, 5, 11),
            "*>$[*]$[*>]$[*>]$[*>]$[*>]$[*]$[*>]$[*>]$[*>]$[*>]$[*>]$[*]"
            "<[*]<<[*]<<[*]<<[*]<<[*]<",
        ),
        ("1", tuple(range(12)), "$$$$$$$$$$$$[*]*"),
    ],
    ids=["majority", "parity-ignoring-three", "one"],
)
def test_symmetric_tables_count_ones_with_the_pointer(
    counts: str, ignored: tuple[int, ...], source: str
) -> None:
    """Majority at n=12 is one flag an input and one step an answer."""
    n = 12
    kept = [i for i in range(n) if i not in ignored]
    table = "".join(
        counts[sum(row >> (n - 1 - i) & 1 for i in kept)] for row in range(1 << n)
    )
    template = smallfuck(table)
    assert template == source
    for row in range(0, 1 << n, 13):
        assert _filled(template, row, n) == table[row]
    # A dropped mark, the first ``*`` outside a clear, answers the wrong count.
    broken = re.sub(r"(?<!\[)\*", "", template, count=1)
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
    template = smallfuck(table)
    assert template.count("[*>]") == template.count("[*>>>>>>]") == 5
    assert len(template) == 158
    for row in range(1 << n):
        assert _filled(template, row, n) == table[row]
    broken = template.replace("[*>>>>>>]", "[*>>>>>]", 1)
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
    template = smallfuck(table)
    for row in range(1 << n):
        assert _filled(template, row, n) == table[row]
    # One step fewer in the walk reads the neighbouring row.
    broken = template.replace("<", "", 1)
    assert any(_filled(broken, row, n) != table[row] for row in range(1 << n))


def _check_constants() -> None:
    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                template = esolangs.generate("Smallfuck", bit * (1 << n), **options)
                for bits in ([0] * n, [1] * n):
                    program = esolangs.Language("Smallfuck").instantiate(template, bits)
                    # One loop clears the slots' cell; no answer is read.
                    flat = program.source.replace("\n", "")
                    assert flat.count("[") <= 1
                    assert "[*]" in flat or "[" not in flat
                    io = ScriptedIO("7")
                    run(program.source, io)
                    assert esolangs.read_answer("Smallfuck", io.getvalue()) == bit
                    assert io.reads == 0
                    assert io.input_char() == ord("7")


@pytest.mark.slow
@pytest.mark.parametrize("prefix", [0, 1])
def test_exhaustive_four_input_source_size(prefix: int) -> None:
    # The default layout is the same as in the registry request. Split
    # the census by its first output bit to stay within the time band.
    start = prefix << 15
    maximum = max(
        len(smallfuck(f"{word:016b}")) for word in range(start, start + 32768)
    )
    assert maximum == 69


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
