"""BrainIf's emitted characters: the layered DAG at its widest."""

from collections.abc import Iterator
from functools import cache
from itertools import accumulate


def _digit_sum(first: int, step: int, count: int) -> int:
    """Total decimal digits of first, first + step, ... (count terms)."""
    total, power = 0, 1
    while True:
        above = count if first >= power else max(0, count - -(-(power - first) // step))
        if not above:
            return total
        total += above
        power *= 10


_SIZE_MAXIMA = (1755, 2548, 3357, 4973, 8198, 14631)


def _upper_chains(leaves: int = 256) -> Iterator[tuple[int, int]]:
    """Yield base line counts and terminal slots in level order."""
    longest = 3 * (leaves.bit_length() - 1) + 4
    for head in range(0, 2 * leaves - 1, 2):
        depth = (head + 1).bit_length() - 1
        lines = longest - 3 * depth - (head == 0)
        terminal = head
        while terminal < leaves - 1:
            terminal = 2 * terminal + 1
        yield lines, terminal - leaves + 1


@cache
def _eleven_chars() -> int:
    """Maximize address digits over attachments to the saturated upper tree."""
    # Counts of four-row, two-row and zero-output attachments.
    frontier = {(0, 0, 0): 0}
    base = 1
    for head, (lines, _) in enumerate(_upper_chains()):
        following: dict[tuple[int, int, int], int] = {}
        for (four, two, zero), score in frontier.items():
            address = base + 3 * (four + two) + 50 * zero
            incoming = len(str(address)) if head else 0
            for a, b, c in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 1, 1)):
                if not head and not b:
                    continue
                key = four + a, two + b, zero + c
                if key[0] > 16 or key[1] > 4 or key[2] > 1:
                    continue
                digits = incoming
                digits += a * 31 * len(str(address + lines - 1))
                digits += b * 7 * len(str(address + lines + 2))
                digits += c * 3 * len(str(address + lines + 5))
                following[key] = max(following.get(key, 0), score + digits)
        frontier = following
        base += lines
    out_one = base + 110
    tail = 4 * len(str(out_one)) + len(str(out_one + 2))
    return 15684 + 12 * 787 + frontier[16, 4, 1] + tail


@cache
def _saturated_tail_chars(n: int) -> int:
    """Minimize narrow-address losses even allowing arbitrary attachments."""
    leaves = 1 << (n - 4)
    frontier = {(0, 0, 0, 0): 0}
    base = 1
    attachments = ((0, 0, 0, 0), (1, 0, 0, 0), (1, 1, 0, 0), (1, 1, 1, 0), (1, 1, 1, 1))
    for head, (lines, _) in enumerate(_upper_chains(leaves)):
        if base >= 1000:
            break
        following: dict[tuple[int, int, int, int], int] = {}
        for (eight, four, two, zero), score in frontier.items():
            address = base + 3 * (eight + four + two) + 50 * zero
            incoming = 4 - len(str(address)) if head else 0
            for a, b, c, d in attachments:
                if not head and not c:
                    continue
                key = eight + a, four + b, two + c, zero + d
                if key[1] > 16 or key[2] > 4 or key[3] > 1:
                    continue
                if 4 - key[2] > 16 - key[1] or 1 - key[3] > 4 - key[2]:
                    continue
                loss = incoming
                loss += b * 31 * (4 - len(str(address + lines + 2)))
                loss += c * 7 * (4 - len(str(address + lines + 5)))
                loss += d * 3 * (4 - len(str(address + lines + 8)))
                previous = following.get(key)
                if previous is None or score + loss < previous:
                    following[key] = score + loss
        frontier = following
        base += lines
    nodes = 2 * leaves + 275
    gotos = 3 * leaves + 403
    return 28 * nodes + 816 + 16 * gotos - min(frontier.values())


@cache
def _five_digit_chars(n: int) -> int:
    """Price the high cuts and the supply of distinct wide eight-row pairs."""
    leaves = 1 << (n - 4)
    starts = tuple(accumulate((lines for lines, _ in _upper_chains(leaves)), initial=1))
    high_loss = {
        (early, root_zero): 9 * root_zero
        + sum(
            5 - len(str(address + 3 * min(index, early) + 6 + 50 * root_zero))
            for index, address in enumerate(starts[1:-1], start=1)
            if address < 10000
        )
        for early in range(1, 257)
        for root_zero in (0, 1)
    }
    return max(
        28 * (2 * leaves + 275)
        + 816
        + 17 * (3 * leaves + 531 - selected)
        - 114
        - high_loss[early, root_zero]
        - max(0, leaves - selected - (selected - early) ** 2)
        - max(0, leaves - selected - (selected**2 - early**2))
        for selected in range(128, 257)
        for early in range(1, selected + 1)
        for root_zero in (0, 1)
    )


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """W: layer d holds c_d = min(c_(d-1)^2, 2^(n-1-d)) nodes, c_(-1) = 2."""
    nodes, prev = [], 2
    for d in range(n):
        prev = min(prev * prev, 1 << (n - 1 - d))
        nodes.append(prev)
    lines = [3 if d == n - 1 else 4 for d in range(n)]  # lines a node
    start, line = {}, 1
    for d in reversed(range(n)):  # the root layer is emitted first
        start[d] = line
        line += nodes[d] * lines[d]
    out0, out1 = line, line + 51
    digits = 0
    for d in range(n):
        if d == 0:
            # Distinct pairs, the most `out_1` targets first: 2, 3, then 4 of 4.
            ones = min(nodes[0] + 1, 4)
            digits += (2 * nodes[0] - ones) * len(str(out0)) + ones * len(str(out1))
            continue
        below = nodes[d - 1]
        spread = _digit_sum(start[d - 1], lines[d - 1], below)
        if 2 * nodes[d] == below:  # each below node is the target once
            digits += spread
        elif nodes[d] == below * below:  # every ordered pair: 2*below targets each
            digits += 2 * below * spread
        else:  # the one mixed layer shares one digit width (checked to n = 40)
            last = start[d - 1] + (below - 1) * lines[d - 1]
            digits += 2 * nodes[d] * len(str(last))
    exact = _SIZE_MAXIMA[n - 5] if 5 <= n <= 10 else 0
    if n == 11:
        exact = _eleven_chars()
    if 12 <= n <= 14:
        exact = _saturated_tail_chars(n)
    if 15 <= n <= 17:
        exact = _five_digit_chars(n)
    if 18 <= n <= 25:
        exact = (
            1786226,
            3611174,
            7214066,
            10819672,
            18212248,
            33259431,
            62900544,
            122155551,
        )[n - 18]
    return {"A": digits, "N": sum(nodes), "S": exact}
