"""Source-size witnesses for SStack at its last registered revision, 93897354e."""

from collections import Counter
from functools import cache
from random import Random


def _join_distinct(
    parts: list[bytes],
    rng: Random,
    barred: frozenset[bytes] = frozenset(),
    head: tuple[bytes, ...] = (),
) -> list[bytes]:
    """Pair distinct siblings while retaining the order of the seeded prefix."""
    pool = parts.copy()
    rng.shuffle(pool)
    pool.extend(reversed(head))
    pairs: list[bytes] = []
    while pool:
        left = pool.pop()
        right = pool[-1]
        if left == right or left + right in barred:
            probes = [rng.randrange(len(pool)) for _ in range(8)]
            options = [
                i for i in probes if pool[i] != left and left + pool[i] not in barred
            ] or [
                i
                for i, block in enumerate(pool)
                if block != left and left + block not in barred
            ]
            if not options:
                # Swap the final incompatible siblings into an earlier,
                # unreserved pair. The sequence of forced motifs stays first.
                width = len(left)
                pool.pop()
                for i in range((len(head) + 1) // 2, len(pairs)):
                    a, b = pairs[i][:width], pairs[i][width:]
                    allowed = next(
                        (
                            (u, v)
                            for u, v in ((a, b), (b, a))
                            if left != u
                            and right != v
                            and left + u not in barred
                            and right + v not in barred
                        ),
                        None,
                    )
                    if allowed is not None:
                        u, v = allowed
                        pairs[i] = left + u
                        pairs.append(right + v)
                        break
                else:
                    raise AssertionError("no compatible sibling swap")
                continue
            i = rng.choice(options)
            pool[i], pool[-1] = pool[-1], pool[i]
        pairs.append(left + pool.pop())
    return pairs


def middle_witness(n: int) -> str:
    """Balance four-row mask counts around six or seven repeated motifs."""
    slots = 1 << (n - 2)
    copies = max(
        range((slots - 4) // 7, (slots - 4) // 7 + 2),
        key=lambda c: min(75 * slots - 42 * c - 36, 57 * slots + 84 * c + 36),
    )
    masks = (13, 6, 9, 2, 8, 11, 14)
    r = (n - 9) // 3 + 2
    span = 1 << (r - 2)
    forced = tuple(
        bytes(masks[(start + i * (start % 6 + 1)) % 7] for i in range(span))
        for start in range(r)
    )
    # Each motif individually saves fewer rows than the first four-row mask.
    repeats = 3 * copies // (4 * span) if n >= 24 else (copies + span - 2) // span
    counts = Counter(dict.fromkeys(masks, copies))
    counts[14] -= max(0, 7 * copies + 4 - slots)
    counts[1] = 2 + max(0, slots - 7 * copies - 4)
    counts[4] = 2
    for motif in forced:
        for mask in motif:
            counts[mask] -= repeats

    # Give the binary bank at the forced level a full five-digit decoder.
    noise = Random(391)
    decoys = []
    for _ in range(32):
        vals: list[int] = []
        for _ in range(span):
            choices: list[int] = []
            for m in masks:
                word = [*vals, m]
                if all(
                    word[-2 * w : -w] != word[-w:]
                    for w in (1, 2, 4, 8, 16)
                    if len(word) % (2 * w) == 0
                ):
                    choices.append(m)
            vals.append(noise.choice(choices))
        decoys.append(bytes(vals))
    for motif in decoys:
        for mask in motif:
            counts[mask] -= 2
    assert min(counts.values()) >= 0
    rng = Random(1847)
    parts = [bytes((mask,)) for mask in counts.elements()]
    for _ in range(r - 3):
        parts = _join_distinct(parts, rng)
    parts = _join_distinct(parts, rng, frozenset(forced))
    parts.extend(motif for motif in forced for _ in range(repeats - 1))

    parts.extend(m for m in decoys for _ in range(2))
    head = forced
    while parts:
        layer = _join_distinct(parts, rng, head=head)
        reserved = (len(head) + 1) // 2
        head = tuple(layer[:reserved])
        parts = layer[reserved:]
    assert len(head) == 1
    return "".join(f"{mask:04b}" for mask in head[0])


def tail_witness(n: int) -> str:
    """Pair unequal masks in complete rounds until every upper subtree is distinct."""
    capacities = [14]
    while (1 << (n - 1 - len(capacities))) > capacities[-1]:
        count = capacities[-1]
        capacities.append(count * (count - 1))

    def render(height: int, index: int) -> str:
        if height == 0:
            return f"{index + 1:04b}"
        count = capacities[height - 1]
        batch, position = divmod(index, count // 2)
        turn, reverse = divmod(batch, 2)
        left, right = (
            ((turn + position) % (count - 1), (turn - position) % (count - 1))
            if position
            else (count - 1, turn)
        )
        if reverse:
            left, right = right, left
        return block(height - 1, left) + block(height - 1, right)

    cached = cache(render)

    def block(height: int, index: int) -> str:
        return cached(height, index) if height <= 2 else render(height, index)

    height = len(capacities) - 1
    slots = 1 << (n - 2 - height)
    return "".join(
        "".join(block(height, i) for i in range(j, min(j + 4096, slots)))
        for j in range(0, slots, 4096)
    )
