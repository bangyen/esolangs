"""Render proof cells from each resource column's growth class and unit."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, NamedTuple

COLUMNS = frozenset({"scaling", "execution", "workspace"})
#: How source size grows with the table; a stated generation-time factor
#: beyond it belongs in the language's notes.
SCALING_CLASSES = frozenset({"linear", "T log T", "T**2", "2**T"})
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
#: What backs a class: an argument for every table, a measurement on the
#: supported domain, or a bound the language itself forces.
EVIDENCE = frozenset({"proved", "measured", "lower bound"})
UNITS = {
    "scaling": frozenset({"characters", "lines", "rows", "cells", "codels", "pixels"}),
    "execution": frozenset(
        {"commands", "steps", "rewrites", "lines", "nodes", "instructions"}
    ),
    "workspace": frozenset({"bits"}),
}


@dataclass(frozen=True)
class ResourceDescription:
    """One column's growth class, the unit it counts and what backs it."""

    growth: str
    unit: str
    evidence: str = "proved"

    @property
    def text(self) -> str:
        """Return the ledger's cell; its evidence has a column of its own."""
        return f"{self.growth} in {self.unit}"

    @property
    def statement(self) -> str:
        """Return the public text, naming any evidence short of a proof."""
        if self.evidence == "proved":
            return self.text
        return f"{self.text}, {self.evidence}"


class ResourceDescriptions(NamedTuple):
    """The three independent resource claims."""

    scaling: ResourceDescription
    execution: ResourceDescription
    workspace: ResourceDescription


def _description(column: str, row: object) -> ResourceDescription:
    """Validate one column: ``growth``, ``unit`` and optional ``evidence``."""
    if (
        not isinstance(row, dict)
        or not {"growth", "unit"} <= row.keys()
        or set(row) - {"growth", "unit", "evidence"}
    ):
        raise ValueError(f"invalid {column} resource fields: growth, unit, evidence")
    classes = {
        "scaling": SCALING_CLASSES,
        "execution": EXECUTION_CLASSES,
        "workspace": WORKSPACE_CLASSES,
    }[column]
    growth = row["growth"]
    if not isinstance(growth, str) or growth not in classes:
        raise ValueError(
            f"invalid resource growth class {growth!r} for {column}: "
            f"one of {', '.join(map(repr, sorted(classes)))}"
        )
    if row["unit"] not in UNITS[column]:
        raise ValueError(f"invalid {column} unit {row['unit']!r}")
    evidence = row.get("evidence", "proved")
    if evidence not in EVIDENCE:
        raise ValueError("invalid resource evidence")
    return ResourceDescription(growth, row["unit"], evidence)


def parse_descriptions(data: dict[str, Any]) -> ResourceDescriptions:
    """Validate every resource description."""
    if (
        not isinstance(data, dict)
        or set(data) - {"sparse"} != COLUMNS | {"version", "construction"}
        or data["version"] != 3
        or not isinstance(data["construction"], str)
        or not data["construction"]
    ):
        raise ValueError("invalid resource descriptions schema")
    return ResourceDescriptions(
        _description("scaling", data["scaling"]),
        _description("execution", data["execution"]),
        _description("workspace", data["workspace"]),
    )
