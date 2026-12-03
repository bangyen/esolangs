"""Bounds on emitted characters and written workspace."""

from decimal import Decimal

from esolangs.generation.decision import saturated_residual_levels


def _constant_answer(p: str) -> int | None:
    """Native constants have no state factor before their input powers."""
    tokens = p.split()
    if not tokens:
        return None
    head = tokens[0].split("*")[0]
    if "^" in head:
        return 0
    return 1 if head == "2" else None


def _diagram_cap(n: int) -> int:
    """The maximal internal-state count: each depth's unequal-halves cap."""
    height = saturated_residual_levels(n)
    # In the saturated suffix, the unequal-half counts telescope.
    return (1 << (n - height)) + (1 << (1 << height)) - 3


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Bound the decimal widths of a state prime and an input prime."""
    states = _diagram_cap(n)

    def width(count: int) -> int:
        # Rosser and Schoenfeld (3.13), with the first five primes checked directly.
        return Decimal(2 * count * count.bit_length()).adjusted() + 1

    return {"C": states, "D": width(1 + n + states), "I": width(1 + n)}


def _primes(count: int) -> list[int]:
    """The first ``count`` primes."""
    out: list[int] = []
    p = 2
    while len(out) < count:
        if all(p % q for q in out):
            out.append(p)
        p += 1
    return out


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Measure the prime-factor storage for the constant or state layout."""
    bl = int.bit_length
    if (value := _constant_answer(program)) is not None:
        return {
            "C": 1,
            "V": value,
            "B": sum(map(bl, _primes(n + value)[value:])),
            "P": 0,
        }
    return {
        "C": 0,
        "V": 0,
        "B": sum(map(bl, _primes(n + 1)[1:])),
        "P": bl(_primes(n + 1 + _diagram_cap(n))[-1]),
    }
