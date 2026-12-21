"""A table's answers in blocks of tag productions, picked by block and phase."""

from esolangs.generation.template import InputSlot


def tag_blocks(
    n: int, used: list[int], table: str, slot: InputSlot
) -> tuple[list[str], list[str | InputSlot]]:
    """Select a block by the high inputs, then a bit in it by the low ones.

    The queue is the inputs with a marker ``1`` after the a high ones.  A
    high 1 appends its weight in zeros, so the marker's copy meets block Y
    (production Q + Y, Q = n + 1) and appends it; a low 1 appends its weight
    after that copy, delaying the block by Z.  Block Y opens with D - Y
    zeros, so its payload bit k is always read at phase Q + 1 + D + Z + k,
    in a run of empty productions save one at Q + D + B, which appends ``1``.
    Only payload bit B - 1 - Z meets it; the payload stores the row's B
    answers reversed, and a trailing 0 is deleted last otherwise.
    """
    m = len(used)
    # D near (3T)**(1/3) minimizes DB + D**2/2 + 3B: this split matches the
    # size argmin for every m from 5 to 40, where the blocks can win.
    a = (m + 2) // 3
    b = m - a
    d, w = 1 << a, 1 << b
    rank = {i: k for k, i in enumerate(used)}
    rules: list[str] = []
    queue: list[str | InputSlot] = []
    for i in range(n):
        k = rank.get(i)
        if k is None:
            rules.append("")  # deleted unread
        elif k < a:
            rules.append("0" * (1 << (a - 1 - k)))
        else:
            rules.append("0" * (1 << (m - 1 - k)))
        queue.append(slot)
        if k == a - 1:
            rules.append("1")
            queue.append("1")
    q = n + 1
    for y in range(d):
        payload = "".join(table[y * w + w - 1 - k] for k in range(w))
        rules.append("0" * (d - y) + payload + "0")
    fire = q + d + w
    rules.extend("1" if p == fire else "" for p in range(q + d, q + d + 2 * w + 3))
    return rules, queue
