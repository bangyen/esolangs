"""Size witnesses for the short trees and long walks."""

from itertools import permutations, product

_PERMS = tuple(permutations(range(4)))


def _short_table(n: int) -> str:
    """Identity, XOR, controlled XOR, and a selector of binary cofactors."""
    if n <= 2:
        return "".join(str(row.bit_count() % 2) for row in range(1 << n))
    if n == 3:
        return "".join(
            str(int(d ^ (a and b))) for a, b, d in product((False, True), repeat=3)
        )
    return "".join(
        str(int((not c if b else c ^ d) if a else c and (b or d)))
        for a, b, c, d in product((False, True), repeat=4)
    )


def _packed_peak(n: int) -> str:
    """Each pair once a block of four, in a hashed order; the first pair 00.

    Equal pair counts cost the packed walk the most, and row 1 then reads
    every input into the head and lands on a 0 with the select bit set.
    """
    blocks = (
        _PERMS[(b * 2654435761 >> 16) % 24 if b else 0] for b in range(1 << n - 3)
    )
    return "".join(f"{pair:02b}" for block in blocks for pair in block)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return maximizing short trees and sparse walks."""
    if n <= 4:
        return (_short_table(n),)
    if n in (5, 6):
        bits = 0xD853BE2B if n == 5 else 0xF4238A75213E7B85
        return (f"{bits:0{1 << n}b}",)
    if n == 7:
        # Balanced with 36 shared labels in each input order.
        return (f"{0xA9383F1D3B165C5A372437F00E47D629:0128b}", _packed_peak(7))
    if n == 8:
        zeros = {26, 52, 53, 63, 88, 124, 127, 153, 172, 187, 221, 254}
        return (
            "".join("0" if row in zeros else "1" for row in range(256)),
            _packed_peak(8),
        )
    count = 5 if n == 10 else 4 if n <= 13 else 3 if n <= 18 else 2 if n <= 35 else 1
    if n == 9:
        count = 7
    edge = (count - 1).bit_length()
    table = bytearray(b"1") * (1 << n)
    extra = (_packed_peak(n),) if n == 9 else ()
    keys = (0, *range(1, 8, 2)) if n == 10 else range(n == 9, count + (n == 9))
    for key in keys:
        if edge:
            prefix = f"{key:0{edge}b}"
            row = int(prefix + "1" * (n - 2 * edge) + prefix[::-1], 2)
        else:
            row = (1 << n) - 1
        table[row] = ord("0")
    return (table.decode(), *extra)
