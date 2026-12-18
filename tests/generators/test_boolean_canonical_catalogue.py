"""Every generator names its folding mechanism, or why it has none.

The canonical set (``docs/CONTRIBUTING.md``) drops ignored inputs
(``essential_inputs``/``read_at``) and folds constant subtrees
(``constant_span_test``); folding also drops an ignored input, so any of the
three helpers satisfies the ignored piece.  ``docs/limitations.md`` records
the exemptions.  This pins the presence proxy over every boolean generator --
the shape test (``test_generator_shape_is_what_the_catalogue_says``) checks the
behaviour for tree and reducing shapes, this catches a new generator that
quietly drops the helper.  Exceptions live in each package's
``language.toml`` ``[catalogue]`` section (the ``folding_*`` keys), read
through ``scripts/docs/catalogue.py``, so this file names no language.
A helper's presence is not its effect, so the last two tests
measure it at n=8: a constant table at most 0.6x a dense one (largest
measured 0.50x), an ignored input at most half a real one (0.32x, against
0.52x and 0.60x for the two in ``[folding.ignored_read]``).
"""

from __future__ import annotations

import pytest

import esolangs
from esolangs.registry import LANGUAGES
from scripts.docs.catalogue import load as _catalogue_load
from scripts.source_units import source_units
from tests.generators.source_support import generator_symbols as _source
from tests.support.generator_support import assert_proved_resource_cap, generator_for
from tests.support.witness_tables import dense

RESIDUALS = (
    "subtree_ids",
    "decision_layers",
    "reduced_diagram",
    "_residual_ids",
    "SubtreeDiagram",
)
IGNORED = ("essential_inputs", "read_at", "constant_span_test", *RESIDUALS)
CONSTANT = ("constant_span_test", *RESIDUALS)


def _catalogue() -> tuple[dict[str, str], dict[str, str]]:
    folding = _catalogue_load()["folding"]
    return folding["ignored"], folding["constant"]


def _native() -> tuple[dict[str, str], dict[str, str]]:
    folding = _catalogue_load()["folding"]
    return folding["ignored_local"], folding["constant_local"]


def _generators() -> set[str]:
    return {name for name, lang in LANGUAGES.items() if lang.backend is not None}


def _lacking(helpers: tuple[str, ...]) -> set[str]:
    return {
        name
        for name in _generators()
        if not any(helper in _source(name) for helper in helpers)
    }


# Reads every generator's source: ~0.97s alone, past the fast band under load.
@pytest.mark.medium
def test_the_catalogue_covers_exactly_the_exceptions() -> None:
    """Every missing helper has a documented exception or native mechanism."""
    ignored, constant = _catalogue()
    ignored_local, constant_local = _native()
    assert _lacking(IGNORED) == set(ignored) | set(ignored_local), (
        f"{sorted(_lacking(IGNORED) - set(ignored) - set(ignored_local))}: fold "
        f"an ignored input with one of {IGNORED}, or say why not with "
        "folding_ignored = '<reason>' under [catalogue] in its language.toml"
    )
    assert _lacking(CONSTANT) == set(constant) | set(constant_local), (
        f"{sorted(_lacking(CONSTANT) - set(constant) - set(constant_local))}: "
        f"fold a constant span with one of {CONSTANT}, or say why not with "
        "folding_constant = '<reason>' under [catalogue] in its language.toml"
    )
    assert all(reason.strip() for reason in (*ignored.values(), *constant.values()))


def test_native_mechanisms_are_referenced() -> None:
    ignored, constant = _native()
    for name, mechanism in (*ignored.items(), *constant.items()):
        assert mechanism in _source(name), (name, mechanism)


_N = 8


def _folding(key: str) -> set[str]:
    return set(_catalogue_load()["folding"][key])


def _lift(inner: str, at: int, n: int) -> str:
    """``inner`` with an ignored input inserted before its input ``at``."""
    low = n - at
    return "".join(
        inner[row >> (low + 1) << low | row & ((1 << low) - 1)]
        for row in range(2 * len(inner))
    )


def _size(name: str, table: str) -> int:
    build = generator_for(name)
    assert build is not None
    try:
        return source_units(build(table))
    except esolangs.GeneratorCapError:
        assert_proved_resource_cap(name)
        pytest.skip("folding probe exceeds a proved language resource cap")


@pytest.mark.medium
@pytest.mark.parametrize("name", sorted(_generators() - _folding("constant"))[::7])
def test_a_constant_table_folds(name: str) -> None:
    ratio = min(_size(name, bit * 2**_N) for bit in "01") / _size(name, dense(_N))
    assert ratio <= 0.6, (
        f"{name}: constant table {ratio:.2f}x dense at n={_N}; fold it, or "
        "folding_constant = '<reason>' under [catalogue] in its language.toml"
    )


#: Every seventh generator per push; the weekly sweep takes the rest.
_FOLDING_IGNORED = sorted(
    _generators() - _folding("ignored") - _folding("ignored_read")
)
_SAMPLED = _FOLDING_IGNORED[::7]


@pytest.mark.medium
@pytest.mark.parametrize("name", _SAMPLED)
def test_an_ignored_input_costs_under_half_a_real_one(name: str) -> None:
    _check_ignored_cost(name)


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "the sample hid five generators over the bound: Inject, SLOW ACV "
    "MAMMALIAN, Markont, Quassaunt and Unlambda (feb437940, 4c347ac66, "
    "9108c25ec, ed75fc69e)"
)
@pytest.mark.parametrize("name", sorted(set(_FOLDING_IGNORED) - set(_SAMPLED)))
def test_every_unsampled_ignored_input_costs_under_half_a_real_one(
    name: str,
) -> None:
    _check_ignored_cost(name)


def _check_ignored_cost(name: str) -> None:
    inner = dense(_N - 1)
    base = _size(name, inner)
    real = _size(name, dense(_N)) - base
    costs = [_size(name, _lift(inner, at, _N - 1)) - base for at in (0, 3, _N - 1)]
    assert max(costs) <= max(real, 0) / 2, (
        f"{name}: an ignored input costs {costs} units against {real} for a "
        "real one; fold it, or folding_ignored = '<reason>' under [catalogue] "
        "in its language.toml"
    )
