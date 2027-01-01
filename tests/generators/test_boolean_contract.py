"""Contract tests every boolean generator must satisfy."""

import itertools
from collections.abc import Callable

import pytest

import esolangs
from esolangs.compressed import CompressedText
from esolangs.generation.grid import grid_area
from esolangs.generation.projection import essential_inputs
from esolangs.raster import Raster
from esolangs.registry import BY_BOOLEAN, LANGUAGES, SourceKind
from esolangs.registry._backend import Shape
from esolangs.registry._certification import load as load_certification
from scripts.docs.proof_status import load as _load_proof_status
from scripts.plain_audit import by_area
from scripts.source_units import source_units
from tests.support.generator_support import (
    assert_proved_resource_cap,
    evaluate_generated,
    generator_for,
)
from tests.support.witness_tables import _one_minterm, dense, parity, row_bits

# Every sweep here runs an interpreter over a generated program -- the whole
# file is the execution gate -- so the module is `medium` and the inner loop
# leaves it out.  42.9s of the fast band's 193.8s was this file alone.  The
# per-param `slow` marks below still apply on top.
pytestmark = pytest.mark.medium


def test_boolean_index_lists_all_declared_backends() -> None:
    declared = {name for name, lang in LANGUAGES.items() if lang.backend is not None}
    assert {lang.name for lang in BY_BOOLEAN.values()} == declared


def test_reorder_permutation_preserves_the_function() -> None:
    """Permuting the table renames the inputs without changing the function."""
    from esolangs.generation.projection import read_at, reflected_table

    table = "00101101"
    n = 3
    for perm in [(0, 1, 2), (2, 0, 1), (2, 1, 0)]:
        permuted = read_at(table, perm, n)
        for row in range(2**n):
            bits = row_bits(row, n)
            original = sum(bits[level] << (n - 1 - i) for level, i in enumerate(perm))
            assert permuted[row] == table[original]
    assert reflected_table(table, n) == "01100101"


def test_identity_projection_reuses_the_table() -> None:
    from esolangs.generation.projection import read_at

    table = "00101101"
    assert read_at(table, (0, 1, 2), 3) is table
    assert read_at(table, [0, 1, 2], 3) is table
    assert read_at(table, [0, 1], 3) == "0110"
    assert read_at(table, [0, 1], 2) == "0010"
    assert read_at(table, [0, 0, 2], 3) == "00111111"


def test_reversed_rows_across_upper_block_carries() -> None:
    from random import Random

    from esolangs.generation.projection import read_at

    n = 16
    table = "".join(Random(1847).choices("01", k=1 << n))
    projected = read_at(table, tuple(reversed(range(n))), n)
    assert projected == "".join(
        table[int(f"{row:016b}"[::-1], 2)] for row in range(1 << n)
    )


def test_contiguous_projection_holds_omitted_bits_at_zero() -> None:
    from esolangs.generation.projection import read_at

    n = 7
    table = format(int("ab3260f7e391c45376b018f5c438b2d9", 16), "0128b")
    for inputs in ([0, 1, 2], [2, 3, 4], [4, 5, 6]):
        rows = (
            sum(
                bit << (n - 1 - index)
                for bit, index in zip(row_bits(row, 3), inputs, strict=True)
            )
            for row in range(8)
        )
        assert read_at(table, inputs, n) == "".join(table[row] for row in rows)


def test_essential_inputs_after_ignoring_leading_halves() -> None:
    n = 14
    for inputs in ([1, 13], [3, 12, 13]):
        mask = sum(1 << (n - 1 - index) for index in inputs)
        table = "".join(str((row & mask).bit_count() & 1) for row in range(1 << n))
        assert essential_inputs(table, n) == inputs
    assert essential_inputs("0" * (1 << n), n) == []


def test_essential_inputs_of_a_coded_table() -> None:
    """Cells coded as characters, as Emblema and Minsky Swap pack them."""
    n = 14
    for inputs in ([1, 13], [3, 12, 13]):
        table = "".join(
            chr(
                sum((row >> (n - 1 - index) & 1) << k for k, index in enumerate(inputs))
            )
            for row in range(1 << n)
        )
        assert essential_inputs(table, n) == inputs


# The shape each generator's construction takes (its LANGUAGE's ``shape=``)
# decides which optimizations apply: folding, input reordering and
# dependency reduction are tree techniques.  This test keeps the declared
# shape true; a ``LOOKUP`` renders every table of an arity alike, so there
# is nothing to measure.
# Every table depending on exactly one input, at n == 3, both polarities.
# All have ones-count 4, as parity does, so the comparison below is not
# measuring density.
_ONE_DEPENDENCY = (
    "11110000",
    "00001111",
    "11001100",
    "00110011",
    "10101010",
    "01010101",
)
_PARITY = "01101001"


_FOLDING = sorted(
    name
    for name, lang in LANGUAGES.items()
    if lang.backend is not None and lang.backend.shape is not Shape.LOOKUP
)
#: Every tenth generator per push; the weekly sweep takes the rest.
_SAMPLED = _FOLDING[::10]


@pytest.mark.parametrize("name", _SAMPLED)
def test_generator_shape_is_what_the_catalogue_says(name: str) -> None:
    _check_shape(name)


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "the sample hid Inject, declared a tree after 9ed8785d7 made it a lookup"
)
@pytest.mark.parametrize("name", sorted(set(_FOLDING) - set(_SAMPLED)))
def test_every_unsampled_generator_shape(name: str) -> None:
    _check_shape(name)


def _check_shape(name: str) -> None:
    """A tree folds ignored inputs; a reducing construction drops them."""
    fn = generator_for(name)
    assert fn is not None
    full_table, folded_tables = load_certification(LANGUAGES[name]).folding_probe or (
        _PARITY,
        _ONE_DEPENDENCY,
    )
    try:
        best = min(source_units(fn(table)) for table in folded_tables)
        full_size = source_units(fn(full_table))
    except esolangs.GeneratorCapError:
        assert_proved_resource_cap(name)
        pytest.skip("fold probe exceeds a proved language resource cap")
    folds = 1 - best / full_size
    if LANGUAGES[name].backend.shape is Shape.REDUCING:
        # The gain is real but is not a fold, so assert it from the other
        # direction: the saving must come from dropped inputs, which means a
        # table that depends on *every* input cannot be shortened at all.
        assert folds >= 0.05, (
            f"{name} declares Shape.REDUCING but gains only {folds:.1%} on a "
            "one-dependency table -- its reduction has regressed"
        )
        for table in folded_tables:
            assert source_units(fn(table)) < full_size, table
        return
    assert folds >= 0.05, (
        f"{name} is a tree (the default shape) but folds only {folds:.1%} on "
        "a table that ignores inputs: fold equal subtrees, or declare "
        "shape=Shape.REDUCING or Shape.LOOKUP on its LANGUAGE, with the reason "
        "(from esolangs.registry._backend import Shape)"
    )


_SHAPES = (("dense", dense), ("parity", parity))


#: Every seventh generator per push; the weekly sweep takes the rest.
_BUILD_SAMPLED = sorted(BY_BOOLEAN)[::7]


@pytest.mark.parametrize("name", _BUILD_SAMPLED)
def test_every_generator_builds_up_to_five_inputs(name: str) -> None:
    """Every generator builds n=1..5 unless a proved resource cap refuses it.

    The round trips execute n=2..3; the CI deep band builds to n=8 but lets a
    capped row refuse, so this is the local gate on n=1, 4 and 5.
    """
    _check_builds_up_to_five(name)


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "the [::7] sample left six in seven generators unbuilt at n=1, 4 and 5 "
    "(0f3387f54); 12 s for the rest, Malbolge 9.6 s of it"
)
@pytest.mark.parametrize("name", sorted(set(BY_BOOLEAN) - set(_BUILD_SAMPLED)))
def test_every_unsampled_generator_builds_up_to_five_inputs(name: str) -> None:
    _check_builds_up_to_five(name)


def _check_builds_up_to_five(name: str) -> None:
    fn = generator_for(BY_BOOLEAN[name].name)
    built = 0
    for n in range(1, 6):
        for shape, make in _SHAPES:
            try:
                program = fn(make(n))
            except esolangs.GeneratorCapError:
                assert_proved_resource_cap(name)
                continue
            built += 1
            assert program, f"{name} built an empty program at n={n} ({shape})"
    assert built, f"{name} never built a positive control"


# The build sweep above proves every generator *returns* a program up to five
# inputs.  It never runs one, and nothing else ran one past
# four inputs either.  Grapheme's (since removed) variable keys collided
# with two of its own command characters from slot 5 onward, so from six
# essential inputs it emitted a program its own interpreter could not
# execute -- and the sweep
# saw a healthy non-empty string every time.
#
# The property that matters is not table *size* but how many inputs are
# *essential*: a dense n=9 table that folds down to one input exercises one
# slot and sails through.  A single-minterm table is the cheap way to force
# all n of them -- its one 1 makes every input matter, while the program
# stays small enough to execute.  Grapheme n=9 costs 0.18s that way against
# 11.7s for an all-essential random table, which is the difference between a
# test and a nightly job.
#
# n=6 is the floor that would have caught the bug and is affordable for all
# 60: 13.4s of work in total, no language over 4.3s, and none excluded.
# Restoring the old key alphabet makes this fail, which is the only
# evidence that the arity is high enough.
# There is deliberately no exclusion table here.
#
# A wider probe backs the choice rather than a hunch: 517 evaluations over
# the whole registry, both shapes, n=5..8, found zero further failures of this
# kind, so Grapheme was the only one.  22 language/arity pairs were too
# expensive to reach and are *unchecked*, not passing.
_ONE_MINTERM_ARITY = 6


def _one_hot(n: int) -> str:
    """1 exactly where one input is set."""
    return "".join(str(int((row).bit_count() == 1)) for row in range(2**n))


#: The table shapes every generator's *output* is executed against.
_EXEC_SHAPES = (("one_minterm", _one_minterm), ("one_hot", _one_hot))


@pytest.mark.parametrize(
    "make", [make for _, make in _EXEC_SHAPES], ids=[s for s, _ in _EXEC_SHAPES]
)
@pytest.mark.parametrize(
    "name",
    sorted(n for n in esolangs.list_languages() if LANGUAGES[n].backend is not None),
)
@pytest.mark.slow
def test_every_generator_runs_what_it_builds(
    name: str, make: Callable[[int], str]
) -> None:
    """Build a table using all six inputs, execute it, and check every row."""
    table = make(_ONE_MINTERM_ARITY)
    try:
        result = evaluate_generated(name, table, timeout=30)
    except esolangs.GeneratorCapError:
        assert_proved_resource_cap(name)
        pytest.skip("execution probe exceeds a proved language resource cap")
    assert result == table


@pytest.mark.parametrize(
    "make", [make for _, make in _EXEC_SHAPES], ids=[s for s, _ in _EXEC_SHAPES]
)
def test_the_exec_tables_really_need_every_input(make: Callable[[int], str]) -> None:
    """The guards above are worthless if their tables fold."""
    table = make(_ONE_MINTERM_ARITY)
    assert len(essential_inputs(table, _ONE_MINTERM_ARITY)) == _ONE_MINTERM_ARITY


#: Every generator is held to linear source growth but the ones the ledger
#: bounds below by the language itself (its ``lower bound`` scaling rows).
_LANGUAGE_SUPERLINEAR_SCALING = {
    # The ledger's data, aggregated from the packages' own fragments: the
    # mutation bundle has no ``tests/proofs`` to parse it with.
    row.generator
    for row in _load_proof_status()[0]
    if row.scaling_evidence == "lower bound"
}
_LINEAR_SCALING = sorted(
    name
    for name, lang in LANGUAGES.items()
    if lang.backend is not None and name not in _LANGUAGE_SUPERLINEAR_SCALING
)


@pytest.mark.parametrize(
    "name",
    [
        pytest.param(name, marks=pytest.mark.slow)
        if load_certification(LANGUAGES[name]).slow_scaling
        else name
        for name in _LINEAR_SCALING
    ],
)
def test_generators_scale_linearly(name: str) -> None:
    """Three same-parity rungs grow by at most four, whatever the prologue."""
    lang = LANGUAGES[name]
    fn = generator_for(lang.name)
    assert fn is not None
    certification = load_certification(lang)
    arities = certification.scaling_rungs
    area = by_area(name)
    sizes = [_size(fn(parity(n)), area=area) for n in arities]
    _assert_linear(sizes, arities, certification.size_bound)


def _size(program: object, *, area: bool) -> int:
    """The size the language's scaling record states, as ``linearity.py`` has it."""
    if area and not isinstance(program, Raster | CompressedText):
        return grid_area(str(program))
    return source_units(program)


def _assert_linear(
    sizes: list[int],
    arities: tuple[int, ...],
    bound: Callable[[int], int] | None,
) -> None:
    """Hold ``sizes`` to a declared bound and to linear growth."""
    if bound is not None:
        assert all(size <= bound(n) for size, n in zip(sizes, arities, strict=True))
        # A bounded program need not grow, so it has no difference ratio:
        # each step at most linear.
        for (low, before), (high, after) in itertools.pairwise(
            zip(arities, sizes, strict=True)
        ):
            assert after <= 2 ** (high - low) * before
        return
    if len(arities) == 2:
        # Two rungs: one step of n at most doubles the program.
        low, high = arities
        assert sizes[1] <= 2 ** (high - low) * sizes[0]
        return
    # The bound is ``linearity.MAX_DIFF_RATIO``.  That module imports the
    # table shapes from this one, so the constant cannot travel the other
    # way without a cycle; it is restated here rather than shared.
    # A walk that reads to the end of input is one program at every arity.
    assert sizes[1] >= sizes[0]
    assert sizes[2] - sizes[1] <= 4.4 * (sizes[1] - sizes[0])


def test_the_scaling_contract_rejects_what_it_once_passed() -> None:
    """A bound ended the test early, and a grid was counted in characters."""
    with pytest.raises(AssertionError):
        _assert_linear([100, 1_000, 10_000], (8, 10, 12), lambda _: 59_049)
    grids = ["x" * (1 << n) + "\n" * (1 << n) for n in (8, 10, 12)]
    _assert_linear([_size(g, area=False) for g in grids], (8, 10, 12), None)
    with pytest.raises(AssertionError):
        _assert_linear([_size(g, area=True) for g in grids], (8, 10, 12), None)


#: Symbols past ASCII a program may use.  Data packed a byte a character takes
#: 256, and a listing of the bytes up to seven more; at n=14 a ninth bit a
#: character shows as about 500.
_MOST_SYMBOLS = 256 + 8


def _symbols(source: str) -> int:
    return len({character for character in source if not character.isascii()})


@pytest.mark.parametrize("name", sorted(lang.name for lang in BY_BOOLEAN.values()))
def test_a_packed_table_holds_at_most_a_byte_a_character(name: str) -> None:
    """A wider code point would only hide bytes from a size in characters."""
    if LANGUAGES[name].runtime.source_kind is not SourceKind.TEXT:
        pytest.skip("a cell's colours are the language's own")
    n = min(LANGUAGES[name].backend.max_inputs or 14, 14)
    try:
        source = str(esolangs.generate(name, dense(n)).source)
    except esolangs.GeneratorCapError:
        assert_proved_resource_cap(name)
        pytest.skip("the dense table exceeds a proved language resource cap")
    assert _symbols(source) <= _MOST_SYMBOLS


def test_nine_bits_a_character_are_seen() -> None:
    table = dense(14)
    for bits, seen in ((8, False), (9, True), (12, True)):
        cells = [table[at : at + bits] for at in range(0, len(table), bits)]
        packed = "".join(chr(0x100 + int(cell, 2)) for cell in cells)
        assert (_symbols(packed) > _MOST_SYMBOLS) == seen, bits


@pytest.mark.slow
def test_dense_source_stays_under_the_catalog_ceiling() -> None:
    """Check the catalog text ceiling on dense nine-input tables."""
    for lang in LANGUAGES.values():
        if load_certification(lang).benchmark_tables:
            assert_proved_resource_cap(lang.name)
    biggest = max(
        (len(esolangs.generate(name, dense(9)).source), name)
        for name in esolangs.list_languages()
        if LANGUAGES[name].backend is not None
        and not load_certification(LANGUAGES[name]).benchmark_tables
        and esolangs.describe(name).source_kind == "text"
    )
    # language-owners: ["SLOW ACV MAMMALIAN"]
    # SLOW ACV MAMMALIAN led at 115707 characters
    # until its modulo-255 I/O default (101931).  The leader is not pinned: a
    # new language may take the lead without breaking the claim, which is only
    # the ceiling.
    size, name = biggest
    assert size < 600_000, f"{name} emits {size} characters for a dense n=9 table"
