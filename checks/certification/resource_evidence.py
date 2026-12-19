"""Resource formulas with explicit scope, units and execution witnesses."""

from __future__ import annotations

import importlib
import inspect
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, cast

from esolangs.registry import LANGUAGES

from .fragments import section
from .resource_description import formula_record, parse_descriptions, source_terms
from .resource_formula import (
    TermProvider,
    arity_cases,
    case_formula,
    expression_formula,
)

PACKAGES = Path(__file__).resolve().parents[2] / "src/esolangs/languages"
COLUMNS = frozenset({"execution", "workspace", "scaling"})
Formula = Callable[[int, str], int | float | Fraction]
_UNITS = frozenset(
    {
        "commands",
        "steps",
        "rewrites",
        "nodes",
        "instructions",
        "lines",
        "rows",
        "characters",
        "cells",
        "codels",
        "pixels",
        "bits",
    }
)


@dataclass(frozen=True)
class Race:
    """Raced routes pinned at some arities: each route's exact worst case there.

    ``provider(table)`` gives every route's emitted size; the generator ships
    their minimum, so the cell's formula is the least route maximum.
    """

    provider: Callable[[str], dict[str, int]]
    maxima: dict[int, dict[str, int]]


@dataclass(frozen=True)
class ResourceBound:
    """One bound and its existing measurement scope; exactness can vary by arity."""

    formula: Formula
    exact: bool | frozenset[int]
    arities: tuple[int, ...]
    first: int
    unit: str
    race: Race | None = None


def _arities(value: object) -> tuple[int, ...]:
    """Validate a nonempty sequence of distinct positive arities."""
    if (
        not isinstance(value, list)
        or not value
        or any(type(n) is not int or n < 1 for n in value)
        or len(set(value)) != len(value)
    ):
        raise ValueError("resource arities must be distinct positive integers")
    return tuple(value)


def _provider(language: str, reference: object) -> Callable[..., object]:
    """Resolve only an owned, explicitly named formula provider."""
    if not isinstance(reference, str):
        raise ValueError("resource provider must be a module:function reference")
    module, separator, function = reference.partition(":")
    prefix = f"esolangs.languages.{LANGUAGES[language].id}."
    if not separator or not module.startswith(prefix) or not function.isidentifier():
        raise ValueError("resource provider must belong to its language")
    provider = getattr(importlib.import_module(module), function, None)
    if (
        not inspect.isfunction(provider)
        or provider.__module__ != module
        or provider.__name__ != function
    ):
        raise ValueError("resource provider is not an owned function")
    return provider


def _race(
    language: str,
    value: object,
    arities: tuple[int, ...],
    *,
    exact: bool | frozenset[int],
) -> Race:
    """Validate raced routes: a provider and each route's maxima per race arity."""
    if not isinstance(value, dict) or set(value) != {"provider", "arities", "routes"}:
        raise ValueError("invalid resource race fields")
    raced = _arities(value["arities"])
    routes = value["routes"]
    if (
        not set(raced) <= set(arities)
        or exact is True
        or (isinstance(exact, frozenset) and exact & set(raced))
    ):
        raise ValueError("race arities must be measured and not exact")
    if (
        not isinstance(routes, dict)
        or not routes
        or any(
            not isinstance(maxima, list)
            or len(maxima) != len(raced)
            or any(type(m) is not int or m < 1 for m in maxima)
            for maxima in routes.values()
        )
    ):
        raise ValueError("each raced route needs one maximum per race arity")
    return Race(
        cast(Callable[[str], dict[str, int]], _provider(language, value["provider"])),
        {
            n: {route: maxima[i] for route, maxima in routes.items()}
            for i, n in enumerate(raced)
        },
    )


def parse_bounds(language: str, data: dict[str, Any]) -> dict[str, ResourceBound]:
    """Validate formula records without interpreting proof prose."""
    descriptions = parse_descriptions(data)
    backend = LANGUAGES[language].backend
    if backend is None:
        raise ValueError("resource evidence requires a Boolean generator")
    generate = backend.generate
    construction = f"{generate.__module__}:{generate.__name__}"
    if data["construction"] != construction:
        raise ValueError("resource construction does not match its backend")
    found = {}
    for column in COLUMNS & data.keys():
        if not getattr(descriptions, column).bounded:
            continue
        row = formula_record(data, column)
        required = {
            "exact",
            "arities",
            "first",
            "unit",
            "description",
        }
        if not isinstance(row, dict) or set(row) - {"race"} not in (
            required | {"expression"},
            required | {"expression", "source_terms"},
            required | {"provider"},
            required | {"cases"},
            required | {"cases", "source_terms"},
        ):
            raise ValueError("invalid resource bound fields")
        arities = _arities(row["arities"])
        exact = row["exact"]
        if type(exact) is not bool:
            exact = frozenset(_arities(exact))
        if type(row["first"]) is not int or row["first"] < 1:
            raise ValueError("resource scope must start at a positive arity")
        unit = row["unit"]
        if not isinstance(unit, str) or unit not in _UNITS:
            raise ValueError("invalid resource unit")
        if column == "workspace" and unit != "bits":
            raise ValueError("workspace bounds measure bits")
        if column == "execution" and unit not in {
            "commands",
            "steps",
            "rewrites",
            "lines",
            "nodes",
            "instructions",
        }:
            raise ValueError("execution bounds require a command unit")
        if column == "scaling" and unit not in {
            "characters",
            "lines",
            "rows",
            "cells",
            "codels",
            "pixels",
        }:
            raise ValueError("scaling bounds require an emitted source unit")
        formula: Formula
        names: frozenset[str] = frozenset()
        terms = None
        if "source_terms" in row:
            names, reference = source_terms(row["source_terms"])
            terms = names, cast(TermProvider, _provider(language, reference))
        if "expression" in row:
            if not isinstance(row["expression"], str):
                raise ValueError("resource expression must be text")
            formula = expression_formula(row["expression"], terms)
        elif "cases" in row:
            formula = case_formula(arity_cases(row["cases"], names), terms)
        else:
            formula = cast(Formula, _provider(language, row["provider"]))
        race = None
        if "race" in row:
            if column != "scaling":
                raise ValueError("only size bounds race routes")
            race = _race(language, row["race"], arities, exact=exact)
        found[column] = ResourceBound(
            formula,
            exact,
            arities,
            row["first"],
            unit,
            race,
        )
    if not {"execution", "workspace"} <= found.keys():
        raise ValueError("resource evidence requires execution and workspace bounds")
    return found


def resource_cases(
    language: str, arity: int
) -> tuple[tuple[str, ...] | None, tuple[str, ...]]:
    """Return a replacement corpus or additional witnesses from one declaration."""
    path = PACKAGES / LANGUAGES[language].id / "language.toml"
    data = section(path, "resource_evidence") or {}
    corpus = _case_tables(language, arity, data, "corpus")
    if corpus is not None:
        return corpus, ()
    return None, _case_tables(language, arity, data, "witnesses") or ()


def _case_tables(
    language: str, arity: int, data: dict[str, Any], field: str
) -> tuple[str, ...] | None:
    reference = data.get(field)
    if reference is None:
        return None
    provider = cast(
        Callable[[int], tuple[str, ...] | None], _provider(language, reference)
    )
    tables = provider(arity)
    if tables is None and field == "corpus":
        return None
    if not isinstance(tables, tuple) or any(
        not isinstance(table, str) or len(table) != 1 << arity or table.strip("01")
        for table in tables
    ):
        raise ValueError(f"{language}: invalid resource witness at arity {arity}")
    return tables


def resource_bounds(language: str) -> dict[str, ResourceBound]:
    """Read validated resource records from the owning language."""
    path = PACKAGES / LANGUAGES[language].id / "language.toml"
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return parse_bounds(language, data["resource_evidence"])
