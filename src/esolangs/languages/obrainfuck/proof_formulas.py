"""Resource bounds of the oBrainfuck generator."""

from esolangs.generation.raw_index import add, chain_inputs, read
from esolangs.languages.brainfuck.proof_formulas import LookupBounds, counter_bounds
from esolangs.languages.obrainfuck.generator import SUMMED


def walk_bounds(n: int) -> LookupBounds:
    """Price the walk over ``n`` inputs, priced a pair as brainfuck's."""
    moves = max(0, n - 1 - SUMMED)
    lead = n - 1 - moves
    stride = 2 << moves
    strides = max(1, -(-(lead - 1) // stride))
    pairs = 1 << (n - 1)
    chars = 3 * pairs - 1 + strides * stride - lead + 1
    chars += len(chain_inputs([0] * lead, strides - 1)) + 3 * stride + 6
    chars += moves * (len(read(2)) + 3) + stride - 2
    chars += len(read(2)) + 6 + 2 + 23 + len(add(48, 2)) + 1
    # Up to 256 strides carry the count, the first of them all of it; a raw sum
    # stays in a byte, and the reads, fix and print loop.
    steps = chars + (2 * stride + 4) * 255 * 129 + 256 * (stride + 1)
    steps += lead * 6 * 255 + 600 + (moves + 2) * 6 * 15
    # A cell of the layout may be negative, and the walk may wrap round.
    away = 256 * stride
    right = 2 * pairs + strides * stride + 3
    tape = 9 * pairs + strides * stride + 3 + away + 3 * 7
    return LookupBounds(chars, steps, tape, max(away, right))


def _lookups(n: int) -> list[LookupBounds]:
    found = [walk_bounds(n)]
    return [*found, counter_bounds(n)] if n >= 8 else found


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Return the shorter lookup's bound, or the exhaustive maximum."""
    if n <= 4:
        return {"F": (37, 82, 135, 152)[n - 1]}
    return {"F": min(lookup.chars for lookup in _lookups(n))}


def step_terms(n: int, _: str) -> dict[str, int]:
    """Return the slower lookup's bound."""
    return {"E": max(lookup.steps for lookup in _lookups(max(n, 3)))}


def tape_terms(n: int, _: str) -> dict[str, int]:
    """Return the lookups' larger tape and reach."""
    lookups = _lookups(max(n, 3))
    return {
        "V": max(lookup.tape for lookup in lookups),
        "P": max(lookup.pointer for lookup in lookups),
    }
