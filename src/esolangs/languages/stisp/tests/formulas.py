"""Worst-case packed source size."""

from esolangs.languages.stisp._packed import NestedLookup


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Finite maxima through seven, then the length of the fixed lookup."""
    small = (24, 45, 81, 142, 223, 250, 418)
    return {"F": small[n - 1] if n <= len(small) else NestedLookup.plan(n).size()}
