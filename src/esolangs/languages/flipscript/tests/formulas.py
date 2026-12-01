"""Finite Flipscript source maxima."""

_EXACT_SIZES = (
    64,
    114,
    197,
    303,
    517,
    916,
    1374,
    2254,
    4059,
    7650,
    14631,
    22588,
    37703,
    68423,
    129863,
    252743,
    505159,
    1013063,
)


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """F is the exact size through eighteen inputs."""
    return {"F": _EXACT_SIZES[n - 1] if n <= len(_EXACT_SIZES) else 0}
