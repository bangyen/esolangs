"""Program wrapping and width handling."""

import gzip
import random
import re
from dataclasses import replace
from functools import cache
from pathlib import Path

import pytest

import esolangs
from esolangs.generation.examples import BOOLEAN_EXAMPLES as BOOLEAN_GENERATED
from esolangs.generation.examples import BooleanExample
from esolangs.generation.reflow import wrap_program
from esolangs.generation.requests import BalanceRequest
from esolangs.generation.template import TemplateLayout
from esolangs.generation.wrap import (
    _cell_width,
    _span,
    wrap_chars,
    wrap_grid,
    wrap_space_delimited,
    wrap_tokens,
)
from esolangs.registry import LANGUAGES, Catalog
from esolangs.registry._backend import BooleanBackend
from tests.support.divergence import diverges, terminates
from tests.support.execution import run_observed
from tests.support.generator_support import CHECK
from tests.support.reference import REFERENCE
from tests.support.witness_tables import parity

# Every boolean generator can build two-input XOR.
TABLE = "0110"


NARROW_WIDTH = 13

# language-owners: ["Line"]
# Languages that must never be *reflowed*, and why: each ``LANGUAGE``'s
# ``no_wrap=``.  Not a restatement of
# the implementation: each was verified to break (or to be meaningless) when
# newlines are inserted, so the table is the record of that finding.
#
# Some are already covered by a general rule and named anyway, because
# each has a *specific* reason worth keeping rather than deriving again.
# Line-structured source assigns meaning to line boundaries: splitting an indented
# statement or a line classified by whether it contains ``=`` changes its
# job rather than reflowing it.
#
# Unwrappable is not the same as unbounded, and the two memberships are
# independent: a language here may still take a width by *emitting* a
# narrower program, which is what function x(y) does by naming its
# subtrees.  What this table says is only that :func:`wrap_program` must
# not touch the finished text -- the reasons above are why a break is
# destructive, and those hold whatever the generator learns to do.
UNWRAPPABLE = {
    lang.id: lang.backend.no_wrap
    for lang in LANGUAGES.values()
    if lang.backend is not None and lang.backend.no_wrap
}

# language-owners: ["LaserFuck"]
# These are 2D too, and wrap_program must not touch them either -- but each
# honours a width itself by *laying its program out* to fit rather than by
# ignoring it, so they belong here rather than in UNWRAPPABLE.  LaserFuck's
# loop layout is tied to the beam's track and cannot fold, so a loop program
# wider than the width is re-emitted as the (foldable) linear form.
#
# Derived from declared options, checked against the callable parameters.
WIDTH_HONOURING = sorted(
    lang.id
    for lang in LANGUAGES.values()
    if lang.backend is not None and lang.backend.layout_width
)

# language-owners: ["6-5"]
# The boolean example for each language, keyed by the language id rather
# than the example's stem.  The two differ ("6-5" against ``six_five``), and
# a lookup by id against a stem-keyed table silently misses -- which is a
# skip, not a failure, so the sweep below would thin out without saying so.
# The id comes from the registry's own resolution of the stem, never from
# re-deriving it: a digit-led stem canonicalizes to a spelled-out id the
# registry does not use.
EXAMPLE_BY_ID = {example.language: example for example in BOOLEAN_GENERATED.values()}

WRAPPED = sorted(
    name
    for name, lang in LANGUAGES.items()
    if lang.backend is not None
    and lang.runtime.interpreter
    and lang.backend.wrap is not None
    and lang.id in EXAMPLE_BY_ID
)


def _wrapper_witnesses() -> list[str]:
    """Every width-taking language, plus one per (wrapper, template) otherwise.

    Without a width the check is textual, so 14 plain wrap_chars languages
    ran one assertion on one code path; a template takes wrap_chars' mark
    branch, so it is its own class.
    """
    seen: set[tuple[object, bool]] = set()
    chosen = []
    for name in WRAPPED:
        example = EXAMPLE_BY_ID[LANGUAGES[name].id]
        key = (LANGUAGES[name].backend.wrap, example.fill is None)
        if LANGUAGES[name].backend.layout_width or key not in seen:
            seen.add(key)
            chosen.append(name)
    return chosen


def test_every_generator_has_an_example() -> None:
    """The example table covers every generator, so no sweep thins by a key miss."""
    backends = {lang.id for lang in LANGUAGES.values() if lang.backend is not None}
    assert set(EXAMPLE_BY_ID) == backends


def test_every_generator_has_a_width_policy() -> None:
    """Every generator reflows, lays itself out, or records why it cannot."""
    missing = {
        language.id
        for language in LANGUAGES.values()
        if language.backend is not None
        and language.backend.wrap is None
        and not language.backend.layout_width
        and not language.backend.no_wrap.strip()
    }
    assert not missing, f"{sorted(missing)} have no width policy; {CHECK}"


def _example(name: str) -> BooleanExample:
    """The boolean example for ``name``, which the sweep is driven by."""
    return EXAMPLE_BY_ID[LANGUAGES[name].id]


def _stdin(name: str) -> str:
    """Return the example's encoded stdin."""
    return _example(name).stdin


def _is_grid(name: str) -> bool:
    """Whether ``name``'s wrapper lays its tokens out as a padded grid."""
    return LANGUAGES[name].backend.wrap is wrap_grid


def _run(name: str, program: str) -> str:
    """What ``program`` does under ``name``'s interpreter: output, or a raise."""
    try:
        return esolangs.run(name, program, stdin=_stdin(name)).unwrap().output
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"


@pytest.mark.parametrize("name", _wrapper_witnesses())
def test_wrapping_only_breaks_between_tokens(name: str) -> None:
    """Wrapping preserves the token sequence exactly."""
    width = NARROW_WIDTH
    example = _example(name)
    if LANGUAGES[name].backend.layout_width:
        plain = example.build(width).source
        wrapped = wrap_program(plain, LANGUAGES[name].id, max(1, width // 2))
        same_layout = LANGUAGES[name].backend.same_layout
        if same_layout is not None:
            assert same_layout(wrapped, plain, example.build)
        elif name == "FRACTRAN":
            assert wrapped.split() == plain.split()
        else:
            assert wrapped.replace("\n", "") == plain.replace("\n", "")
        outputs = _run(name, wrapped), _run(name, plain)
        if esolangs.describe(name).answer_mode == "dump":
            # A dump is the whole state, which a layout may resize (Smallfuck
            # has a tape cell a source character); the answer must survive.
            outputs = tuple(esolangs.read_answer(name, out) for out in outputs)
        assert outputs[0] == outputs[1]
        return
    plain = example.build(width=None).source
    wrapped = example.build(width).source
    if wrapped == plain:
        # A program short enough to need no break is left alone; there is
        # nothing to undo.
        return
    same_layout = LANGUAGES[name].backend.same_layout
    if same_layout is not None:
        assert same_layout(
            wrapped, plain, lambda width: _example(name).build(width).source
        )
        return
    # The grid pads each token into a right-aligned cell, so the original is
    # not recoverable character for character -- the padding is new
    # whitespace.  What must survive is the token sequence, which is the
    # guarantee the character-for-character check stands in for everywhere
    # else: no command dropped, reordered, or split.  The interpreters split
    # on whitespace runs, so a program with the same token sequence is the
    # same program.
    if _is_grid(name):
        assert wrapped.split() == plain.split()
        return
    # Multi-line with no structural first line. Its parser sees
    # whitespace-delimited tokens across the whole source, so flattening and
    # repacking may move every original line break.
    if LANGUAGES[name].id == "forbin":
        assert wrapped.split() == plain.split()
        return
    # Structural wrappers preserve the first line while reflowing commands.
    if LANGUAGES[name].backend.wrap_multiline and "\n" in plain:
        seed, _, rest = wrapped.partition("\n")
        plain_seed, _, plain_rest = plain.partition("\n")
        assert seed == plain_seed
        assert rest.replace("\n", "") == plain_rest.replace("\n", "")
        return
    # Deleting the inserted newlines must recover the original exactly.
    # The space-delimited wrappers put the newline *where a space was*, so
    # there the newline turns back into that space; every other wrapper
    # inserts the newline between two adjacent commands, so it just goes
    # away.  Shakespeare does both: a cue jammed after a sentence gets a
    # newline of its own.  Either way no command may be dropped, reordered,
    # or split.
    pieces = map(re.escape, wrapped.split("\n"))
    assert re.fullmatch(" ?".join(pieces), plain)


@pytest.mark.medium
@pytest.mark.parametrize("name", WRAPPED[::10])
def test_every_wrapper_actually_fires(name: str) -> None:
    """Every language in the table really does wrap, given enough program."""
    example = _example(name)
    raw = example.build(width=None).source
    if any(example.build(width).source != raw for width in (40, 1)):
        return
    structural = LANGUAGES[name].backend.wrap_multiline
    for arity in range(1, 5):
        grown = _grown(name, parity(arity), None)
        # A newline disqualifies a grown program only where it means layout.
        # A multiline language starts with a structural row its
        # wrapper keeps and folds the rest, so the question there is whether
        # wrapping adds *more* rows, not whether any exist -- and whether the
        # part it may fold is itself long enough to need a break.
        foldable = grown.split("\n", 1)[1] if structural and "\n" in grown else grown
        if ("\n" in grown and not structural) or len(foldable) <= 40:
            continue
        narrowed = _grown(name, parity(arity), 40)
        assert narrowed.count("\n") > grown.count("\n"), f"{name}: wrapper never fired"
        return
    pytest.fail(f"{name}: no table up to 4 inputs produced a program long enough")


def _grown(name: str, table: str, width: int | None) -> esolangs.Program:
    """A runnable program for ``table``: the template filled with zeros."""
    if _example(name).fill is None:
        return esolangs.generate(name, table, width=width).source
    arity = len(table).bit_length() - 1
    return (
        esolangs.Language(name)
        .instantiate(esolangs.generate(name, table), [0] * arity, width=width)
        .source
    )


_RUN_TIMEOUT = 2.0


@cache
def _behaviour(name: str, program: str, stdin: str) -> str:
    """What ``program`` does, as a value: its output, or how it failed."""
    if esolangs.describe(name).answer_mode == "termination":
        return (
            "halts"
            if terminates(name, program, stdin, _RUN_TIMEOUT)
            else "diverges (cycle proven)"
        )
    # Run first: the proof searches every order of a nondeterministic program's
    # steps, 27 million rewrites on Thue's, and a run that halts needs none.
    try:
        return run_observed(name, program, stdin=stdin, timeout=_RUN_TIMEOUT).output
    except Exception as exc:
        if diverges(name, program, stdin):
            return "diverges (cycle proven)"
        return f"{type(exc).__name__}: {exc}"


# Tables and widths for the two generators that lay themselves out.  The
# widths reach well below what either can build, which is the point: the
# narrow end is where a layout generator has to decide what to do when the
# width cannot be met, and the test above this comment only ever asked for
# widths every program already fitted.
_HONOUR_TABLES = {
    "parity1": "01",
    "parity2": "0110",
    "parity3": "01101001",
    "majority3": "00010111",
}
_HONOUR_WIDTHS = (10, 20, 40, 80)


def _columns(program: esolangs.Program) -> int:
    """The width of the widest row of ``program``."""
    if isinstance(program, esolangs.Raster):
        return len(program.rows[0])
    return max(len(line) for line in program.split("\n"))


def _laid_out(
    example: BooleanExample, program: esolangs.Program, bits: str, width: int | None
) -> esolangs.Program:
    """Render one row from source already emitted for this width."""
    if example.fill is not None:
        example = replace(example, bits=tuple(map(int, bits)))
    return example._layout(program, width).source


def _back_cells(dump: str) -> set[str]:
    """Back's tape cells, from its ``Tape:`` line and ``Direction:`` line."""
    tape, direction = dump.splitlines()
    assert tape.startswith("Tape: ")
    assert direction.startswith("Direction: ")
    return {cell.removeprefix("[").removesuffix("]") for cell in tape[6:].split()}


@pytest.mark.parametrize("name", WIDTH_HONOURING)
def test_width_honouring_layout_meets_any_width_it_can(name: str) -> None:
    """The layout fits the width whenever the generator can build it that narrow."""
    example = replace(EXAMPLE_BY_ID[name], scale=1)
    tables = _HONOUR_TABLES
    if name == "inject":
        # A random table takes the halving, which bands; parity takes the tree.
        tables = {**tables, "random5": "11011111100100101001101110111000"}
    if name == "thue":
        # Few-state tables are walked and fit; the last is laid out in chunks.
        dense5 = "11011111100100101001101110111000"
        tables = {**tables, "parity4": parity(4), "dense5": dense5}
    for label, table in tables.items():
        arity = len(table).bit_length() - 1
        bits = "0" * arity
        narrowest = _columns(_laid_out(example, example.emit(table, width=1), bits, 1))
        for width in _HONOUR_WIDTHS:
            columns = _columns(
                _laid_out(example, example.emit(table, width=width), bits, width)
            )
            assert columns <= max(width, narrowest), (
                f"{name}: {label} at width {width} came out {columns} columns, "
                f"wider than both the width and its {narrowest}-column floor"
            )


@pytest.mark.parametrize(
    "name",
    WIDTH_HONOURING,
)
# part of 6.7s: runs the wrapped program.
@pytest.mark.medium
def test_width_honouring_layout_computes_the_same_thing(name: str) -> None:
    """Laying the program out to a width does not change what it computes."""
    language = next(lang for lang in LANGUAGES.values() if lang.id == name)
    example = replace(EXAMPLE_BY_ID[language.id], scale=1)
    relaid = 0
    dump = esolangs.describe(language.name).answer_mode == "dump"
    tables = _HONOUR_TABLES
    if name == "circuit_diagram":
        # Parity now fits every tested width; keep a non-affine banding probe.
        tables = {**tables, "nonaffine4": "0011011001011001"}
    if name == "inject":
        # A random table takes the halving, which bands; parity takes the tree.
        tables = {**tables, "random5": "11011111100100101001101110111000"}
    if name == "b_tapemark":
        # Its layouts stand 5 to 9 columns wide, so only 5 relays them.
        random6 = "1001001011100101110111111110100011001011000110000101010111111110"
        tables = {**tables, "random6": random6}
    if name == "thue":
        # Few-state tables are walked and fit; the last is laid out in chunks.
        dense5 = "11011111100100101001101110111000"
        tables = {**tables, "parity4": parity(4), "dense5": dense5}
    widths = _HONOUR_WIDTHS
    if name in ("container", "b_tapemark"):
        widths = (1 if name == "container" else 5, *widths)
    for label, table in tables.items():
        emitted = {width: example.emit(table, width=width) for width in (None, *widths)}
        arity = len(table).bit_length() - 1
        for combo in range(2**arity):
            bits = format(combo, f"0{arity}b")
            # A parameterized generator embeds its inputs and reads nothing.
            stdin = (
                ""
                if example.fill
                else esolangs.encode_inputs(language.name, [int(bit) for bit in bits])
            )
            compact = _laid_out(example, emitted[None], bits, None)
            expected = _behaviour(language.name, compact, stdin)
            if name == "back":
                # Its contract is the head's cell; the others are scratch.
                assert _back_cells(expected) <= {"0", "1"}
                expected = esolangs.read_answer(language.name, expected)
                assert expected == table[combo]
            elif dump:
                # The whole state, which a layout may resize: compare answers.
                expected = esolangs.read_answer(language.name, expected)
                assert expected == table[combo]
            if name == "befunge":
                # ``.`` prints a space after the digit and ``,`` a bare cell.
                assert expected in (table[combo], table[combo] + " ")
                expected = table[combo]
            for width in widths:
                folded = _laid_out(example, emitted[width], bits, width)
                relaid += folded != compact
                actual = _behaviour(language.name, folded, stdin)
                if name == "back":
                    assert _back_cells(actual) <= {"0", "1"}
                    actual = esolangs.read_answer(language.name, actual)
                elif dump:
                    actual = esolangs.read_answer(language.name, actual)
                if name == "befunge":
                    actual = actual.removesuffix(" ")
                assert actual == expected, (
                    f"{name}: laying {label} out to width {width} changed the "
                    f"answer for inputs {bits}"
                )
    # A generator that stopped laying anything out would pass every
    # assertion above by comparing the compact form against itself.
    assert relaid, f"{name}: no width produced a different layout"


def test_unwrappable_languages_have_no_wrapper() -> None:
    assert all(
        lang.backend.wrap is None
        for lang in LANGUAGES.values()
        if lang.id in UNWRAPPABLE
    )


@pytest.mark.parametrize("structural", [False, True])
def test_multiline_reflow_follows_registry_metadata(structural) -> None:
    from esolangs.registry import Catalog

    def wrapper(program: str, _width: int) -> str:
        return program.replace("\n", " ")

    language = replace(
        next(iter(LANGUAGES.values())),
        id="synthetic",
        backend=BooleanBackend(entrypoint=str, wrap=wrapper, wrap_multiline=structural),
    )
    catalog = Catalog([language])
    source = "first\nsecond"
    expected = "first second" if structural else source
    assert wrap_program(source, "synthetic", 40, catalog=catalog) == expected

    class ClaimedText:
        @property
        def __class__(self) -> type:
            return str

    class StoredText(str):
        def __str__(self) -> str:
            raise AssertionError("use the wrapper's backing text")

    assert language.backend is not None

    def with_output(output: object) -> Catalog:
        backend = replace(language.backend, wrap=lambda *_args: output)
        return Catalog([replace(language, backend=backend)])

    with pytest.raises(esolangs.ProgramError, match="wrapper did not return text"):
        wrap_program("first", "synthetic", 40, catalog=with_output(ClaimedText()))
    assert (
        wrap_program(
            "first", "synthetic", 40, catalog=with_output(StoredText("second"))
        )
        == "second"
    )


def test_wrap_tokens_refuses_a_pattern_that_does_not_tile() -> None:
    """A pattern that drops characters returns the program unwrapped."""
    assert wrap_tokens("aXbXc", 2, "[abc]") == "aXbXc"


@pytest.mark.medium
def test_wrap_space_delimited_never_splits_a_token(tmp_path: Path) -> None:
    """A token longer than the width gets its own line, unbroken."""
    wrapped = wrap_space_delimited("1 22 333333 4", 3)
    assert "333333" in wrapped.split("\n")
    assert wrapped.replace("\n", " ") == "1 22 333333 4"
    _check_text_balancer_accepts_compressed_source(tmp_path)


def _check_text_balancer_accepts_compressed_source(tmp_path: Path) -> None:
    declaration = LANGUAGES["Thue"]
    stock = esolangs.Language(declaration.name)
    backend = declaration.backend
    # Below six inputs the default is already balanced, as is a table that
    # counts any class of its inputs.
    table = f"{random.Random(1847).getrandbits(64):064b}"
    original = stock.generate(table).source
    balanced = stock.generate(table, balance=True).source
    assert isinstance(original, str)
    assert isinstance(balanced, str)
    assert balanced != original
    data = gzip.compress(original.encode(), mtime=1)
    # The cap admits the balanced fold, which is longer here than the default.
    cap = max(len(original), len(balanced))
    limits = esolangs.TextLimits(
        plain_chars=0, generation_chars=cap, gzip_bytes=len(data) + 20
    )
    source = esolangs.CompressedText(data, limits=limits)

    def scoped(balancer):
        local = replace(backend, entrypoint=lambda _: source, balance=balancer)
        return Catalog([replace(declaration, backend=local)]).bind(stock.name)

    packed = scoped(backend.balance)
    wrapped = packed.generate(table, balance=True)
    restored = packed.from_json(packed.to_json(wrapped))
    assert restored == wrapped
    assert isinstance(restored.source, esolangs.CompressedText)
    assert restored.source.limits == limits
    assert "".join(restored.source.chunks()) == balanced
    path = tmp_path / "balanced.gz"
    packed.to_file(restored, path, gzip=True)
    assert path.read_bytes() == restored.source.to_gzip()
    rows = [[row >> shift & 1 for shift in range(5, -1, -1)] for row in range(64)]
    for result in (restored, packed.from_file(path)):
        assert "".join(result.evaluate(bits).answer for bits in rows) == table

    same = scoped(lambda request: request.text_source()).generate(table, balance=True)
    assert same.source is source
    longer = scoped(
        lambda request: request.text_source() + "\n" * (cap - len(original) + 1)
    )
    with pytest.raises(esolangs.GeneratorCapError, match="work cap"):
        longer.generate(table, balance=True)


def test_wrap_grid_right_aligns_into_columns() -> None:
    """Every token is right-aligned in a cell as wide as the widest one."""
    # Cell width 3, so 80 // 4 == 20 cells to a row at the default width.
    wrapped = wrap_grid("1 22 333 4", 80)
    assert wrapped == "  1  22 333   4"


def test_wrap_grid_columns_line_up_across_rows() -> None:
    """The point of the grid: column k starts at the same offset every row."""
    # Six 3-character tokens with room for three cells a row (11 columns
    # holds "aaa bbb ccc") puts two rows under each other.
    wrapped = wrap_grid("111 222 333 444 555 666", 11)
    assert wrapped.split("\n") == ["111 222 333", "444 555 666"]


def test_wrap_grid_leaves_no_trailing_whitespace() -> None:
    """Right-aligning pads on the left, so no line ends in a space."""
    wrapped = wrap_grid("1 22 333 4 5 66", 12)
    for line in wrapped.split("\n"):
        assert line == line.rstrip()


def test_wrap_grid_sizes_cells_to_the_bulk_not_the_outlier() -> None:
    """A lone wide token does not pad every other cell out to its width."""
    tokens = ["321"] * 20 + ["1000000000"]
    assert _cell_width(tokens) == 3
    # Without the outlier rule this would be 21 cells of width 10.  The 20
    # cells that fit floor to 18, six whole a-b-c instructions.
    wrapped = wrap_grid(" ".join(tokens), 80)
    assert wrapped.split("\n")[0] == " ".join(["321"] * 18)


def test_wrap_grid_keeps_common_two_digit_operands_in_their_cells() -> None:
    """A width held by many tokens is the bulk, not an outlier to span."""
    # {1, 2} once dropped the 2-digit cell, so operands stopped stacking.
    tokens = ["0", "0", "8", "48", "0", "49", "-2", "-1", "-1", "4", "0", "3"]
    assert _cell_width(tokens) == 2
    assert wrap_grid(" ".join(tokens), 17).split("\n") == [
        " 0  0  8 48  0 49",
        "-2 -1 -1  4  0  3",
    ]


def test_wrap_grid_rows_hold_whole_instructions() -> None:
    """Five cells fit, but a row takes three so a b c never splits."""
    wrapped = wrap_grid("1 2 3 4 5 6", 9)
    assert wrapped.split("\n") == ["1 2 3", "4 5 6"]


def test_wrap_grid_spans_an_outlier_across_whole_cells() -> None:
    """A token too wide for one cell takes several, keeping the lattice."""
    assert _span(10, 3) == 3
    # One outlier among twelve tokens: under a tenth of them.
    wrapped = wrap_grid("111 222 1000000000 " + " ".join(["333"] * 9), 80)
    assert wrapped == "111 222  1000000000 " + " ".join(["333"] * 9)
    # "111 222 " is 8 columns, the span covers the next 11, so the token
    # after it starts at column 20 -- a multiple of the 4-column cell.
    assert wrapped.index("333") == 20
    assert wrapped.index("333") % 4 == 0


def test_wrap_grid_never_straddles_a_row_boundary() -> None:
    """A spanning token starts a new row rather than breaking across two."""
    # Cell width 2, so three cells (8 columns) to a row.  The 7-character
    # token needs three of them, which the first row cannot spare after
    # "11 22", so it opens the second row rather than breaking across both.
    wrapped = wrap_grid("11 22 1234567 " + " ".join(["33"] * 9), 11)
    assert wrapped.split("\n")[:3] == ["11 22", " 1234567", "33 33 33"]
    # The token stayed whole -- that is the guarantee being made here.
    assert "1234567" in wrapped.split("\n")[1]


def test_wrap_chars_breaks_anywhere(tmp_path: Path) -> None:
    """The single-character families break at exactly the width."""
    assert wrap_chars("abcdef", 2) == "ab\ncd\nef"
    original = LANGUAGES[REFERENCE]
    backend = replace(
        original.backend,
        layout_width=False,
        wrap=wrap_chars,
        balance=None,
        wrap_balance=None,
    )

    def scoped(source):
        declared = replace(backend, entrypoint=lambda _: source)
        return Catalog([replace(original, backend=declared)]).bind(REFERENCE)

    # Exact fit, an uneven balance, and an exact fold across gzip/UTF-8 blocks.
    long = ",." + "é" * 65534
    for text, width, expected in (
        (",.", 2, ",."),
        (",.", None, ",."),
        (",.hello", None, ",.he\nllo"),
        (long, 32768, long[:32768] + "\n" + long[32768:]),
    ):
        limits = esolangs.TextLimits(
            plain_chars=0, generation_chars=len(expected), gzip_bytes=1024
        )
        compressed = esolangs.CompressedText(
            gzip.compress(text.encode(), mtime=1), limits=limits
        )
        plain, packed = scoped(text), scoped(compressed)
        balance = width is None
        original_record = plain.generate("01", width=width, balance=balance)
        record = packed.generate("01", width=width, balance=balance)
        assert original_record.source == expected
        assert isinstance(record.source, esolangs.CompressedText)
        assert "".join(record.source.chunks()) == expected
        assert record.source.limits is limits
        if text == expected:
            assert record.source is compressed
        else:
            tighter = esolangs.CompressedText(
                compressed.to_gzip(),
                limits=replace(limits, generation_chars=len(expected) - 1),
            )
            with pytest.raises(esolangs.GeneratorCapError, match="work cap"):
                scoped(tighter).generate("01", width=width, balance=balance)
        restored = packed.from_json(packed.to_json(record))
        assert restored == record
        path = tmp_path / "reflow.txt.gz"
        packed.to_file(restored, path, gzip=True)
        assert path.read_bytes() == record.source.to_gzip()
        for source in (original_record, packed.from_file(path)):
            assert "".join(source.evaluate([bit]).answer for bit in (0, 1)) == "01"


def test_wrappers_refuse_input_they_do_not_recognize() -> None:
    """Each wrapper hands back anything outside the shape it knows."""
    # An empty program has no tokens to pack, in either packer.
    assert wrap_space_delimited("", 40) == ""
    assert wrap_grid("", 40) == ""

    class ReportedSource:
        def __init__(self, kind):
            self.kind = kind

        @property
        def __class__(self):
            return self.kind

    for kind in (str, TemplateLayout, esolangs.CompressedText):
        with pytest.raises(esolangs.ProgramError, match="text layout requires text"):
            BalanceRequest(TABLE, ReportedSource(kind)).text_source()
    with pytest.raises(esolangs.ProgramError, match="raster layout requires raster"):
        BalanceRequest(TABLE, ReportedSource(esolangs.Raster)).raster_source()

    class TextRaster(esolangs.Raster):
        @property
        def __class__(self):
            return str

    raster = TextRaster((((1, 2, 3),),))
    assert BalanceRequest(TABLE, raster).raster_source() is raster
    with pytest.raises(esolangs.ProgramError, match="text layout requires text"):
        BalanceRequest(TABLE, raster).text_source()


@pytest.mark.parametrize(
    "name",
    # Derived, not listed: a hand list missed moar cheese :3's guard, which the
    # weekly deadcode scan then reported as unreached (2026-11-18).
    [
        name
        for name, lang in LANGUAGES.items()
        if (backend := lang.backend) is not None
        and backend.template is not None
        and backend.balance is not None
    ],
)
def test_slot_balancer_rejects_plain_text(name: str) -> None:
    backend = LANGUAGES[name].backend
    assert backend is not None
    assert backend.balance is not None
    with pytest.raises(
        TypeError, match="balancing needs a rendered template with slots"
    ):
        backend.balance(BalanceRequest(TABLE, "plain text"))


def test_a_default_that_fits_the_width_is_returned() -> None:
    """A layout for the width was longer than it: a 24-character line became 36."""
    for name, language in LANGUAGES.items():
        if language.backend is None or language.runtime.source_kind.value == "raster":
            continue
        default = esolangs.generate(name, "01")
        width = max(map(len, str(default.source).split("\n")))
        laid_out = esolangs.generate(name, "01", width=width)
        if isinstance(laid_out, esolangs.TemplateArtifact):
            assert isinstance(default, esolangs.TemplateArtifact)
            # One width sets inputs one way, whichever tables fit it.
            if laid_out.bindings.setters != default.bindings.setters:
                continue
        assert laid_out.source == default.source, name


@pytest.mark.parametrize(
    ("name", "table", "width"),
    [
        ("B-tapemark", "0100000101001100", 5),
        ("BrainIf", "0110", 10),
        ("LaserFuck", parity(6), 6),
        ("Piet", "0001", 3),
    ],
)
def test_a_layout_no_narrower_than_the_default_is_dropped(
    name: str, table: str, width: int
) -> None:
    """BrainIf at width 10 went from 1,122 characters to 4,151, 16 wide either way."""
    default = esolangs.generate(name, table).source
    laid_out = esolangs.generate(name, table, width=width).source
    assert laid_out == default or _widest(laid_out) < _widest(default)


def _widest(source: object) -> int:
    if isinstance(source, esolangs.Raster):
        return source.dimensions[0]
    return max(map(len, str(source).split("\n")))
