"""Finite SStack source maxima."""

_EXACT_SIZES = (39, 69, 147, 303, 570, 1128, 2226)


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """F is the exact size through seven inputs."""
    return {"F": _EXACT_SIZES[n - 1] if n <= len(_EXACT_SIZES) else 0}
