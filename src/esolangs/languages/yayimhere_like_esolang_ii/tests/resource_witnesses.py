"""Parity, cyclic triples of maximum-size subtrees and the slowest counted profiles."""

# The symmetric profile (output by set count) whose counted program takes
# the most steps, from an exhaustive search of every symmetric table.
_SLOWEST_COUNTED = {2: "010", 3: "0110", 4: "00110", 5: "100110", 6: "0110010"}


def resource_tables(n: int) -> tuple[str, ...]:
    """Each witness and its complement: the 0 leaf is the slower one."""
    tables = _tables(n)
    flip = str.maketrans("01", "10")
    witnesses = tables + tuple(t.translate(flip) for t in tables)
    if profile := _SLOWEST_COUNTED.get(n):
        counted = "".join(profile[row.bit_count()] for row in range(1 << n))
        witnesses = (*witnesses, counted)
    if n == 2:
        return (*witnesses, "0100")  # The largest tree once 0110 and 1001 count.
    if n == 3:
        return (*witnesses, "01000110")
    if 4 <= n <= 6:
        path = "10010110"  # Cross 10 and 01, then reach output zero on 111.
        sibling = _tables(3)[1]
        if n == 6:
            path = path + sibling + sibling + path
        else:
            path += sibling
        if n >= 5:
            path += _tables(n - 1)[1]
        return (*witnesses, path)
    return witnesses


def _tables(n: int) -> tuple[str, ...]:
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
