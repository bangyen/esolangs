"""Render proof cells from explicit claims and checked formatting templates."""

from __future__ import annotations

from dataclasses import dataclass
from string import Formatter
from typing import Any, NamedTuple

from .resource_formula import arity_cases, describe_cases, source_term_names

COLUMNS = frozenset({"scaling", "execution", "workspace"})
#: How source size grows with the table; a stated generation-time factor
#: beyond it belongs in the clause.
SCALING_CLASSES = frozenset({"linear", "T log T", "T**2", "2**T"})
#: What backs a scaling class: an argument for every table, a measurement on
#: the supported domain, or a bound the language itself forces.
SCALING_EVIDENCE = frozenset({"proved", "measured", "lower bound"})
#: ``sqrt T`` and ``T**(2/3)`` admit a poly n factor: a planar walk to one
#: of T cells, or a block select then an in-block phase shift.  ``T log**2 T``
#: is Bitwise Cyclic Tag's compiled diagram: m^2/2 passes over ~T commands.
EXECUTION_CLASSES = frozenset(
    {"poly n", "sqrt T", "T**(2/3)", "linear", "T log T", "T log**2 T", "unmeasured"}
)
#: ``T**2`` is Kiss's shared levels: each of O(T/log T) selector thunks holds
#: a continuation chain of O(T log T) atoms until the leaves force it.
WORKSPACE_CLASSES = frozenset(
    {"poly n", "sqrt T", "linear", "unmeasured", "T log T", "T**2"}
)
_FIELDS = frozenset({"claim", "formula", "unit", "first", "previous"})


@dataclass(frozen=True)
class ResourceDescription:
    """A rendered clause retaining its growth class, unit and claim kind."""

    growth: str
    clause: str
    unit: str | None
    claim: str | None
    evidence: str = "proved"

    @property
    def text(self) -> str:
        """Return the ledger's cell; its evidence has a column of its own."""
        return f"{self.growth}: {self.clause}"

    @property
    def statement(self) -> str:
        """Return the public text, naming any evidence short of a proof."""
        if self.evidence == "proved":
            return self.text
        return f"{self.growth}, {self.evidence}: {self.clause}"

    @property
    def bounded(self) -> bool:
        """Whether this claim has a measured resource formula."""
        return self.claim is not None


class ResourceDescriptions(NamedTuple):
    """The three independent resource claims."""

    scaling: ResourceDescription
    execution: ResourceDescription
    workspace: ResourceDescription


def _growth(column: str, value: object) -> str:
    """Validate the declared growth class without inspecting prose."""
    classes = {
        "scaling": SCALING_CLASSES,
        "execution": EXECUTION_CLASSES,
        "workspace": WORKSPACE_CLASSES,
    }[column]
    if not isinstance(value, str) or value not in classes:
        raise ValueError(
            f"invalid resource growth class {value!r} for {column}: "
            f"one of {', '.join(map(repr, sorted(classes)))}"
        )
    return value


def _evidence(column: str, raw: dict[str, Any]) -> str:
    """Validate a scaling claim's evidence; the other columns state none."""
    if "evidence" not in raw:
        return "proved"
    value = raw["evidence"]
    if column != "scaling" or value not in SCALING_EVIDENCE:
        raise ValueError("invalid resource evidence")
    return str(value)


def source_terms(value: object) -> tuple[frozenset[str], str]:
    """Read source term declarations without importing their provider."""
    if (
        not isinstance(value, dict)
        or set(value) != {"names", "provider"}
        or not isinstance(value["provider"], str)
    ):
        raise ValueError("invalid resource source term declaration")
    return source_term_names(value["names"]), value["provider"]


def formula_record(data: dict[str, Any], column: str) -> dict[str, Any]:
    """Resolve a formula shared by two claims with separate scopes and units."""
    row: dict[str, Any] = data[column]
    if "formula_ref" not in row:
        return row
    reference = row["formula_ref"]
    formula_fields = {"expression", "cases", "source_terms"}
    if (
        not isinstance(reference, str)
        or reference not in COLUMNS - {column}
        or set(row) & (formula_fields | {"provider", "qualitative"})
    ):
        raise ValueError("invalid resource formula reference")
    owner = data[reference]
    if "formula_ref" in owner or len(set(owner) & {"expression", "cases"}) != 1:
        raise ValueError("resource formula reference needs a direct expression owner")
    return {key: value for key, value in row.items() if key != "formula_ref"} | {
        key: owner[key] for key in formula_fields & owner.keys()
    }


def _description(column: str, row: dict[str, Any]) -> ResourceDescription:
    """Validate and render one quantitative or qualitative resource claim."""
    if "qualitative" in row:
        raw = row["qualitative"]
        if (
            column != "scaling"
            or set(row) != {"qualitative"}
            or not isinstance(raw, dict)
            or set(raw) - {"evidence"} != {"growth", "text"}
            or not isinstance(raw["text"], str)
            or not raw["text"]
        ):
            raise ValueError("invalid qualitative resource description")
        return ResourceDescription(
            _growth(column, raw["growth"]),
            raw["text"],
            None,
            None,
            _evidence(column, raw),
        )
    raw = row.get("description")
    fields = {"growth", "claim", "template"}
    kinds = {"expression", "cases", "provider"} & row.keys()
    if (
        len(kinds) != 1
        or not isinstance(raw, dict)
        or set(raw) - {"evidence"}
        != (fields | {"formula"} if "provider" in kinds else fields)
    ):
        raise ValueError("invalid resource description fields")
    names: frozenset[str] = frozenset()
    if "source_terms" in row:
        if "provider" in kinds:
            raise ValueError("resource source terms require an expression or cases")
        names, _ = source_terms(row["source_terms"])
    if not isinstance(raw["claim"], str) or raw["claim"] not in {
        "worst",
        "at most",
        "exact",
        "race",
    }:
        raise ValueError("invalid resource claim kind")
    if (raw["claim"] == "race") != ("race" in row):
        raise ValueError("a race claim and its raced routes come together")
    if raw["claim"] in {"worst", "exact"} and not row.get("exact"):
        raise ValueError("exact resource claim needs an exactness check")
    unit = row.get("unit")
    first = row.get("first")
    template = raw["template"]
    if (
        not isinstance(unit, str)
        or not unit
        or type(first) is not int
        or first < 1
        or not isinstance(template, str)
    ):
        raise ValueError("invalid resource description values")
    formula = (
        describe_cases(arity_cases(row["cases"], names), first, unit)
        if "cases" in row
        else row.get("expression", raw.get("formula"))
    )
    if not isinstance(formula, str) or not formula:
        raise ValueError("invalid resource description formula")
    placeholders = set()
    try:
        for _, field, spec, conversion in Formatter().parse(template):
            if field is not None:
                if field not in _FIELDS or spec or conversion:
                    raise ValueError("invalid resource description placeholder")
                placeholders.add(field)
    except ValueError as error:
        raise ValueError("invalid resource description template") from error
    if not {"claim", "formula"} <= placeholders:
        raise ValueError("resource description must render its claim and formula")
    if "cases" in row and "unit" in placeholders:
        # Rendered cases already end in the unit.
        raise ValueError("resource cases render their unit; drop {unit}")
    clause = template.format(
        claim=raw["claim"],
        formula=formula,
        unit=unit,
        first=first,
        previous=first - 1,
    )
    exact = row.get("exact")
    if isinstance(exact, list):
        # A bound attained only at listed arities says which: Piet's and
        # Collatz's unqualified "worst" were false past them.
        prefix = sorted(exact) == list(range(first, max(exact) + 1))
        clause += f" (exact≤{max(exact)})" if prefix else f" (exact={_ranges(exact)})"
    if "race" in row:
        raced = row["race"]
        if not isinstance(raced, dict) or not isinstance(raced.get("arities"), list):
            raise ValueError("invalid resource race fields")
        clause += f" (race={_ranges(raced['arities'])})"
    return ResourceDescription(
        _growth(column, raw["growth"]),
        clause,
        unit,
        raw["claim"],
        _evidence(column, raw),
    )


def _ranges(values: list[int]) -> str:
    """Return sorted arities as runs: [1, 3, 4, 5] -> '1,3..5'."""
    runs: list[list[int]] = []
    for n in sorted(values):
        if runs and n == runs[-1][1] + 1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    return ",".join(
        str(a) if a == b else f"{a},{b}" if b == a + 1 else f"{a}..{b}" for a, b in runs
    )


def parse_descriptions(data: dict[str, Any]) -> ResourceDescriptions:
    """Validate every resource description without importing formula providers."""
    if (
        not isinstance(data, dict)
        or set(data) - {"witnesses", "corpus", "sparse"}
        != COLUMNS | {"version", "construction"}
        or type(data["version"]) is not int
        or data["version"] != 2
        or not isinstance(data["construction"], str)
        or not data["construction"]
        or any(
            not isinstance(data[key], str)
            for key in {"witnesses", "corpus"} & data.keys()
        )
        or ("sparse" in data and not isinstance(data["sparse"], dict))
        or any(not isinstance(data[c], dict) for c in COLUMNS)
    ):
        raise ValueError("invalid resource descriptions schema")
    return ResourceDescriptions(
        _description("scaling", formula_record(data, "scaling")),
        _description("execution", formula_record(data, "execution")),
        _description("workspace", formula_record(data, "workspace")),
    )
