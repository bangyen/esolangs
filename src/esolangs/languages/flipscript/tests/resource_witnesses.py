"""Witnesses for the finite source maxima."""

from collections.abc import Iterator
from heapq import heappop, heappush
from itertools import chain, islice, product


def _ordered_pairs(count: int) -> list[tuple[int, int]]:
    """Introduce each eight-row mask in order, then reuse distinct pairs."""
    masks = 254
    first = 1 + 2 * count
    terminals = (first + 2 * (masks + 16), first + 2 * (masks + 16) + 5)
    seen = 0
    used: set[tuple[int, int]] = set()
    pairs = []
    next_right = [0] * (masks + 2)
    for index in range(count):
        at = 2 + 2 * index

        def price(left: int, right: int, at: int = at) -> int:
            target = terminals[left + 2] if left < 0 else first + 2 * left
            return len(str(target - at)) + len(str(target - first - 2 * right))

        maximum = price(-1, 0)
        order = (-1, -2) if index == 1 else (-2, -1)
        options = chain(((z, seen) for z in order), ((seen, o) for o in range(seen)))
        pair = None
        if seen < masks:
            pair = next((edge for edge in options if price(*edge) == maximum), None)
        if pair is not None:
            seen += 1
        else:
            for left in chain(range(seen), (-2, -1)):
                right = next_right[left + 2]
                while (left, right) in used:
                    right += 1
                next_right[left + 2] = right
                if (
                    right < seen
                    and (left < 0 or right <= left)
                    and price(left, right) == maximum
                ):
                    pair = left, right
                    break
        assert pair is not None
        used.add(pair)
        pairs.append(pair)
    return pairs


# Eight-row masks in first-encounter order for read debts (4, 4).
_DEBT_FOUR_MASKS = (
    "020104050608090a0b07030c0d0e25269114a1a415b1b4b51671747576183134"
    "35363845c1c4c5c6c8c946d1d4d5d6d8d9da48e1e4e5e6e8e9eaeb495658595a"
    "68f9fafbf7f3fcfdfe2212114241442151545524616465668184858688949596"
    "9899a5a6a8a9aab6b8b9babb78797a7b77393a3b3733cacbc7c3ccdbd7d3dcdd"
    "e7e3ecedeef028292a2b27232c2d2e202f191a1b17131c1d1e101f4a4b47434c"
    "4d4e404f5b57535c5d5e505f67636c6d6e606f838c8d8e808f9c9d9e909fadae"
    "a0afbeb0bf707f303fc0cfd0dfef52628292a2b27232c2d2e20ff2f1f4f5f6f8"
    "696a6b898a8b879a9b9793aba7a3acb7b3bcbd737c7d7e3c3d3ecdcedee0"
)


def _saturated_pairs(count: int, debt: int) -> list[tuple[int, int]]:
    """Assign high-price distinct pairs to slots with the required left width."""
    ranks = range(254)
    first = 1 + 2 * count
    zero = first + 2 * 270 + debt - 3
    refs = {rank: first + 2 * rank for rank in ranks} | {-2: zero, -1: zero + 2 + debt}

    def weight(edge: tuple[int, int]) -> int:
        left, right = (refs[k] for k in edge)
        return (2 if left >= right else 0) + len(str(abs(left - right)))

    prefix = []
    for rank in ranks:
        preferred = -1 if rank == 1 else -2
        choices = [(-2, rank), (-1, rank), *((rank, right) for right in range(rank))]
        prefix.append(
            max(choices, key=lambda edge: (weight(edge), edge[0] == preferred))
        )
    used = set(prefix)
    tasks = sorted(
        (refs[left], weight((left, right)), (left, right))
        for left, right in product(range(-2, 254), repeat=2)
        if (left != right or left >= 0) and (left, right) not in used
    )
    slots = []
    for index in range(254, count):
        jump = 2 + 2 * index
        width = len(str(refs[-1] - jump))
        slots.append((jump + 10 ** (width - 1), index))
    available: list[tuple[int, tuple[int, int]]] = []
    pairs = prefix + [(0, 0)] * (count - len(prefix))
    for minimum, index in sorted(slots, reverse=True):
        while tasks and tasks[-1][0] >= minimum:
            _, cost, edge = tasks.pop()
            heappush(available, (-cost, edge))
        _, pairs[index] = heappop(available)
    return pairs


def _wide_jump_table(n: int) -> str:
    """Fill the last complete mask layer, pairing distant first-encounter ranks."""
    rows = 2
    parents = 1 << (n - 2)
    while (1 << (2 * rows)) - 2 <= parents:
        rows *= 2
        parents //= 2
    masks = (1 << rows) - 2
    words = [f"{mask:0{rows}b}" for mask in range(1, masks + 1)]

    def pairs() -> Iterator[tuple[int, int]]:
        if masks > parents:
            # Introduce two fresh masks until the remaining slots need one each.
            fresh = 2 * (masks - parents)
            yield from ((i, i + 1) for i in range(0, fresh, 2))
            yield from ((i, 0) for i in range(fresh, masks))
        else:
            yield (0, 1)
            yield from ((i, 0) for i in range(2, masks))
            for gap in range(masks - 2, 0, -1):
                for left in range(1, masks - gap):
                    yield left, left + gap
                    yield left + gap, left

    return "".join(words[a] + words[b] for a, b in islice(pairs(), parents))


def resource_tables(n: int) -> tuple[str, ...]:
    """Reach the finite maxima, then realize all level capacities with wide jumps."""
    if n > 20:
        return (_wide_jump_table(n),)
    size = (
        "10",
        "1001",
        "11100001",
        "1110110111001010",
        "00010101100110100010110011011110",
        "0000001011110001010001010110100010011010101101110011110011011110",
        "0000001000000001000001000000010100000110000010000000100100001010"
        "0000101100000111000000110000110011110010111100011111110111111110",
        "0000001000000001000001000000010100000110000010000000100100001010"
        "0000101100000111000000110000110011110010111100011111010011110101"
        "1111011011111000111110011111101011111011111101111111001111111100"
        "1111110111111110100000101001001010010001101000101010000110100100",
        "0000001000000001000001000000010100000110100000101001001010100010"
        "1011001001110010001100101100001011010010111000101001000110100001"
        "1010010010110001101101001011010101110001011101000111010100110001"
        "1100000111010001111000010000100000001001000010101111001011110001"
        "0111011000110100001101010011011000111000110001001100010111000110"
        "1100100011001001110101001101010111010110110110001101100111011010"
        "1110010011100101111001101110100011101001111010101110101100001011"
        "0000011100000011000011001111010011110101111101101111100011111001",
    )
    # Hex keeps the two larger fixtures compact, including leading zeros.
    large = (
        "020104050608090a0b07030c0d0e5455616465668485868895fcfdfe829291a2"
        "a1a4b2b1b4b57271747576323134353638c2c1c4c5c6c8c9d2d1d4d5d6d8d9da"
        "e2e1e4e5e6e8e9eaeb5122121142414452628194f0f4f5f6f8f2f9fafbf7f1f3"
        "969899a5a6a8a9aab6b8b9babb78797a7b77393a3b3733cacbc7c3ccdbd7d3dc",
        "0002ff0104050608090a0b07030c0d0e26149115a1a416b1b4b5187174757645"
        "313435363846c1c4c5c6c8c948d1d4d5d6d8d9da49e1e4e5e6e8e9eaeb565859"
        "5a68f8f9fafbf7f3fcfdfe221211214144245154552561646566818485868894"
        "95969899a5a6a8a9aab6b8b9babb78797a7b77393a3b3733cacbc7c3ccdbd7d3"
        "dcdde7e3ecedeef028292a2b27232c2d2e202f191a1b17131c1d1e101f4a4b47"
        "434c4d4e404f5b57535c5d5e505f67636c6d6e606f838c8d8e808f9c9d9e909f"
        "adaea0afbeb0bf707f303fc0cfdfef4252628292a2b27232c2d2e20ff2f1f4f5"
        "f6696a6b898a8b879a9b9793aba7a3acb7b3bcbd737c7d7e3c3d3ecdceded0e0",
    )
    if len(size) < n <= len(size) + len(large):
        return (f"{int(large[n - len(size) - 1], 16):0{1 << n}b}",)
    if 12 <= n <= 20:
        # Eleven inputs already use all nonconstant eight-row masks in
        # a price-optimal first-encounter order for terminal debts (3, 3).
        ordered = dict.fromkeys(
            bytes.fromhex(_DEBT_FOUR_MASKS if n == 20 else large[-1])
        )
        masks = ["00000000", "11111111"]
        masks.extend(f"{x:08b}" for x in ordered if x not in (0, 255))
        if n <= 18:
            pairs = _ordered_pairs(1 << (n - 4))
        else:
            pairs = _saturated_pairs(32768 if n == 19 else 65534, 3 if n == 19 else 4)
        blocks = [masks[z + 2] + masks[o + 2] for z, o in pairs]
        if n == 20:
            blocks = ["0" * 16, blocks[0], "1" * 16, *blocks[1:]]
        return ("".join(blocks),)
    return (size[n - 1],) if 1 <= n <= len(size) else ()
