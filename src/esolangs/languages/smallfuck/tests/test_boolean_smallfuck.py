"""Executed tests for the Smallfuck pointer walk, word lookup and state walk."""

import random
from itertools import pairwise

import pytest

import esolangs
from esolangs import run as execute
from esolangs import serialization
from esolangs._bindings import TEMPLATE_CHAR
from esolangs.languages.smallfuck.generator import smallfuck
from esolangs.languages.smallfuck.interpreter import run
from esolangs.languages.smallfuck.lookup import word_lookup
from esolangs.languages.smallfuck.tests.witnesses import resource_tables
from esolangs.languages.smallfuck.walk import walk
from esolangs.registry import LANGUAGES
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import assert_saved_rows, run_filled
from tests.support.witness_tables import dense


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
    return run_filled(run, template, [("x", "*")] * n, row, n)


def test_setters_are_equal_width_and_embedded_once() -> None:
    _check_constants()
    for n in range(1, 8):
        assert smallfuck("01" * (1 << (n - 1))).count(TEMPLATE_CHAR) == n


def test_source_growth_is_linear() -> None:
    # The slack covers a band boundary crossing a level as n grows.
    sizes = [len(smallfuck("0110" * (1 << (n - 2)))) for n in range(2, 13)]
    assert all(right <= 2 * left + 64 for left, right in pairwise(sizes))


@pytest.mark.medium
def test_fresh_setters_lower_the_public_floor() -> None:
    for inputs in (1, 2, 3):
        for value in range(1 << (1 << inputs)):
            table = format(value, f"0{1 << inputs}b")
            template = esolangs.generate("Smallfuck", table, width=1)
            assert max(map(len, template.source.splitlines())) == 1
            for row, expected in enumerate(table):
                bits = [int(bit) for bit in format(row, f"0{inputs}b")]
                source = esolangs.Language("Smallfuck").instantiate(
                    template, bits, width=1
                )
                assert execute("Smallfuck", source).unwrap().output == expected


@pytest.mark.parametrize("restored", [False, True])
def test_narrow_smallfuck_saved_provenance(*, restored: bool) -> None:
    table = "0110"
    template = esolangs.generate("Smallfuck", table, width=1)
    source = (
        serialization.from_json(
            "Smallfuck", serialization.to_json("Smallfuck", template)
        )
        if restored
        else template
    )
    for row, expected in enumerate(table):
        program = esolangs.Language("Smallfuck").instantiate(
            source, [row >> 1, row & 1], width=1, truth_table=table
        )
        assert max(map(len, program.source.splitlines())) == 1
        assert execute("Smallfuck", program).unwrap().output == expected
    with pytest.raises(ValueError, match="does not compute that table"):
        esolangs.Language("Smallfuck").instantiate(source, [0, 1], truth_table="1001")


def test_narrow_smallfuck_preserves_fitting_and_large_execution() -> None:
    for n in (4, 5, 6):
        table = "0110" * (2 ** (n - 2))
        natural = smallfuck(table)
        assert smallfuck(table, 0) == natural
        assert smallfuck(table, len(natural)) == natural
        for row in (0, 1, 2, 3, 2**n - 1):
            bits = [int(bit) for bit in format(row, f"0{n}b")]
            template = esolangs.generate("Smallfuck", table, width=1)
            assert (
                execute(
                    "Smallfuck",
                    esolangs.Language("Smallfuck").instantiate(template, bits),
                )
                .unwrap()
                .output
                == table[row]
            )


def test_smallfuck_matches_a_narrow_layout_without_its_newlines() -> None:
    same_layout = LANGUAGES["Smallfuck"].backend.same_layout
    assert same_layout is not None
    assert same_layout("*>*", "*>\n*", None)
    assert not same_layout("*>*", "*>*<", None)
    assert same_layout("*>\n*<", "*>*<", None)


@pytest.mark.parametrize(
    ("counts", "ignored", "source"),
    [
        (
            "0000000111111",
            (),
            ">>>$[>]$[>]$[>]$[>]$[>]$[>]$[>]$[>]$[>]$[>]$[>]$[>]<<<<<<<<*<*<*<*<*<*",
        ),
        (
            "0101010101",
            (0, 5, 11),
            "$>>>$[>]$[>]$[>]$[>]$>$[>]$[>]$[>]$[>]$[>]$><<<<*<<*<<*<<*<<*",
        ),
        ("1", tuple(range(12)), "$$$$$$$$$$$$>>*"),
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
    # A dropped mark answers the wrong count.
    broken = template.replace("*", "", 1)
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
    assert template.count("[>]") == template.count("[>>>>>>]") == 5
    assert len(template) == 125
    for row in range(1 << n):
        assert _filled(template, row, n) == table[row]
    broken = template.replace("[>>>>>>]", "[>>>>>]", 1)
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
    assert template.count("[") == len(kept)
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
                    assert "[" not in program.source
                    assert "]" not in program.source
                    io = ScriptedIO("7")
                    run(program.source, io)
                    assert io.getvalue() == bit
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
    assert maximum <= 59
    if prefix == 1:  # The attaining table starts with 1.
        assert maximum == 57


def test_five_input_source_size_witness() -> None:
    (table,) = resource_tables(5)
    language = esolangs.Language("Smallfuck")
    program = esolangs.generate("Smallfuck", table)
    assert len(program.source) == 97
    assert_saved_rows(language, program, table, range(len(table)))


@pytest.mark.parametrize(
    ("n", "table", "size"),
    [(8, dense(8), 1278), (10, dense(10), 3239)],
    ids=["n8", "n10"],
)
def test_the_word_lookup_answers_dense_tables(n: int, table: str, size: int) -> None:
    layout = word_lookup(table, n, [*range(n)])
    assert layout is not None
    assert len(layout.source) == size
    for row in range(0, 1 << n, 5):
        assert _filled(layout.source, row, n) == table[row]


def test_unmarked_word_ends_keep_the_suffix_bits_clear() -> None:
    """The fold reads all w cells, so the bits stay past them, marked or not."""
    n = 11  # Words of 32 rows, the last 28 zero, after six prefix bits.
    words = [f"{1 + (i * 7 + i // 15) % 15:04b}" + "0" * 28 for i in range(64)]
    table = "".join(words)
    layout = word_lookup(table, n, [*range(n)])
    assert layout is not None
    rows = range(0, 1 << n, 5)
    assert [_filled(layout.source, r, n) for r in rows] == [table[r] for r in rows]


@pytest.mark.parametrize("dropped", [(0, 6), (3, 7), (4, 5)])
def test_word_lookup_clears_discarded_input_cells(dropped: tuple[int, int]) -> None:
    (word,) = resource_tables(6)
    kept = [i for i in range(8) if i not in dropped]
    table = "".join(
        word[int("".join(f"{row:08b}"[i] for i in kept), 2)] for row in range(256)
    )
    layout = word_lookup(table, 8, kept)
    assert layout is not None
    for row in range(len(table)):
        assert _filled(layout.source, row, 8) == table[row]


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
