"""Input-order coverage for a projected word lookup."""

from random import Random

import pytest

import esolangs
from tests.support.generator_support import assert_saved_rows


@pytest.mark.parametrize("position", [0, 3, 6])
def test_word_reads_ignored_byte_in_order(position: int) -> None:
    word = f"{Random(6).getrandbits(64):064b}"
    stride = 1 << (6 - position)
    table = "".join(
        word[(row // (2 * stride)) * stride + row % stride] for row in range(128)
    )
    language = esolangs.Language("Qrain")
    artifact = language.generate(table)
    assert len(artifact.source) <= len(language.generate(word).source) + 9
    assert_saved_rows(language, artifact, table, range(len(table)))
