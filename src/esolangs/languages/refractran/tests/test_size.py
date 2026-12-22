"""Random tables answer their saved rows."""

import pytest

from esolangs import Language
from esolangs.languages.refractran.tests.resource_witnesses import resource_tables
from tests.support.generator_support import assert_saved_rows


@pytest.mark.parametrize("n", [5, 6, 7, 10, 11, 12])
def test_random_table_answers(n: int) -> None:
    (table,) = resource_tables(n)
    language = Language("REFRACTRAN")
    template = language.generate(table)
    assert_saved_rows(language, template, table, (0, table.index("1"), len(table) - 1))
