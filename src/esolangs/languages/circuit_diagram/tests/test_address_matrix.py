"""The final column determines area; both polarities print one bit per row."""

import pytest

from esolangs.generation.grid import grid_area
from esolangs.languages.circuit_diagram.generator import circuit_diagram
from esolangs.languages.circuit_diagram.generator.address_matrix import AddressMatrix
from esolangs.languages.circuit_diagram.proof_formulas import scaling_terms
from esolangs.languages.circuit_diagram.tests.resource_witnesses import area_tables
from esolangs.languages.circuit_diagram.tests.test_boolean_circuit_diagram_pool import (
    _execute,
)


@pytest.mark.parametrize("complement", [False, True])
@pytest.mark.parametrize("last", [3, 7])
@pytest.mark.parametrize("extra_row_bit", [False, True])
def test_sparse_address_matrix(complement, last, extra_row_bit):
    used = [0, 2, 3, 4, 5, 6]
    selected = {0, last, 8 + last, 18, 39 if last == 7 else 35, 57}
    projected = "".join(str(int((i in selected) ^ complement)) for i in range(64))
    table = "".join(projected[((i >> 6) << 5) | (i & 31)] for i in range(128))
    matrix = AddressMatrix(projected, used, 7, extra_row_bit=extra_row_bit)
    source = matrix.render()
    lines = source.splitlines()
    assert matrix.bounds() == (len(lines), max(map(len, lines)))
    last_active = max(i % matrix.columns for i in selected)
    assert matrix.bounds()[1] == 9 * len(used) + 5 * last_active + 14
    assert source.count("A") == int(complement)
    _execute(table, source)


@pytest.mark.slow
@pytest.mark.parametrize("n", range(12, 19))
def test_finite_matrix_maxima(n):
    (table,) = area_tables(n)
    code = circuit_diagram(table)
    assert grid_area(code) == scaling_terms(n, code)["F"]
    _execute(table, code, (table.index("0"), table.index("1"), len(table) - 1))
