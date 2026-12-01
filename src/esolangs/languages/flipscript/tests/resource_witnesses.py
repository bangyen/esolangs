"""Witnesses for the finite source maxima."""

from itertools import chain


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


def resource_tables(n: int) -> tuple[str, ...]:
    """Reach the exhaustive source-size maxima."""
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
    if 12 <= n <= 18:
        # Eleven inputs already use all nonconstant eight-row masks in
        # a price-optimal first-encounter order for terminal debts (3, 3).
        ordered = dict.fromkeys(bytes.fromhex(large[-1]))
        masks = ["00000000", "11111111"]
        masks.extend(f"{x:08b}" for x in ordered if x not in (0, 255))
        return (
            "".join(
                masks[z + 2] + masks[o + 2] for z, o in _ordered_pairs(1 << (n - 4))
            ),
        )
    return (size[n - 1],) if 1 <= n <= len(size) else ()
