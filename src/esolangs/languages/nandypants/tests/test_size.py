"""Exhaustive small maxima and native label-chain witnesses."""

import re
from collections import Counter

import pytest

from esolangs import Language
from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.nandypants.proof_formulas import scaling_terms
from esolangs.languages.nandypants.tests.resource_witnesses import chain_table
from tests.proofs.test_scaling_formulas import check_exhaustive_size
from tests.support.witness_tables import row_bits


@pytest.mark.parametrize("n", [1, 2, 3, pytest.param(4, marks=pytest.mark.medium)])
def test_exhaustive_size(n: int) -> None:
    check_exhaustive_size("Nandypants", n)


@pytest.mark.parametrize("n", [6, 7, 9, 10, 11, 12])
def test_chain_labels(n: int) -> None:
    table = chain_table(n)
    language = Language("Nandypants")
    program = language.generate(table)
    height = saturated_residual_levels(n)
    alphabet = 1 << (1 << height)
    pairs = 1 << (n - height - 1)
    # Unique upper children, the last matching, then all half-word pairs.
    half_words = 1 << (1 << (height - 1))
    leading = 4 * pairs + 2 * alphabet + (alphabet // 2 if pairs >= alphabet else 0)
    labels = [token for token in re.findall(r"\d+", program.source) if token != "1"]
    assert len(labels) >= leading - 2 * half_words - 8
    if pairs >= alphabet:
        # Only word blocks and their descendants can receive multiple jumps.
        first_shared = min(
            int(name) for name, uses in Counter(labels).items() if uses > 2
        )
        assert (first_shared - 1) // 2 >= pairs - alphabet // 2 - 1
    assert len(program.source) <= scaling_terms(n, "")["S"]
    prepared = language.prepare(program)
    for row in (0, len(table) // 2, len(table) - 1, table.index("0"), table.index("1")):
        result = prepared.evaluate(row_bits(row, n))
        assert result.answer == table[row]
        assert result.observation.input_reads == n
