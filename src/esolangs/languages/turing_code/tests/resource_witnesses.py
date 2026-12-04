"""Block alphabets attaining the packed source-size bound."""

from esolangs.languages.turing_code.proof_formulas import full_depth, size_and_inputs


def _block(top: int, bottom: int, half: int) -> int:
    """Interleave the two outermost inputs as row and column of four quarters."""
    block = 0
    for high, value in enumerate((top, bottom)):
        for j in range(half):
            block |= (value >> j & 1) << (2 * (high * half + j))
            block |= (value >> (j + half) & 1) << (2 * (high * half + j) + 1)
    return block


def _balanced(m: int) -> str:
    if m <= 2:
        return ("01", "0110")[m - 1]
    depth = full_depth(m)
    bits = 1 << depth
    half = bits // 2
    mask = (1 << half) - 1
    # In the four quarters [X,Y;Y,X], take every even-parity (X,Y).
    # Flipping a bit in the last quarter makes both row halves and both
    # column halves collectively run through the entire alphabet.
    basis = []
    for j in range(1, bits):
        pair = (1 << j) | 1
        swapped = ((pair & mask) << half) | (pair >> half)
        basis.append(_block(pair, swapped, half))
    # Each independent even-weight translation preserves both balances.
    # The final direction changes the top parity; all earlier ones do not.
    basis.extend(_block(0, (1 << j) | 1, half) for j in range(1, bits))
    basis.append(_block(1, 1, half))
    blocks = [_block(0, 1 << half, half)]
    for direction in basis[: m - depth - 1]:
        blocks.extend([word ^ direction for word in blocks])
    return "".join(str((word >> j) & 1) for j in range(2 * bits) for word in blocks)


def resource_tables(n: int) -> tuple[str, ...]:
    """Include the source maximum and the parity sweep."""
    _, m = size_and_inputs(n)
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    return _balanced(m) * (1 << (n - m)), parity
