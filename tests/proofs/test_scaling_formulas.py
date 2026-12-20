"""The Scaling column's size bounds hold at small n, over every row.

A ``race`` cell also pins raced routes: at each race arity every route
reaches its own stated maximum on some table, never exceeds it, and never
undercuts the shipped program, so the least route maximum bounds the cell.

A cell stating ``at most <formula> characters`` (or ``lines``/``rows``/
``cells``/``codels``/``pixels``; a ``worst`` one must also be reached) is
measured on the generated program: characters are ``len``, lines and rows are
newline-separated, cells are the bounding rectangle (``grid_area``), and a
raster's codels or pixels are its rows times its width.  A 2D grid language
states cells, a raster language codels or pixels.  Two such
bounds were false while nothing measured them: one 14T where parity reaches
15T - 14, one 6n + 3T rows reaching 17 at n=1.
"""

import pytest

import esolangs
from checks.certification.resource_evidence import resource_bounds
from esolangs.generation.grid import grid_area
from esolangs.raster import Raster
from esolangs.registry import LANGUAGES
from tests.proofs._formula import Reach, exact_at, ledger_formulas
from tests.proofs._ledger import load as load_ledger
from tests.proofs._witnesses import _WITNESS_BAND, band_marks
from tests.proofs.execution import tables as _tables
from tests.support.generator_support import CHECK

#: A raster is judged by its rows times its width, at the default scale of 1.
_RASTER = {"codels", "pixels"}


def _raster_area(program: object) -> int:
    assert isinstance(program, Raster)
    # Measure drawn scanlines directly when the raster has a greyscale backing.
    grey = program._grey_rows()
    rows = program.rows if grey is None else grey
    return len(rows) * len(rows[0])


FORMULAS = ledger_formulas("scaling")
_UNIT = {
    row.generator: row.resources.scaling.unit
    for row in load_ledger().rows
    if row.resources.scaling.bounded
}


#: From 8 inputs builds run in the medium band; 12+ in the slow CI job.
_MEDIUM_FROM = 8
_SLOW_FROM = 12


@pytest.mark.parametrize(
    ("name", "n"),
    [
        pytest.param(
            name,
            n,
            marks=band_marks(band, f"{name} scaling exact at n = {n}")
            if (band := _WITNESS_BAND.get((name, n)))
            else [pytest.mark.slow]
            if n >= _SLOW_FROM
            else [pytest.mark.medium]
            if n >= _MEDIUM_FROM
            else [],
        )
        for name in sorted(FORMULAS)
        for n in FORMULAS[name][2]
    ],
)
def test_size_formulas_hold(
    name: str, n: int, *, size_folded_into_workspace: bool
) -> None:
    if size_folded_into_workspace:
        pytest.skip(f"size bound for {name} n={n} checked by the paired workspace case")
    reached = Reach()
    for table in _tables(name, n):
        check_size_bound(name, n, table, esolangs.generate(name, table), reached)
    check_exact_size(name, n, reached=reached.attained)


def _measure(name: str, program: esolangs.ProgramArtifact) -> tuple[int, str]:
    """The emitted size in the cell's unit, and the source text."""
    unit = _UNIT[name]
    # Unary's expanded length is available even when raw export exceeds its cap.
    text = (
        program.source
        if unit == "characters" and isinstance(program.source, esolangs.CompressedText)
        else str(program.source)
    )
    size = (
        len(text)
        if unit == "characters"
        else grid_area(text)
        if unit == "cells"
        else _raster_area(program.source)
        if unit in _RASTER
        else text.count("\n") + 1
    )
    return size, text


def check_size_bound(
    name: str,
    n: int,
    table: str,
    program: esolangs.ProgramArtifact,
    reached: Reach | None = None,
) -> bool:
    """Check the measured size and report whether it reaches the bound."""
    formula, _, _ = FORMULAS[name]
    unit = _UNIT[name]
    size, text = _measure(name, program)
    claim = formula(n, text)
    assert size <= claim, f"{name} n={n} {table}: {size} > {claim} {unit}"
    if reached is not None:
        reached.see(size, claim)
    return size == claim


def check_exact_size(name: str, n: int, *, reached: bool) -> None:
    """Require a witness to attain each exact size claim."""
    _, exact, _ = FORMULAS[name]
    assert reached or not exact_at(exact, n), (
        f"{name} n={n}: no table reaches the largest claim"
    )


RACES = {
    name: race
    for name in FORMULAS
    if (race := resource_bounds(name)["scaling"].race) is not None
}


@pytest.mark.parametrize(
    ("name", "n"),
    [
        pytest.param(
            name,
            n,
            marks=[pytest.mark.slow]
            if n >= _SLOW_FROM
            else [pytest.mark.medium]
            if n >= _MEDIUM_FROM
            else [],
        )
        for name in sorted(RACES)
        for n in sorted(RACES[name].maxima)
    ],
)
def test_raced_routes_reach_their_maxima(name: str, n: int) -> None:
    maxima = RACES[name].maxima[n]
    reached = set()
    for table in _tables(name, n):
        size, text = _measure(name, esolangs.generate(name, table))
        assert FORMULAS[name][0](n, text) == min(maxima.values())
        routes = RACES[name].provider(table)
        assert routes.keys() == maxima.keys(), f"{name} n={n}: route names"
        assert size <= min(routes.values()), f"{name} n={n} {table}: route undercut"
        for route, value in routes.items():
            assert value <= maxima[route], f"{name} n={n} {table}: {route} {value}"
            if value == maxima[route]:
                reached.add(route)
    assert reached == maxima.keys(), (
        f"{name} n={n}: unreached {maxima.keys() - reached}"
    )


def test_every_size_cell_is_checked() -> None:
    """A Scaling clause stating a size bound has a formula here, and back."""
    assert set(FORMULAS) == set(_UNIT), CHECK


def test_grid_sizes_are_cells() -> None:
    """A 2D grid is judged by area, so its stated size bound counts cells."""
    wrong = sorted(
        name
        for name, unit in _UNIT.items()
        if LANGUAGES[name].backend.grid != (unit == "cells")
    )
    assert not wrong, f"{wrong}: a grid states cells, any other source does not"


def check_exhaustive_four_input_size(name: str) -> None:
    """Check the finite maximum beyond the common exhaustive corpus."""
    check_exhaustive_size(name, 4)


def check_exhaustive_size(name: str, n: int) -> None:
    """Compare the bound with every table at the given arity."""
    width = 1 << n
    reached = Reach()
    for value in range(1 << width):
        table = f"{value:0{width}b}"
        check_size_bound(name, n, table, esolangs.generate(name, table), reached)
    check_exact_size(name, n, reached=reached.attained)
