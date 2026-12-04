"""Worst-case packed source size."""

from esolangs.languages.stisp._packed import PackedLookup


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Finite maxima through five, then the length of the fixed lookup."""
    small = (24, 45, 81, 142, 223, 262, 442, 588, 1060)
    return {"F": small[n - 1] if n <= len(small) else PackedLookup.tail(n).size()}
