"""Executed command and snapshot-bit bounds."""

from esolangs.runtime.memory import parse_int_memory


def _bits(value: int) -> int:
    return (value.bit_length() or 1) + (value < 0)


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Measure the initial image and identify the native constant reader."""
    cells = parse_int_memory(program)
    return {"B": sum(map(_bits, cells)), "R": len(cells), "C": int(cells[0] == -1)}


_SIZE_MAXIMA = (
    396,
    606,
    900,
    1368,
    2281,
    4186,
    7920,
    13032,
    21038,
    37236,
    72057,
    141697,
    280962,
    575795,
)


def source_terms(n: int, _program: str) -> dict[str, int]:
    """Return the unfolded layout maximum in the finite regime."""
    return {"D": _SIZE_MAXIMA[n - 5]}
