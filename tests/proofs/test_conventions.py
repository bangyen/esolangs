"""Every embedding generator holds the embed conventions."""

from __future__ import annotations

import itertools
import random
import re
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.examples import BooleanExample
from tests.proofs.conventions import _embedding, _tables

# language-owners: ["Bitdeque", "Minsky Swap"]
#: The arities every convention is read at.  Five is in the list because it
#: is where Bitdeque switches to its linear route, which the suite's own
#: equal-width test (n=1..2) never reaches.
_ARITIES = (2, 3, 5)

#: A single blank between two non-blank characters: the delimiter shape.
_DELIMITER = re.compile(r"(?<=\S) (?=\S)")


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


def _content_blank(embed: str) -> bool:
    """Whether a blank in ``embed`` is more than a delimiter."""
    return " " in _DELIMITER.sub("", embed)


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
                    pairs.add(pair)
                    spaces &= not any(map(_content_blank, pair))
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
    width or n (Bitdeque's short load through n = 3), which the filler knows.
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
    """Minsky Swap set a constant's inputs by ``**``/``++`` beside ``decnz(2);``."""
    for name in _embedding():
        assert not _mixed_widths(name), name
    with patch("esolangs.operations.generation._template_bindings", return_value=None):
        assert _mixed_widths("Minsky Swap")


@pytest.mark.slow  # builds and fills every embedding generator at n=2, 3 and 5
def test_every_embedding_generator_holds_both_conventions() -> None:
    """No open cell is left: both measured conventions hold everywhere."""
    for name, example in _embedding().items():
        measured = _measure(example)
        failing = [column for column, ok in measured.items() if not ok]
        assert not failing, f"{name} fails {failing}"
