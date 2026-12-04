"""Finite charges used by the all-arity lower bound on the competing flag tree."""

from itertools import product

import pytest

import esolangs
from esolangs.generation.shared_flag import _FlagTree
from esolangs.languages.qrain.generator import _DIALECT
from esolangs.languages.qrain.tests.resource_witnesses import octets, resource_tables
from tests.support.generator_support import assert_saved_rows


def test_octet_tours_after_deferral() -> None:
    totals = []
    maximum = 0
    for nibble, pair in product((None, *range(1, 15)), (None, 1, 2)):
        total = 0
        for value in octets():
            table = f"{value:08b}"
            blocks = []
            for depth, pattern in ((1, nibble), (2, pair)):
                span = 8 >> depth
                for row in range(0, 8, span):
                    if int(table[row : row + span], 2) == pattern:
                        blocks.append((depth, row))
                        break
            tree = _FlagTree(
                table,
                3,
                (0, 1, 2),
                6,
                tuple(blocks),
                tuple(d for d, _ in blocks),
                _DIALECT,
                binary_leaves=False,
                fold_zero=True,
                pos=1,
                analysis=None,
            )
            tree.node(0, 0)
            assert tree.pos == 1
            maximum = max(maximum, tree.count)
            total += tree.count
        totals.append(total)
    assert min(totals) == 818
    assert maximum == 106


@pytest.mark.parametrize("position", [0, 3, 6])
def test_word_reads_ignored_byte_in_order(position: int) -> None:
    (word,) = resource_tables(6)
    stride = 1 << (6 - position)
    table = "".join(
        word[(row // (2 * stride)) * stride + row % stride] for row in range(128)
    )
    language = esolangs.Language("Qrain")
    artifact = language.generate(table)
    assert len(artifact.source) <= len(language.generate(word).source) + 9
    assert_saved_rows(language, artifact, table, range(len(table)))
