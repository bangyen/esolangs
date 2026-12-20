"""Snapshot-bit bounds."""

from esolangs.languages.stisp._packed import NestedLookup


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """C marks constants and row equations, W a nested lookup's list and frames."""
    code = program.replace("\n", "")
    nested = n >= 8 and "->m[]=(" in code
    return {
        "C": int(code.endswith("->s[]")),
        "W": 8 * NestedLookup.plan(n).atoms() + 1 if nested else 0,
    }
