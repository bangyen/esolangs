"""Router lengths and numbered tape payload bounds."""

from esolangs.languages.backstroke.descriptor import ONE, ZERO


def _digits(stop: int) -> int:
    """Sum decimal widths from zero through stop-1."""
    total = stop
    power = 10
    while power < stop:
        total += stop - power
        power *= 10
    return total


def size_terms(n: int, _: str) -> dict[str, int]:
    """Price both router permutations, the inputs and all but one long entry."""
    total = 10 * n + 10 * (1 << n) - 3
    for remaining in range(n):
        # The low router is always ``[1 (0)]``: two entries.
        high = 2 + 3 * remaining + (1 << remaining)
        total += 2 + high + 8 + _digits(2) + _digits(high)
    return {"S": total + (len(ZERO) + len(ONE) + 2 if n >= 7 else 0)}


def workspace_terms(n: int, source: str) -> dict[str, int]:
    """Price the tape, pointer and flags of the selected layout."""
    if n >= 7:
        cells = source.count("[")
        width = max(1, cells.bit_length())
        if " ".join(source.split()).startswith(f"{ZERO} {ONE} "):
            # All cells after the prefix and routers are answer IDs 1 or 2.
            control = 3 * n + 2
            tape = 2 * (cells - control) + control * control.bit_length()
        else:
            tape = cells * width
        return {"W": tape + width + 3}
    rows = 1 << n
    # Every A_i is ``[1 (0)]``: ID 2 in n cells, then one ID per B_i.
    fresh = n + 3
    router_bits = 2 * n + sum(i.bit_length() for i in range(3, fresh))

    def price(row: int, prefix: int, zero: int, one: int) -> int:
        # A single one followed by zeros makes the larger zero ID prevalent.
        return prefix + (rows - 1) * zero + one + (3 * n + row).bit_length() + 2

    # With uniform high inputs both entries are fresh: the minority one
    # appears first, giving all remaining entries the larger ID.
    best = max(
        price(0, n + router_bits, fresh.bit_length(), 1),
        price(rows - 1, n + router_bits, (fresh + 1).bit_length(), fresh.bit_length()),
    )
    for j in range(1, n):
        second = j + 3
        width = second.bit_length()
        routers = router_bits + fresh.bit_length() - width
        prefix = routers + j + (n - j) * width
        suffix = (1 << (n - j)) - 1
        # Reuse the second input ID thereafter. When it is a one, this
        # also maximizes the pointer. When zero, the row already starts
        # with a one: later ones gain at most one pointer bit in total
        # and each loses at least two tape bits.
        best = max(
            best,
            price(suffix, prefix, (fresh + 1).bit_length(), 1),
            price(rows - 1 - suffix, prefix, (fresh + 1).bit_length(), width),
        )
    return {"W": best}
