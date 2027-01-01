"""Every embedding generator holds the embed conventions."""

from __future__ import annotations

import itertools
import random
import re
import tomllib
from pathlib import Path
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.examples import BooleanExample
from esolangs.registry import BY_BOOLEAN
from tests.proofs.conventions import _embedding, _tables

# language-owners: ["Bitdeque"]
#: The arities every convention is read at.  Five is in the list because it
#: is where Bitdeque switches to its linear route, which the suite's own
#: equal-width test (n=1..2) never reaches.
_ARITIES = (2, 3, 5)

#: Every width a setter is read at, beside the default, and with ``balance``:
#: a padded route at one of them cannot pass unseen.
_WIDTHS = (None, 1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 30, 40, 60, 80, 120)

_PACKAGES = Path(esolangs.__file__).parent / "languages"


def _span(a: str, b: str) -> tuple[str, str]:
    """The stretches on which two equal-length programs differ, as a pair."""
    zero, one = [], []
    for x, y in zip(a.split("\n"), b.split("\n"), strict=True):
        if x == y:
            continue
        if len(x) != len(y):  # a ragged grid moved a row's end: whole row
            zero.append(x)
            one.append(y)
            continue
        lo = next(i for i in range(len(x)) if x[i] != y[i])
        hi = next(i for i in range(len(x) - 1, -1, -1) if x[i] != y[i])
        zero.append(x[lo : hi + 1])
        one.append(y[lo : hi + 1])
    return "\n".join(zero), "\n".join(one)


def _setters_record(name: str) -> dict[str, str]:
    """Return the ``[setters]`` table of ``name``'s language.toml, or nothing."""
    package = next(
        lang.runtime.interpreter for lang in BY_BOOLEAN.values() if lang.name == name
    )
    path = _PACKAGES / package / "language.toml"
    if not path.exists():
        return {}
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    record: dict[str, str] = data.get("setters", {})
    return record


def _measure(example: BooleanExample) -> dict[str, bool]:
    """Whether each convention holds at every arity, both shapes, every fill."""
    assert example.fill is not None
    spaces = True
    pairs: set[tuple[str, str]] = set()
    for n in _ARITIES:
        for table in _tables(n):
            template = example.emit(table)
            programs = {
                bits: example.fill(template, list(bits))
                for bits in itertools.product((0, 1), repeat=n)
            }
            assert len({len(p) for p in programs.values()}) == 1  # the constructor's
            for bits, program in programs.items():
                for i in range(n):
                    if bits[i]:
                        continue
                    other = programs[(*bits[:i], 1, *bits[i + 1 :])]
                    pair = _span(program, other)
                    # Filling one input differently must change the program:
                    # a fill that embeds nothing would pass both conventions.
                    assert pair != ("", ""), (example.interpreter, table, bits, i)
                    pairs.add(pair)
                    spaces &= not any(" " in embed for embed in pair)
    return {"No spaces": spaces, "Uniform": len(pairs) == 1}


def test_the_structural_conventions_hold_where_the_template_is_made() -> None:
    """Single embed, constant width and slot order are the template's shape."""

    for name in _embedding():
        for n in _ARITIES:
            for table in _tables(n):
                template = esolangs.generate(name, table)
                assert template.bindings.inputs == n
                assert all(
                    len(zero) == len(one) for zero, one in template.bindings.setters
                )


def _pair_tables(n: int) -> tuple[str, ...]:
    """Tables whose routes differ most: constants, AND/OR, a block, random."""
    size = 1 << n
    rng = random.Random(n)
    block = f"{rng.getrandbits(size):0{size}b}"[: size // 8]
    return (
        block.rjust(size // 2, "0").ljust(size, "0"),
        "0" * size,
        "1" * size,
        "0" * (size - 1) + "1",
        "0" + "1" * (size - 1),
        "1" * (size - 1) + "0",
        "1" + "0" * (size - 1),
        *_tables(n),
        *(format(rng.getrandbits(size), f"0{size}b") for _ in range(8)),
    )


@pytest.mark.slow  # ~1,000 generations an arity over every embedding generator
def test_one_pair_a_mode_whatever_the_table() -> None:
    """At one width and arity the (zero, one) pair never depends on the table.

    Emblema and 2D-Reverse once swapped the pair to read inputs inverted, so
    the filler did the NOT (reverted 2026-12-22); A Painter Ant did on some
    inputs, from six up, for a block between constant runs (removed
    2026-12-23).  Eval's constants and Underload's routes each used their own
    pair.  A pair may follow the
    width or n, which the filler knows.
    """
    for name in _embedding():
        for options in ({}, {"width": 1}):
            for n in (1, 2, 3, 5, 8):
                pairs = {
                    pair
                    for table in _pair_tables(n)
                    for pair in esolangs.generate(
                        name, table, **options
                    ).bindings.setters
                }
                assert len(pairs) == 1, f"{name} {options} n={n}: {sorted(pairs)}"


def _mixed_widths(name: str) -> list[tuple[int, int]]:
    """Return each (n, width) one table's default fits at which pairs differ."""
    mixed = []
    for n in (1, 2, 3):
        tables = _pair_tables(n)
        widths = {
            max(map(len, esolangs.generate(name, table).source.split("\n")))
            for table in tables
        }
        for width in sorted(widths | {1}):
            pairs = {
                pair
                for table in tables
                for pair in esolangs.generate(name, table, width=width).bindings.setters
            }
            if len(pairs) > 1:
                mixed.append((n, width))
    return mixed


@pytest.mark.medium
def test_one_pair_a_width_where_only_some_defaults_fit() -> None:
    """One language set a constant's inputs by ``**``/``++`` beside ``decnz(2);``."""
    for name in _embedding():
        assert not _mixed_widths(name), name
    with patch("esolangs.operations.generation._template_bindings", return_value=None):
        assert any(map(_mixed_widths, _embedding()))


@pytest.mark.slow  # builds and fills every embedding generator at n=2, 3 and 5
def test_every_embedding_generator_holds_both_conventions() -> None:
    """No open cell is left: both measured conventions hold everywhere.

    A blank is allowed only where the language records it forced.
    """
    for name, example in _embedding().items():
        measured = _measure(example)
        if _setters_record(name).get("blank"):
            measured["No spaces"] = True
        failing = [column for column, ok in measured.items() if not ok]
        assert not failing, f"{name} fails {failing}"


def _grid_setters(name: str) -> set[tuple[str, str]]:
    """Return every setter pair ``name`` fills at every width, balanced or not."""
    pairs: set[tuple[str, str]] = set()
    for balance, width in itertools.product((False, True), _WIDTHS):
        options: dict[str, object] = {} if width is None else {"width": width}
        if balance:
            options["balance"] = True
        for n in (1, 2, 3, 5):
            for table in {*_tables(n), *_pair_tables(n)}:
                try:
                    template = esolangs.generate(name, table, **options)
                except (esolangs.ArgumentError, esolangs.GeneratorCapError):
                    # A language without balance, or a width it refuses, has no
                    # setter there to read.
                    assert balance or width is not None
                    break
                pairs.update((zero, one) for zero, one in template.bindings.setters)
    return pairs


def _off_the_bits(pairs: set[tuple[str, str]]) -> set[tuple[str, str]]:
    """Return the pairs whose fills differ only in numbers, those not 0 and 1."""
    off = set()
    for zero, one in pairs:
        if re.sub(r"\d+", "#", zero) != re.sub(r"\d+", "#", one):
            continue
        numbers = zip(re.findall(r"\d+", zero), re.findall(r"\d+", one), strict=True)
        differ = [(a, b) for a, b in numbers if a != b]
        if differ and differ != [("0", "1")]:
            off.add((zero, one))
    return off


# Medium: every width, balanced or not, at n=1-5 -- 11.2 s for one language on
# CI (weekly 53021055816), over the fast band.
@pytest.mark.medium
@pytest.mark.parametrize(
    "name",
    [
        # A language's ``[setters] open`` names the switch still to come; the
        # strict xfail flips red when it lands, and the line goes with it.
        pytest.param(
            name,
            marks=pytest.mark.xfail(
                strict=True, raises=AssertionError, reason=record["open"]
            ),
        )
        if "open" in (record := _setters_record(name))
        else name
        for name in sorted(_embedding())
    ],
)
def test_a_wide_or_blank_setter_records_why(name: str) -> None:
    """A setter has no blank unless forced, and is minimal; a wide one says why.

    A pair that differs only in numbers, not 0 and 1, says why in ``closest``.

    Any setter with a blank or wider than one character -- the slot's fill, not
    the span on which the programs differ (a pair may differ in one character
    and fill four) -- is the one its language.toml
    ``[setters]`` records, with the proof that no shorter equal-width pair in the
    page's notation works, and, for a blank, that no blank-free pair exists.
    """
    pairs = _grid_setters(name)
    wide = {pair for pair in pairs if " " in "".join(pair) or max(map(len, pair)) > 1}
    record = _setters_record(name)
    recorded = {(record["zero"], record["one"])} if "zero" in record else set()
    assert wide == recorded, f"{name}: fills {sorted(wide)}, records {recorded}"
    # The tiebreak: a number slot takes the pair closest to 0/1, or says why.
    off = _off_the_bits(pairs)
    assert bool(off) == bool(record.get("closest")), f"{name}: numbers {off}"
    if wide:
        assert record.get("minimal"), name
        if " " in record["zero"] + record["one"]:
            assert record.get("blank"), name


@pytest.mark.parametrize("name", sorted(_embedding()))
def test_a_setter_pair_other_than_0_1_records_why(name: str) -> None:
    """A default setter pair other than ``0``/``1`` records why.

    The reason is ``pair``, or the convention's own ``minimal``/``closest``;
    docs/io.md prints it.  A ``pair`` on a ``0``/``1`` pair is stale and fails.
    """
    pairs = {
        pair
        for table in ("0110", "0001")
        for pair in esolangs.generate(name, table).bindings.setters
    }
    record = _setters_record(name)
    if pairs == {("0", "1")}:
        assert not record.get("pair"), (name, record.get("pair"))
    else:
        reason = record.get("pair") or record.get("minimal") or record.get("closest")
        assert reason, (name, pairs)
