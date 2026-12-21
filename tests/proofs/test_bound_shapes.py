"""Every stated bound holds on the table shapes that broke earlier ones.

The ledger cases run a bound's own witnesses, so a formula that prices every
input as used, or one route only, passes them.  Twelve did until 2026-12-19:
four sizes, four step counts and four workspaces, each exceeded by a table
from :func:`~tests.support.witness_tables.bound_shapes` or the two-input AND.
"""

import random

import pytest

import esolangs
from checks.certification.resource_evidence import resource_bounds
from tests.proofs._witnesses import SHAPES_REFUSED, SHAPES_WIDEST, band_marks
from tests.proofs.execution import FORMULAS as EXECUTION
from tests.proofs.execution import measure
from tests.proofs.test_scaling_formulas import FORMULAS as SCALING
from tests.proofs.test_scaling_formulas import check_size_bound
from tests.proofs.workspace import FORMULAS as WORKSPACE
from tests.support.witness_tables import bound_shapes

_RUN = sorted((EXECUTION.keys() | WORKSPACE.keys()) - SHAPES_REFUSED)


def _check_run(name: str, n: int, table: str, rows: list[int], shape: str) -> None:
    """Check the execution and workspace bounds over ``rows`` of one table."""
    bounds = resource_bounds(name)
    program = esolangs.generate(name, table)
    steps, bits = measure(
        name, table, written=name in WORKSPACE, program=program, rows=rows
    )
    for column, ledger, actual in (
        ("execution", EXECUTION, steps),
        ("workspace", WORKSPACE, bits),
    ):
        if name in ledger and n >= bounds[column].first:
            claim = ledger[name][0](n, program.source)
            assert actual <= claim, (
                f"{name} {column} n={n}, {shape} {table}: {actual} > {claim}"
            )


@pytest.mark.parametrize(
    "name",
    [
        pytest.param(name, marks=pytest.mark.medium)
        if name in {"COD", "Line"}
        else name
        for name in sorted(SCALING.keys() - SHAPES_REFUSED)
    ],
)
def test_size_bounds_hold_on_every_shape(name: str) -> None:
    first = resource_bounds(name)["scaling"].first
    for n in range(max(first, 5), 9):
        for table in bound_shapes(n).values():
            check_size_bound(name, n, table, esolangs.generate(name, table))


@pytest.mark.medium
@pytest.mark.parametrize(
    "name", [name for name in _RUN if SHAPES_WIDEST.get(name, 8) > 3]
)
def test_run_bounds_hold_on_every_two_input_table(name: str) -> None:
    for value in range(16):
        _check_run(name, 2, f"{value:04b}", [0, 1, 2, 3], "table")


@pytest.mark.parametrize(
    ("name", "n"),
    [
        pytest.param(
            name, n, marks=band_marks("weekly", f"{name} bounds on shapes at n = {n}")
        )
        for name in _RUN
        for widest in (SHAPES_WIDEST.get(name, 8),)
        for n in ((7, 8) if widest == 8 else (widest,))
    ],
)
def test_run_bounds_hold_on_every_shape(name: str, n: int) -> None:
    """Rows 1..10..0 and 0..01..1, where branches and walks run longest, and six."""
    size = 1 << n
    rows = {size - (1 << k) for k in range(n + 1)} | {(1 << k) - 1 for k in range(n)}
    rows.update(random.Random(n).sample(range(size), 6))
    for shape, table in bound_shapes(n).items():
        _check_run(name, n, table, sorted(rows), shape)
