"""Replay the five- and six-input Collatz Multiverse source maximum."""

from collections import Counter
from itertools import combinations, combinations_with_replacement

from esolangs.languages.collatz_multiverse._constants import _cm_chain, _cm_constants
from esolangs.languages.collatz_multiverse.generator import (
    _cm_cells,
    _cm_codes,
    _cm_emit_address,
    _cm_emit_cells,
    _cm_emit_decoder,
    _cm_host_constants,
    _cm_prune_captures,
    collatz_multiverse,
)


def _few_cells(n: int, count: int, *, invert: bool) -> int:
    # Price all constants without hosting. A capture replaces a pad and
    # removes two longer assignments; dead captures revert to pads.
    slots = 1 << (n - 2)
    needed = {
        *(1 << j for j in range(n - 2)),
        48 + invert,
        *(4 * code for code in range(1, count)),
    }
    lines = _cm_constants(needed)
    # Opposite decoders together set precisely four bits per distinct cell.
    # Pricing their average here is exact because each set bit costs alike.
    _cm_cells(lines, "D", ["k1"] * (2 * count) + [None] * (2 * count), "t")
    # At least one cell has code zero. The other names have at most 3 chars.
    _cm_cells(lines, "A", [None] + ["k60"] * (slots - 1), "s")
    _cm_emit_address(lines, n, list(range(n)), n - 2, 1, invert=invert)
    return len("\n".join(lines))


def _unhosted_cells(n: int, masks: tuple[int, ...], *, invert: bool) -> int:
    cells = [mask ^ (15 if invert else 0) for mask in masks]
    codes = _cm_codes(Counter(cells))
    names = {mask: f"k{4 * code}" for mask, code in codes.items() if code}
    weights = {4 * code for code in range(1, len(codes))}
    needed = {1, 2, 4, 1 << (n - 3), 48 + invert, *weights}
    pending = set(_cm_chain(needed))
    lines = _cm_constants(())
    start = len(lines)
    _cm_emit_decoder(lines, codes, narrow=False, chunk=4)
    _cm_host_constants(lines, start, pending)
    lines += _cm_constants(weights, pending=pending)
    # Omit captures in A. Permuting its cells now preserves its total
    # length and every constant reference. Decoder captures depend only
    # on mask frequencies and the generator's numeric tie-break.
    _cm_emit_cells(lines, cells, names, narrow=False)
    lines += _cm_constants(needed, pending=pending)
    _cm_emit_address(lines, n, list(range(n)), n - 2, 1, invert=invert)
    _cm_prune_captures(lines)
    return len("\n".join(lines))


def verify() -> None:
    """Bound the smaller polarity for every possible distinct-cell count."""
    # Projection only removes cells, address operations and constants.
    # Arrays start on the same parity because constant builds cost two lines.
    for n, cutoff, low_cap, maximum in ((5, 7, 2074, 2082), (6, 12, 3369, 3412)):
        slots = 1 << (n - 2)
        assert (
            max(
                (_few_cells(n, k, invert=False) + _few_cells(n, k, invert=True)) // 2
                for k in range(1, cutoff + 1)
            )
            == low_cap
            < maximum
        )
        for k in range(cutoff + 1, slots + 1):
            # Every multiset is its distinct masks plus the repeated entries.
            prices = (
                min(
                    _unhosted_cells(n, masks + extra, invert=False),
                    _unhosted_cells(n, masks + extra, invert=True),
                )
                for masks in combinations(range(16), k)
                for extra in combinations_with_replacement(masks, slots - k)
            )
            peak = max(prices)
            assert peak <= maximum
            if k == slots:
                assert peak == maximum
        for mask in range(1 << n):
            for bias in (0, 1):
                table = "".join(
                    str(((row & mask).bit_count() ^ bias) & 1) for row in range(1 << n)
                )
                assert len(collatz_multiverse(table)) < maximum


if __name__ == "__main__":
    verify()
