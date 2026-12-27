"""Every tree-shaped generator shares repeated subtrees, or says why it cannot.

The canonical set (``docs/CONTRIBUTING.md``) shares repeated subtrees.  A
source scan for ``subtree_ids`` cannot tell sharing from folding (the helper
does both), so this measures it: a generator outside the catalogue's
sharing exemptions (each package's ``language.toml`` ``[catalogue]``)
builds a repeated-block table
at most 0.90x its distinct-block twin at some probed arity.  Parity against a
dense table is not judged: a closed form for parity passes it.
"""

from __future__ import annotations

import random
from collections.abc import Callable

import pytest

import esolangs
from esolangs.generation.projection import essential_inputs
from esolangs.registry import LANGUAGES
from esolangs.registry._backend import Shape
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


def _ratio(build: Callable[[str], object], n: int) -> float:
    pairs = [_blocks(n, seed) for seed in range(8)]
    rep = sum(source_units(build(t)) for t, _ in pairs)
    return rep / sum(source_units(build(t)) for _, t in pairs)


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
    seen = []
    try:
        for n in _ARITIES:
            ratio = _ratio(build, n)
            if ratio <= _BAR:
                return
            seen.append(round(ratio, 2))
    except esolangs.GeneratorCapError:
        assert_proved_resource_cap(name)
        pytest.skip("sharing probe exceeds a proved language resource cap")
    pytest.fail(
        f"{name} shares nothing (repeated/distinct by arity: {seen}): "
        "share repeated subtrees or record sharing_exempt with the reason "
        "in its language.toml [catalogue]"
    )


def test_a_closed_form_for_parity_is_not_sharing() -> None:
    """Parity against dense passed a generator that only knows parity."""

    def closed(table: str) -> str:
        return "p" if table == parity(4) else table

    assert source_units(closed(parity(4))) <= _BAR * source_units(closed(dense(4)))
    assert _ratio(closed, 4) > _BAR
