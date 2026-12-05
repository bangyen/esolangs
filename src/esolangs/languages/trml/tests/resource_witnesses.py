"""Named witnesses for the Trml source and workspace bounds."""

from itertools import combinations, product

_LARGE_COUNTER_LOSSES = {22: 32_268, 23: 126_816, 24: 234_942}


def counter_height(n: int) -> int:
    """First height with room to name every group using pair orientations."""
    height = 2
    while 1 << (height - 1) < n - height:
        height += 1
    return height


def resource_tables(n: int) -> tuple[str, ...]:
    """Use a padded binary counter to vary split-pair orientations."""
    if n < 6:
        return ()
    if n in _LARGE_COUNTER_LOSSES:
        return (_large_counter(n),)
    height = counter_height(n)
    width = 1 << (height - 1)
    orientations = "".join(f"{group:0{width}b}" for group in range(1 << (n - height)))
    return ("".join("01" if bit == "0" else "10" for bit in orientations),)


def _split_codes(count: int) -> list[str]:
    return ["".join(code) for code in product(("01", "10"), repeat=count)]


def _large_counter(n: int) -> str:
    """Pack all light four- and eight-row states into distinct counter groups."""
    loss = _LARGE_COUNTER_LOSSES[n]
    constants = ("00", "11")
    clean16 = _split_codes(8)
    clean8 = _split_codes(4)
    singles16 = [
        code[:offset] + constant + code[offset:]
        for offset in range(0, 16, 2)
        for constant, code in product(constants, _split_codes(7))
    ]
    doubles8 = []
    for positions in combinations(range(4), 2):
        for defects, split in product(product(constants, repeat=2), _split_codes(2)):
            dirty = iter(defects)
            clean = iter(split[i : i + 2] for i in (0, 2))
            tiles = [next(dirty) if i in positions else next(clean) for i in range(4)]
            if tiles[0] == tiles[1] in constants or tiles[2] == tiles[3] in constants:
                continue
            doubles8.append("".join(tiles))

    # Every group registers a clean height-five state on the left. Give
    # distinct companions to the dirty states before reusing clean codes.
    singleton_count = loss - 2 * len(doubles8)
    singles32 = [
        singles16[i % len(singles16)] + clean16[i // len(singles16)]
        for i in range(singleton_count)
    ]
    dirty32 = singles32 + [tile + clean8[0] + clean16[0] for tile in doubles8]
    clean32 = _split_codes(16)
    return "".join(
        clean32[index]
        + (dirty32[i] if i < len(dirty32) else clean32[index ^ (bank + 1)])
        for i in range(1 << (n - 6))
        for bank, index in (divmod(i, len(clean32)),)
    )
