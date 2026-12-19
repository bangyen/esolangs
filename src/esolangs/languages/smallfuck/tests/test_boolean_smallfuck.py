"""Executed tests for the Smallfuck banded-result tree."""

import random
from itertools import pairwise
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run as execute
from esolangs import serialization
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.debugger import make_vm
from esolangs.generation.anf import anf_coefficients
from esolangs.generation.helpers import in_input_order
from esolangs.generation.lookup import constant_output
from esolangs.languages.smallfuck import _tree
from esolangs.languages.smallfuck import generator as boolean
from esolangs.languages.smallfuck._tree import _smallfuck_tree
from esolangs.languages.smallfuck.generator import (
    BAND,
    PAIR,
    _paired_roots,
    _smallfuck_ordered,
    smallfuck,
)
from esolangs.languages.smallfuck.interpreter import run
from esolangs.languages.smallfuck.tests.formulas import resource_tables
from esolangs.registry import LANGUAGES
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.proofs.test_scaling_formulas import check_exhaustive_size
from tests.support.generator_support import (
    assert_saved_rows,
    assert_shared_program,
    measure_run,
    multiple_tables,
    run_filled,
)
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
            assert run_filled(run, template, [PAIR] * n, row, n) == bit


def test_setters_are_equal_width_and_embedded_once() -> None:
    language = esolangs.Language("Smallfuck")
    for witness in construction_boundaries(language.name)[
        "embedded_setter_width_floor"
    ]:
        table = witness.table()
        floor = len(PAIR[0])
        for width in (floor - 1, floor):
            with patch.object(boolean, "_narrow", wraps=boolean._narrow) as narrow:
                artifact = language.generate(table, width=width)
            assert narrow.call_count == int(width < floor)
            assert_saved_rows(language, artifact, table, range(len(table)))

    _check_constants()
    assert len(PAIR[0]) == len(PAIR[1]) == 4
    for n in range(1, 8):
        template = smallfuck("01" * (1 << (n - 1)))
        assert template.count(TEMPLATE_CHAR) == 4 * n


def test_source_growth_is_linear() -> None:
    # The slack covers a band boundary crossing a level as n grows.
    sizes = [len(smallfuck("0110" * (1 << (n - 2)))) for n in range(2, 13)]
    assert all(right <= 2 * left + 64 for left, right in pairwise(sizes))


@pytest.mark.medium
def test_constant_arms_and_banded_results_shrink_the_tree() -> None:
    """Pin the Davio source premium at small arities and execute its mixed term."""
    language = esolangs.Language("Smallfuck")
    for witness in construction_boundaries(language.name)[
        "constant_one_off_walk_cell_cutoff"
    ]:
        table = witness.table()
        artifact = language.generate(table)
        assert artifact.source.startswith(">>*<<") == (witness.arity == 3)
        assert_saved_rows(language, artifact, table, range(len(table)))

    assert len(smallfuck("0001")) == 79
    assert sum(len(smallfuck(f"{value:08b}")) for value in range(256)) == 30627
    for code in range(256):
        table = f"{code:08b}"
        template = smallfuck(table)
        for row, expected in enumerate(table):
            assert run_filled(run, template, [PAIR] * 3, row, 3) == expected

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
        lambda p: len(p) + len(p).bit_length() + (3 * 8).bit_length() + 1,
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
        lambda p: len(p) + len(p).bit_length() + (12).bit_length() + 1,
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
        lambda p: len(p) + len(p).bit_length() + (3 * n).bit_length() + 1,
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
    assert _tree.constant_output is boolean.constant_output is constant_output
    for modules, name, broken, table, row, expected in (
        ((_tree,), "anf_coefficients", lambda _: (0,) * 4, "0001", 3, "1"),
        ((_tree, boolean), "constant_output", lambda _: "1", "00000010", 0, "0"),
    ):
        with monkeypatch.context() as fault:
            for module in modules:
                fault.setattr(module, name, broken)
            n = len(table).bit_length() - 1
            assert run_filled(run, smallfuck(table), [PAIR] * n, row, n) != expected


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
    template = smallfuck(table)
    assert len(template) == size
    for row in range(0, len(table), max(1, len(table) // 16)):
        assert run_filled(run, template, [PAIR] * n, row, n) == table[row]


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


@pytest.mark.parametrize("n", [1, 2, 3])
def test_exhaustive_small_source_size(n: int) -> None:
    check_exhaustive_size("Smallfuck", n)


@pytest.mark.slow
@pytest.mark.parametrize("prefix", [0, 1])
def test_exhaustive_four_input_source_size(prefix: int) -> None:
    # The default layout is the same as in the registry request. Split
    # the census by its first output bit to stay within the time band.
    start = prefix << 15
    maximum = max(
        len(smallfuck(f"{word:016b}")) for word in range(start, start + 32768)
    )
    assert maximum <= 239
    if prefix == 1:  # The attaining table starts with 1.
        assert maximum == 239


def test_five_input_source_size_witness() -> None:
    (table,) = resource_tables(5)
    language = esolangs.Language("Smallfuck")
    program = esolangs.generate("Smallfuck", table)
    assert len(program.source) == 429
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
    language = esolangs.Language("Smallfuck")
    program = language.generate(table)
    body = _word_body(word, 8, kept, len(program.source))
    assert body is not None
    assert program.source == TEMPLATE_CHAR * 32 + body
    assert_saved_rows(language, program, table, range(len(table)))
