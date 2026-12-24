"""Executed tests for the Smallfuck pointer walk and banded-result tree."""

import random
from itertools import pairwise

import pytest

import esolangs
from esolangs import run as execute
from esolangs import serialization
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.debugger import make_vm
from esolangs.generation.anf import anf_coefficients
from esolangs.generation.helpers import in_input_order
from esolangs.generation.requests import TruthTable
from esolangs.languages.smallfuck import _tree
from esolangs.languages.smallfuck import generator as boolean
from esolangs.languages.smallfuck._tree import PAIR, _smallfuck_tree
from esolangs.languages.smallfuck.generator import (
    BAND,
    _paired_roots,
    _smallfuck_ordered,
    smallfuck,
)
from esolangs.languages.smallfuck.interpreter import run
from esolangs.languages.smallfuck.tests.witnesses import resource_tables
from esolangs.languages.smallfuck.walk import walks
from esolangs.registry import LANGUAGES
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import (
    assert_saved_rows,
    assert_shared_program,
    measure_run,
    multiple_tables,
    run_filled,
)
from tests.support.held_walks import two_number_tables
from tests.support.screen_support import corpus
from tests.support.witness_tables import dense, witnesses


@pytest.mark.parametrize("n", range(1, 4))
def test_first_eight_tables_through_three_inputs(n: int) -> None:
    """The remaining 248 tables killed no additional mutant."""
    width = 1 << n
    for value in range(min(8, 1 << width)):
        table = f"{value:0{width}b}"
        template = smallfuck(table)
        for row, bit in enumerate(table):
            assert _filled(template, row, n) == bit


def _banded(table: str) -> str:
    """Return the shortest layout that walks the 4n input cells."""
    return boolean._banded(TruthTable(table)).source


def _filled(template: str, row: int, n: int) -> str:
    return run_filled(run, template, [("x", "*")] * n, row, n)


def test_setters_are_equal_width_and_embedded_once() -> None:
    _check_constants()
    assert len(PAIR[0]) == len(PAIR[1]) == 4
    for n in range(1, 8):
        table = "01" * (1 << (n - 1))
        assert _banded(table).count(TEMPLATE_CHAR) == 4 * n
        assert smallfuck(table).count(TEMPLATE_CHAR) == n


def test_source_growth_is_linear() -> None:
    # The slack covers a band boundary crossing a level as n grows.
    sizes = [len(smallfuck("0110" * (1 << (n - 2)))) for n in range(2, 13)]
    assert all(right <= 2 * left + 64 for left, right in pairwise(sizes))


@pytest.mark.medium
def test_constant_arms_and_banded_results_shrink_the_tree() -> None:
    """Pin the Davio source premium at small arities and execute its mixed term."""
    assert len(_banded("0001")) == 79
    assert sum(len(_banded(f"{value:08b}")) for value in range(256)) == 31620
    assert sum(len(smallfuck(f"{value:08b}")) for value in range(256)) == 5786
    for code in range(256):
        table = f"{code:08b}"
        banded, public = _banded(table), smallfuck(table)
        for row, expected in enumerate(table):
            assert run_filled(run, banded, [PAIR] * 3, row, 3) == expected
            assert _filled(public, row, 3) == expected

    table = multiple_tables()[0]
    template = esolangs.generate("Smallfuck", table)
    assert len(template.source) <= 641
    for row, expected in enumerate(table):
        bits = [int(bit) for bit in format(row, "06b")]
        program = esolangs.Language("Smallfuck").instantiate(template, bits)
        assert (
            execute(
                "Smallfuck", program, limits=esolangs.ExecutionLimits(max_steps=10_000)
            )
            .unwrap()
            .output
            == expected
        )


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


@pytest.mark.medium
def test_shared_residual_executes_within_ledger() -> None:
    table = corpus(8)["tiled"]
    plain, _ = _smallfuck_tree(table, tuple(range(8)))
    assert_shared_program(
        "Smallfuck",
        table,
        plain.source,
        1396,
    )


def test_complemented_shared_arm_contributes_its_constant_first() -> None:
    from esolangs.generation.shared_block import repeated_blocks

    table = "1111011001101111"
    forced, _ = _smallfuck_tree(
        table, tuple(range(4)), shared_blocks=repeated_blocks(table)
    )
    for row, expected in enumerate(table):
        assert run_filled(run, forced.source, [PAIR] * 4, row, 4) == expected
    assert_shared_program(
        "Smallfuck",
        table,
        None,
        564,
    )


@pytest.mark.medium
# Table 0 (structured) and 3 (seeded random): the pair reaches every arc of the
# eight-table sweep; table 3 alone reaches the complemented-arm flip.
@pytest.mark.parametrize("table", [multiple_tables()[i] for i in (0, 3)])
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("kind", ["levels", "first", "ranked"])
@pytest.mark.parametrize("half", [0, 1])
def test_multiple_residuals_preserve_bands_and_native_bounds(
    table, reverse, kind, half
) -> None:
    from esolangs.generation.helpers import permute_truth_table
    from esolangs.generation.shared_block import repeated_bank, repeated_blocks

    n = len(table).bit_length() - 1
    perm = tuple(reversed(range(n))) if reverse else tuple(range(n))
    ordered = permute_truth_table(table, perm)
    blocks, flags = (
        (repeated_blocks(ordered), ())
        if kind == "levels"
        else repeated_bank(ordered, ranked=kind == "ranked")
    )
    if len(blocks) < 2:
        assert kind == "levels"
        pytest.skip("only one repeated residual level")
    template, limit = _smallfuck_tree(
        ordered, perm, shared_blocks=blocks, flag_levels=flags
    )
    width = len(table) // 2
    _check_completed_rows(
        template.source, limit, n, table, range(half * width, (half + 1) * width)
    )


@pytest.mark.parametrize(
    ("blocks", "flags", "message"),
    [
        (((1, 0), (1, 4)), (1,), "distinct unused flags"),
        (((0, 0), (1, 0)), (1, 2), "distinct unused flags"),
        (((1, 0), (1, 4)), (1, 1), "distinct unused flags"),
        (((1, 0), (1, 4)), (0, 2), "distinct unused flags"),
        (((1, 0), (1, 4)), (1, 3), "distinct unused flags"),
        (((1, 0), (1, 4)), (), "distinct and increasing"),
        (((-1, 0),), (), "distinct and increasing"),
        (((3, 0),), (), "distinct and increasing"),
        (((1, 0), (1, 4)), (1, 2), "distinct residuals"),
    ],
)
def test_invalid_multiple_definitions_abort(blocks, flags, message) -> None:
    with pytest.raises(ValueError, match=message):
        _smallfuck_tree("01100110", (0, 1, 2), shared_blocks=blocks, flag_levels=flags)


@pytest.mark.medium
def test_multiple_residuals_reduce_tiled_cap_program_within_ledger() -> None:
    from esolangs.generation.shared_block import repeated_blocks

    n = 16
    a, b = "00010111" * (1 << (n - 6)), "01101001" * (1 << (n - 6))
    table = a + b + b + a + a + b + a + b
    perm = tuple(range(n))
    bound = 9 * n * n + 100 * n + 20
    forms = [
        _smallfuck_tree(table, perm),
        _smallfuck_tree(table, perm, shared_blocks=repeated_blocks(table)),
    ]
    previous = min((p.source for p, c in forms if c <= bound), key=len)
    ignored = ((1 << (n - 6)) - 1) << 3
    rows = [
        (prefix << (n - 3)) | suffix | padding
        for prefix in range(8)
        for suffix in range(8)
        for padding in (0, ignored)
    ]
    assert_shared_program(
        "Smallfuck",
        table,
        previous,
        bound,
        rows=rows,
    )


@pytest.mark.medium
@pytest.mark.parametrize("swap_suffix", [False, True])
@pytest.mark.parametrize("half", [0, 1])
def test_all_two_input_complement_pairs_and_ignored_prefixes(swap_suffix, half) -> None:
    from esolangs.generation.helpers import permute_truth_table
    from esolangs.generation.shared_block import repeated_block

    table = "".join(f"{code:04b}" for code in range(16)) * 4
    n = 8
    assert repeated_block(table) is None
    perm = (*range(n - 2), n - 1, n - 2) if swap_suffix else tuple(range(n))
    ordered = permute_truth_table(table, perm)
    pairs = _paired_roots(ordered)
    assert {code for code, _ in pairs} == set(range(1, 8))
    template, limit = _smallfuck_tree(ordered, perm, paired_roots=pairs)
    _check_completed_rows(
        template.source, limit, n, table, range(half * 128, (half + 1) * 128)
    )


def _check_completed_rows(template, limit, n, table, rows):
    bound = len(template) + len(template).bit_length() + (3 * n).bit_length() + 1
    for row in rows:
        bits = [int(bit) for bit in f"{row:0{n}b}"]
        program = fill_runs(template, TEMPLATE_CHAR, [PAIR] * n, bits)
        machine = make_vm("Smallfuck", program)
        commands, written = measure_run(machine, limit=limit)
        assert machine.halted
        machine.step()
        written.sample(_capture_workspace(machine))
        commands += 1
        assert machine.output == table[row]
        assert commands <= limit
        assert written.bits <= bound


def test_pair_definitions_require_retired_levels_and_an_exclusive_mode() -> None:
    with pytest.raises(ValueError, match="two retired levels"):
        _smallfuck_tree("0110", (0, 1), paired_roots=((6, 0),))
    with pytest.raises(ValueError, match="no other definitions"):
        _smallfuck_tree(
            "0110100110010110",
            (0, 1, 2, 3),
            shared_blocks=((2, 0),),
            paired_roots=((6, 0),),
        )


@pytest.mark.parametrize("word", ["0001", "0100"])
def test_one_pair_keeps_completed_constant_paths_and_fixed_code_bits(word) -> None:
    complement = "".join("1" if bit == "0" else "0" for bit in word)
    table = word + complement + "0000" + "1111"
    pairs = _paired_roots(table)
    assert len(pairs) == 1
    template, _ = _smallfuck_tree(table, (0, 1, 2, 3), paired_roots=pairs)
    for row, expected in enumerate(table):
        program = fill_runs(
            template.source,
            TEMPLATE_CHAR,
            [PAIR] * 4,
            [int(bit) for bit in f"{row:04b}"],
        )
        assert execute("Smallfuck", program).unwrap().output == expected


@pytest.mark.parametrize("n", [4, 9])
def test_davio_weights_use_spare_band_cells(
    n: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The three Davio weights require the spare cells of a five-level band."""
    assert BAND == 5
    if n == 4:
        with pytest.raises(ValueError, match="five-level bands"):
            _smallfuck_tree("0110", (0, 1), band=4)
    rng = random.Random(8)
    table = "".join(rng.choice("01") for _ in range(1 << n))
    template = in_input_order(table, _smallfuck_ordered).source
    for row in range(0, 1 << n, max(1, (1 << n) // 16)):
        assert run_filled(run, template, [PAIR] * n, row, n) == table[row]

    assert _tree.anf_coefficients is anf_coefficients
    with monkeypatch.context() as fault:
        fault.setattr(_tree, "anf_coefficients", lambda _: (0,) * 4)
        assert run_filled(run, _banded("0001"), [PAIR] * 2, 3, 2) != "1"


@pytest.mark.parametrize(
    ("table", "size"),
    [
        (witnesses(4)[5], 200),
        ("00011011010010111011100101000100", 361),
        (witnesses(8)[2], 291),
        (dense(8), 1269),
    ],
    ids=["n4-banded", "n5-paired", "n8-and", "n8-dense"],
)
def test_pinned_template_sizes(table: str, size: int) -> None:
    """Pin the banded tree, paired decoder and dense word lookup."""
    n = len(table).bit_length() - 1
    template = _banded(table)
    assert len(template) == size
    for row in range(0, len(table), max(1, len(table) // 16)):
        assert run_filled(run, template, [PAIR] * n, row, n) == table[row]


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
    """Majority at n=12 was 4,674 characters on the banded routes."""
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
    """Two classes of six at n=12: 6,559 characters on binary weights."""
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
    """Random tables: 72.3% shorter at n=4, 19.1% at n=10, longer from n=12."""
    n = 6
    kept = [i for i in range(n) if i not in dropped]
    rng = random.Random(11)
    dense_rows = "".join(rng.choice("01") for _ in range(1 << len(kept)))
    table = "".join(
        dense_rows[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)]
        for row in range(1 << n)
    )
    template = smallfuck(table)
    assert len(template) < len(_banded(table))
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


def test_unmarked_word_ends_keep_the_suffix_bits_clear() -> None:
    """The fold reads all w cells, so the bits stay past them, marked or not."""
    from esolangs.languages.smallfuck.lookup import _word_body

    n = 11  # Words of 32 rows, the last 28 zero, after six prefix bits.
    words = [f"{1 + (i * 7 + i // 15) % 15:04b}" + "0" * 28 for i in range(64)]
    table = "".join(words)
    body = _word_body(table, n, range(n), 10**6)
    assert body is not None
    rows = range(0, 1 << n, 5)
    assert [
        run_filled(run, TEMPLATE_CHAR * 4 * n + body, [PAIR] * n, r, n) for r in rows
    ] == [table[r] for r in rows]


@pytest.mark.parametrize("dropped", [(0, 6), (3, 7), (4, 5)])
def test_word_lookup_clears_discarded_input_cells(dropped: tuple[int, int]) -> None:
    from esolangs.languages.smallfuck.lookup import _word_body

    (word,) = resource_tables(6)
    kept = [i for i in range(8) if i not in dropped]
    table = "".join(
        word[int("".join(f"{row:08b}"[i] for i in kept), 2)] for row in range(256)
    )
    source = _banded(table)
    body = _word_body(word, 8, kept, len(source))
    assert body is not None
    assert source == TEMPLATE_CHAR * 32 + body
    for row in range(len(table)):
        assert run_filled(run, source, [PAIR] * 8, row, 8) == table[row]


@pytest.mark.medium
def test_walks_answer_in_order_and_in_step() -> None:
    for n, table in two_number_tables():
        layouts = [*walks(table, n)]
        assert len(layouts) == 2
        for layout in layouts:
            for row, answer in enumerate(table):
                assert _filled(layout.source, row, n) == answer, (table, row)
