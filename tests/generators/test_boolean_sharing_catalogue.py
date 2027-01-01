"""Every tree-shaped generator shares repeated subtrees, or says why it cannot.

The canonical set (``docs/CONTRIBUTING.md``) shares repeated subtrees.  A
source scan for ``subtree_ids`` cannot tell sharing from folding (the helper
does both), so this measures it: a generator outside the catalogue's
sharing exemptions (each package's ``language.toml`` ``[catalogue]``)
builds a repeated-block table
at most 0.90x its distinct-block twin at some probed arity.  Parity against a
dense table is not judged: a closed form for parity passes it.

A package whose ``tests/plain.py`` sets ``SHARING_ROUTE``, a tuple of its
``ROUTES`` names, names its sharing route: the generator with those routes
switched off (as ``scripts/plain_audit.py`` switches them).  The 0.90 check then
reads that route's programs alone, so a shorter route for distinct tables cannot
hide the sharing, and every shipped program for a repeated table must be no
longer than the route's: sharing that never reaches the output does not pass.
Without ``SHARING_ROUTE`` the shipped programs are measured.
"""

from __future__ import annotations

import random
from collections.abc import Callable

import pytest

import esolangs
from esolangs.generation.projection import essential_inputs
from esolangs.registry import LANGUAGES
from esolangs.registry._backend import Shape
from scripts import plain_audit
from scripts.docs.catalogue import load as _catalogue_load
from scripts.source_units import source_units
from tests.generators.source_support import generator_symbols as _source
from tests.support.generator_support import assert_proved_resource_cap, generator_for
from tests.support.witness_tables import dense, parity

#: Arities probed, smallest first; routes switch with size (Inject shares
#: only through n=4, Back only from n=6, Markont only where its 128-row chunk
#: is a quarter of the table, n=9).
_ARITIES = (4, 5, 6, 8, 9, 11)
_BAR = 0.90


def _catalogue() -> tuple[dict[str, str], dict[str, str]]:
    sharing = _catalogue_load()["sharing"]
    return sharing["local"], sharing["exempt"]


def _tree_generators() -> set[str]:
    return {
        name
        for name, lang in LANGUAGES.items()
        if lang.backend is not None and lang.backend.shape is Shape.TREE
    }


def _blocks(n: int, seed: int) -> tuple[str, str]:
    """``B C C B`` and ``B C D E`` over distinct blocks, every input essential."""
    rng = random.Random(seed)
    while True:
        b, c, d, e = (
            "".join(rng.choice("01") for _ in range(2 ** (n - 2))) for _ in range(4)
        )
        pair = b + c + c + b, b + c + d + e
        if len({b, c, d, e}) == 4 and all(
            len(essential_inputs(t, n)) == n for t in pair
        ):
            return pair


def _sizes(build: Callable[[str], object], n: int) -> tuple[list[int], list[int]]:
    """Return the repeated and the distinct tables' program sizes, eight of each."""
    pairs = [_blocks(n, seed) for seed in range(8)]
    return (
        [source_units(build(t)) for t, _ in pairs],
        [source_units(build(t)) for _, t in pairs],
    )


def _ratio(build: Callable[[str], object], n: int) -> float:
    rep, distinct = _sizes(build, n)
    return sum(rep) / sum(distinct)


def _sharing_route(name: str) -> plain_audit.Routes | None:
    """Return the ``ROUTES`` that ``SHARING_ROUTE`` switches off, if it is set."""
    try:
        chosen = plain_audit.package(name, "tests.plain")
    except ModuleNotFoundError:
        return None
    off = getattr(chosen, "SHARING_ROUTE", None)
    return None if off is None else {route: chosen.ROUTES[route] for route in off}


def test_the_catalogue_names_tree_generators() -> None:
    local, exempt = _catalogue()
    assert set(local) | set(exempt) <= _tree_generators()
    assert not set(local) & set(exempt)
    assert all(reason.strip() for reason in exempt.values())


def test_declared_local_helpers_are_present() -> None:
    """A language-local sharing helper named in the catalogue really is referenced."""
    local, _ = _catalogue()
    for name, token in local.items():
        assert token in _source(name), f"{name} no longer references {token}"


@pytest.mark.parametrize("name", sorted(_tree_generators() - set(_catalogue()[1])))
def test_a_sharing_generator_shrinks_a_repeated_table(name: str) -> None:
    build = generator_for(name)
    assert build is not None
    routes = _sharing_route(name)
    seen = []
    try:
        for n in _ARITIES:
            if routes is None:
                ratio = _ratio(build, n)
            else:
                with plain_audit.without(name, routes):
                    rep, distinct = _sizes(build, n)
                ratio = sum(rep) / sum(distinct)
            if ratio <= _BAR:
                if routes is not None:
                    shipped, _ = _sizes(build, n)
                    assert all(a <= b for a, b in zip(shipped, rep, strict=True)), (
                        f"{name} ships longer repeated-table programs than its "
                        f"sharing route at n={n}: {shipped} against {rep}"
                    )
                return
            seen.append(round(ratio, 2))
    except esolangs.GeneratorCapError:
        assert_proved_resource_cap(name)
        pytest.skip("sharing probe exceeds a proved language resource cap")
    pytest.fail(
        f"{name} shares nothing ({'shipped' if routes is None else 'sharing route'} "
        f"repeated/distinct by arity: {seen}): "
        "share repeated subtrees or record sharing_exempt with the reason "
        "in its language.toml [catalogue]"
    )


#: Every arity is built, where the test above stops at the first that shares:
#: 3 to 9 s a language under load.
@pytest.mark.slow
@pytest.mark.parametrize("name", sorted(_catalogue()[1]))
def test_a_sharing_exemption_is_not_stale(name: str) -> None:
    """An exempt generator still shares nothing: over the bar at every arity.

    A generator that starts sharing passes the test above, so its exemption
    would only hide a later regression; delete the record instead.
    """
    build = generator_for(name)
    assert build is not None
    ratios = {n: round(_ratio(build, n), 3) for n in _ARITIES}
    shared = {n: ratio for n, ratio in ratios.items() if ratio <= _BAR}
    assert not shared, (
        f"{name} shares repeated subtrees now ({shared}): delete its "
        "sharing_exempt so the sharing test checks it"
    )


def test_a_closed_form_for_parity_is_not_sharing() -> None:
    """Parity against dense passed a generator that only knows parity."""

    def closed(table: str) -> str:
        return "p" if table == parity(4) else table

    assert source_units(closed(parity(4))) <= _BAR * source_units(closed(dense(4)))
    assert _ratio(closed, 4) > _BAR
