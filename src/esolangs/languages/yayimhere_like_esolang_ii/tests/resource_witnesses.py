"""Parity, cyclic triples of maximum-size subtrees and their complements."""

from random import Random


def resource_tables(n: int) -> tuple[str, ...]:
    """Each witness and its complement: the 0 leaf is the slower one."""
    tables = _tables(n)
    flip = str.maketrans("01", "10")
    witnesses = tables + tuple(t.translate(flip) for t in tables)
    if n >= 3:
        witnesses += (_shared_size_witness(n), _pair_witness(n))
    if n >= 6:
        witnesses += _coded_witnesses(n)
    if n == 2:
        return (*witnesses, "0100")  # The largest tree once 0110 and 1001 use lists.
    if n == 3:
        # The workspace maximum (266,758 bits, proved by exhaustion over
        # all 256 three-input tables); P overcounts it by 5,911.
        return (*witnesses, "01000110", "00010110")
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


def _shared_size_witness(n: int) -> str:
    """Keep three distinct maximum trees cycling without a reversed sibling."""
    left, other = "11101011", "11010111"
    if n == 3:
        return left
    parity, inverse = "01101001", "10010110"
    a, b, c = left + inverse, left + parity, other + inverse
    for _ in range(4, n):
        a, b, c = a + b, b + c, c + a
    return a


def _coded_witnesses(n: int) -> tuple[str, str]:
    """Blocks ending on the slowest, 0110: of any code, and of three characters."""
    rng = Random(n)
    short = {"0001", "0010", "0101", "1101", "1110"}
    codes = [f"{code:04b}" for code in range(16)]
    long = [code for code in codes if code not in short]
    count = (1 << (n - 2)) - 1
    return tuple("".join(rng.choices(c, k=count)) + "0110" for c in (codes, long))


def _pair_witness(n: int) -> str:
    """A table the pair tree wins, with 0 on the all-ones and peak-workspace rows."""
    if n == 3:
        return "00010010"
    rows = list(format(Random(n).getrandbits(1 << n), f"0{1 << n}b"))
    rows[-1] = "0"
    peak = 0 if n == 5 else (1 << (n - 1)) - 1 if n in (6, 7) else (1 << (n - 2)) - 1
    rows[peak] = "0"
    return "".join(rows)
