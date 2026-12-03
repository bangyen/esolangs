"""Parity and cyclic triples of maximum-size subtrees."""


def resource_tables(n: int) -> tuple[str, ...]:
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    longest = "01" if n % 2 else "0001"
    for _ in range((n - 1) // 2):
        longest = longest + "0" * (2 * len(longest)) + longest
    if n == 1:
        return parity, "10"
    if n == 2:
        return parity, longest, "1001"
    # Distinct one-hot left halves share a parity right half. No pair
    # reverses the other's halves, initially or around the directed cycle.
    a, b, c = (left + "0110" for left in ("0001", "0010", "0100"))
    for _ in range(3, n):
        a, b, c = a + b, b + c, c + a
    return parity, a, longest
