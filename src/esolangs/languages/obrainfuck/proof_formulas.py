"""Resource bounds of the oBrainfuck generator from eight inputs."""

from esolangs.languages.brainfuck.proof_formulas import counter_bounds
from esolangs.languages.obrainfuck.generator import counter_widths


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Return the shorter of two rows a cell and the two-counter lookup."""
    if n < 8:
        return {"F": 0}
    packed = 9 * (1 << n) // 4 + 52 * n + 99
    return {"F": min(packed, counter_bounds(n, counter_widths(n)).chars)}


def step_terms(n: int, _: str) -> dict[str, int]:
    """Return the two-counter lookup's step bound, the larger of the two."""
    if n < 8:
        return {"E": 0}
    return {"E": counter_bounds(n, counter_widths(n)).steps}
