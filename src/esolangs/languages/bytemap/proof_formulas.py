"""Exact command counts and worst source sizes of the Bytemap layouts."""

from collections.abc import Iterator
from functools import cache


def _tree_commands(n: int) -> int:
    """Take the farther horizontal exit and either vertical exit each time."""
    rx, ry = 48 << ((n + 1) // 2), 48 << (n // 2)
    # The startup rail ends two rows above the root, then turns twice.
    commands = (rx + 219) // 220 + (ry + 217) // 220 + 2
    for depth in range(n):
        commands += 2  # read and compare
        if depth % 2:
            ry //= 2
            # Exit eight rows away, approach two rows short of the child.
            commands += (ry - 10 + 219) // 220 + 2
        else:
            rx //= 2
            # The child's read is four cells left of its center, so the
            # left rail spans rx - 16 and the right rail spans rx - 24.
            commands += (rx - 16 + 219) // 220
    return commands + 2  # print and halt


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Count the fixed reader and the last page, reachable by its counter."""
    lines = program.splitlines()
    reader = bytes.fromhex(lines[0])
    if reader[0] == 0x56:
        return {"E": _tree_commands(n)}
    if len(lines) == 1:
        return {"E": n + 2}

    # Reads, counter arithmetic and slot-to-slot hops have fixed successors.
    col = commands = 0
    while reader[col] != 0x52:
        op = reader[col]
        col += {0x1A: 4, 0xA0: 8, 0xA2: 8}.get(op, reader[col + 1])
        commands += 1
    header = bytes.fromhex(lines[1])
    b0 = header.index(0x52) + 2
    col += header[col + 1]
    commands += 2  # down and right onto the return rail
    while col - b0 > 240:
        col -= header[col + 9]
        commands += 2
    commands += 2  # final counter copy and header entry jump

    # Each skipped page takes nine commands and every counter value is
    # attainable. Both kinds of selected header take one dispatch command
    # on a multi-page layout, including the final page's unconditional jump.
    pages = (len(lines) - 1) // 130 if header[b0 + 8] == 0xC3 else 1
    strip = 6 if lines[2].startswith("00") else 11
    return {"E": commands + 9 * (pages - 1) + int(pages > 1) + strip}


def _paged_size(n: int) -> int:
    """Count the all-essential layout, attained by parity through arity 59."""
    low = min(n, 7)
    middle = min(n - low, 4)
    high = n - low - middle
    rows, blocks, pages = 1 << low, 1 << middle, 1 << high
    high_bytes = (high + 7) // 8
    counters = 1 + bool(middle) + high_bytes
    slot = counters + 5 + 2 * max(1, high_bytes)

    # A first read per counter uses four bytes, the others twenty.
    segments = 1
    used = 0
    reader = 0
    for i in range(n):
        unit = 4 if i in (0, high, high + middle) else 20
        if used + unit > 220 - slot:
            segments += 1
            used = 8
        used += unit
        reader += unit

    fixups = 1 + 2 * bool(middle) + bool(high)
    reader += 8 * (fixups + segments) + (segments + 1) * (2 + slot)
    return_rail = reader - slot + 10
    b0 = blocks + 14 if middle else 7
    strip = b0 + (28 if middle else 10)
    answer_row = blocks + 4 * bool(middle)
    later_headers = max(0, pages - 2) * (b0 + 20) + (b0 + 10) * bool(high)
    # Each skipped page widens two answer rows with its carry and clear.
    widening = 2 * b0 + 32 + counters - 2 * answer_row
    cells = (
        reader
        + return_rail
        + pages * (strip + rows * answer_row)
        + later_headers
        + (pages - 1) * widening
    )
    return 2 * cells + pages * (rows + 2)


def _tree_size(n: int) -> int:
    """Sum visible right edges by dyadic row blocks and relay residues."""
    horizontal, vertical = (n + 1) // 2, n // 2
    rx, ry = 48 << horizontal, 48 << vertical
    hop = 220

    def pieces(depth: int) -> Iterator[tuple[int, int, int, int]]:
        """Local row intervals, one residue per interval, and edge offsets."""
        center = ry >> depth
        # Horizontal children have identical row supports. Only the right
        # child contributes to their edge, including on the parent's row.
        yield center, center + 1, center % hop, 12 if depth < vertical else 0
        if depth < vertical:
            half = center // 2
            # Relays start eight rows away and stop before the short turn.
            yield center - half + 3, center - 7, (center - 8) % hop, 2
            yield center + 8, center + half - 2, (center + 8) % hop, 2
            for turn in (center - half + 2, center + half - 2):
                yield turn, turn + 1, turn % hop, 2

    def below(depth: int, lo: int, hi: int, residue: int) -> int:
        if depth == vertical:
            return (hi - 1 - residue) // hop - (lo - 1 - residue) // hop
        center = ry >> depth
        count = 0
        if lo < min(center, hi):
            count += uncovered(depth + 1, lo, min(center, hi), residue)
        if max(center, lo) < hi:
            count += uncovered(
                depth + 1,
                max(center, lo) - center,
                hi - center,
                (residue - center) % hop,
            )
        return count

    @cache
    def uncovered(depth: int, lo: int, hi: int, residue: int) -> int:
        """Count rows of the queried residue with no edge in this block."""
        count = below(depth, lo, hi, residue)
        for start, end, own_residue, _ in pieces(depth):
            left, right = max(start, lo), min(end, hi)
            if own_residue == residue and left < right:
                count -= below(depth, left, right, residue)
        return count

    cells = 0
    col = rx
    for depth in range(vertical + 1):
        if horizontal > depth:
            col += rx >> (depth + 1)
        # Farther-right edges take priority. At the even-depth leaf
        # transition the column is shared, but the row sets are disjoint.
        block = sum(
            (col + offset) * below(depth, lo, hi, residue)
            for lo, hi, residue, offset in pieces(depth)
        )
        cells += block << depth
    # The vertical startup edge at row zero covers the horizontal rail.
    cells += (rx + 2) * (
        uncovered(0, 0, ry - 2, 0) + uncovered(0, ry - 2, ry - 1, (ry - 2) % hop)
    )
    return 2 * cells + 2 * ry - 48


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Parity attains the paged maximum or the full tree layout."""
    return {"S": _paged_size(n) if n <= 59 else _tree_size(n)}
