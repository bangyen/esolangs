"""Packed Subleq and S*bleq source prices and numbered-block witnesses."""

from decimal import Decimal

from esolangs.generation.packed_decoder import (
    _Assembler,
    _cell_values,
    _chunk_shift,
    _direct_layout,
    _emit_decode,
    _emit_reads,
    _indirect_layout,
    _patch_loads,
)


def packed_chars(n: int, *, direct: bool) -> int:
    """Price the full reader and the widest literal at each chunk position."""
    k = _chunk_shift(n)
    p = 1 << k
    pows = [-(1 << j) for j in range(p - 1, -1, -1)]
    asm = _Assembler()
    _emit_reads(asm, [1] * n, direct=direct)
    loads = _emit_decode(asm, direct=direct)
    values = _cell_values(n, direct=direct)
    layout = _direct_layout if direct else _indirect_layout
    memory, addresses, pow_base, _ = layout(asm, list(values), pows, 0)
    _patch_loads(memory, loads, direct=direct)
    for name, value in values.items():
        memory[addresses[name]] = value
    for i, value in enumerate(pows):
        memory[pow_base + i] = value
    full = 1 << (n - k)
    if not direct:
        target = memory[3 * len(asm.instructions) - 1]
        memory[target] = len(memory) + full
        memory.extend((addresses["ONE"], addresses["ZERO"], target))
    header = sum(Decimal(abs(x)).adjusted() + 2 + (x < 0) for x in memory) - 1
    return header + full * (3 + Decimal((1 << p) - 1).adjusted())


def forced_ones(n: int) -> int:
    """Minimum high bits fixing a full chunk's widest decimal spelling."""
    p = 1 << _chunk_shift(n)
    size = 1 << p
    return p + 1 - (size - 10 ** Decimal(size).adjusted()).bit_length()


def block_width(n: int) -> int:
    """Smallest dyadic block with room for the tags, index and terminal zero."""
    p = 1 << _chunk_shift(n)
    forced = forced_ones(n)
    for shift in range(2, n):
        width = 1 << shift
        quarter = width // 4
        bits = (n - shift + 3) // 4
        if bits + 3 <= quarter - forced and width > forced:
            assert quarter <= p - forced
            return width
    raise ValueError("no numbered block at this arity")


def numbered_block(n: int, index: int, width: int) -> str:
    """One aligned block of the witness in docs/proofs/packed-subtract-size.md."""
    p = 1 << _chunk_shift(n)
    size = 1 << n
    blocks = size // width
    forced = forced_ones(n)
    quarter = width // 4
    bits = ((blocks - 1).bit_length() + 3) // 4
    start = index * width
    if index == blocks - 1:
        zero = next(i for i in range(width) if (start + i) % p >= forced)
        return "1" * zero + "0" + "1" * (width - zero - 1)

    middle = blocks // 32 <= index < blocks - blocks // 32
    parts = []
    for part in range(4):
        tag = 4 * middle + part
        payload = ((index >> (bits * part)) % (1 << bits)) * 8 + tag
        raw = payload << forced
        mask = 0
        for i in range(quarter):
            if (start + quarter * part + i) % p < forced:
                mask |= (1 ^ ((raw >> i) & 1)) << (i % forced)
        parts.append(
            "".join(
                str(((raw >> i) ^ (mask >> (i % forced))) & 1) for i in range(quarter)
            )
        )
    return "".join(parts)


def numbered_table(n: int) -> str:
    """Materialize the numbered-block witness at an executable arity."""
    width = block_width(n)
    return "".join(numbered_block(n, j, width) for j in range((1 << n) // width))


def bit_chars(n: int, *, direct: bool) -> int:
    """Price each full-support reader and the two characters per bit literal."""

    def digits(x: int) -> int:
        return len(str(x))

    size = 1 << n
    if direct:
        code = 6 + n
        load = code + 9 * n
        return (
            2 * size
            + 31
            + digits(code)
            + digits(load + 9)
            + sum(
                18
                + digits(1 << (n - 1 - i))
                + digits(code + 9 * (i + 1))
                + digits(6 + i)
                + digits(load)
                for i in range(n)
            )
        )
    code = 5 + 3 * n + size
    pointer = code + 6 * n + 1
    return (
        2 * size
        + 21
        + digits(code)
        + digits(code - 1)
        + sum(
            14
            + digits(1 << (n - 1 - i))
            + digits(code + 6 * (i + 1))
            + sum(digits(5 + 3 * i + j) for j in range(3))
            + digits(pointer)
            for i in range(n)
        )
    )


def pair_chars(n: int, *, direct: bool) -> int:
    """Price the two-rows-a-cell lookup over ``n`` essential inputs, n >= 2."""
    half = 1 << (n - 1)
    weights = [1 << (n - 2 - i) for i in range(n - 1)]
    if direct:
        code = 8 + n
        load = code + 9 * (n - 1) + 3
        tokens = [0, 0, code, 48, 0, 0, 2, -1, -1, *(-w for w in weights)]
        for i in range(n - 1):
            tokens += [-1, 4, 0, 3, 4, code + 9 * i + 9, 9 + i, load, 0]
        tokens += [-1, 5, 0, load + 24, 0, load + 3, 3, 5, load + 12, 0, 1]
        tokens += [load + 15, 6, 1, load + 18, 0, 7, load + 18, 8, 3, load + 18]
        tokens += [3, -1, 0, 0, 0, -1]
    else:
        code = 14 + 3 * (n - 1) + half
        load = code + 6 * (n - 1) + 3
        tokens = [0, 0, 3, code, 48, 51, 2, -1, 9, 9, 8, load + 12, load + 15]
        tokens.append(load + 18)
        for i, weight in enumerate(weights):
            tokens += [49, weight, code + 6 * (i + 1)]
        for i in range(n - 1):
            slot = 14 + 3 * i
            tokens += [slot, -2, slot + 2, load + 1, slot + 1, 0]
        tokens += [5, -2, 0, 8, code - 1, 0, 5, 6, 11, 9, 8, 12, 9, 6, 13]
        tokens += [10, 8, 13, 4, 7, 0, -3, 4, 0]
    return sum(len(str(token)) + 1 for token in tokens) + 2 * half - 1


def bit_witness(n: int) -> str:
    """Square-popcount parity attains the bit-table ceiling at every small arity."""
    return "".join(str((row * row).bit_count() % 2) for row in range(1 << n))
