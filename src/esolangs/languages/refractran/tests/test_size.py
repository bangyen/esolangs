"""Exact small source maxima and the all-arity character bound."""

import pytest

from esolangs import Language
from esolangs.languages.refractran.tests.resource_witnesses import resource_tables
from esolangs.languages.refractran.tests.source_size import scaling_terms
from tests.proofs.test_scaling_formulas import check_exhaustive_size
from tests.support.generator_support import assert_saved_rows


@pytest.mark.parametrize("n", [1, 2, 3, pytest.param(4, marks=pytest.mark.medium)])
def test_exhaustive_size(n: int) -> None:
    check_exhaustive_size("REFRACTRAN", n)


@pytest.mark.parametrize("n", [5, 6, 7, 10, 11, 12])
def test_random_table_stays_within_the_character_bound(n: int) -> None:
    (table,) = resource_tables(n)
    language = Language("REFRACTRAN")
    template = language.generate(table)
    assert len(template.source) <= scaling_terms(n, "")["S"]
    assert_saved_rows(language, template, table, (0, table.index("1"), len(table) - 1))
