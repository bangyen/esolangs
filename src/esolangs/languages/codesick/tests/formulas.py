"""Source size bounds for generated Codesick programs."""

from checks.certification.resource_formula import _digits, _residuals

_SIZE_MAXIMA = (185, 327, 565, 945, 1655, 2745, 4649, 8896, 17482, 32960)


def source_size(n: int, _program: str) -> int:
    """Give the exact size through eleven inputs and the node cap thereafter."""
    if n <= 11:
        return _SIZE_MAXIMA[n - 2]
    nodes = _residuals(n, include_constants=False)
    return (69 + 10 * _digits(nodes + 1)) * nodes + 45
