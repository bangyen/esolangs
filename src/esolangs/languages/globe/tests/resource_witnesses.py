"""Tables attaining the execution and source-size bounds."""


def _skew_table(n: int) -> str:
    """All 240 non-plain octets, the first 48 rare, the rest in distinct pairs.

    The decoder splits even/odd rows, so an octet is plain iff its even
    rows equal its odd rows. The first 48 distinct octets take the
    one-char fresh names and occur once each; every other cell is a
    two-char octet, and the lexicographic pairs give thousands of
    distinct 16-row blocks, so the greedy deepen stops at depth three.
    This attains the n >= 16 scaling branch exactly. The distinct pairs
    cap at 36864, so past n = 19 the pairs cycle; the distinct-block
    count stays 36864 and the deepen still stops at depth three.
    """
    rows = 1 << n
    octets = [f"{i:08b}" for i in range(256)]
    nonplain = [o for o in octets if o[0::2] != o[1::2]]
    rare, freq = nonplain[:48], nonplain[48:]
    cells = list(rare)
    pairs = [(a, b) for a in freq for b in freq]
    need = (rows // 8 - 48) // 2
    for i in range(need):
        a, b = pairs[i % len(pairs)]
        cells += [a, b]
    assert len(cells) == rows // 8
    assert set(cells) == set(nonplain)
    return "".join(cells)


def resource_tables(n: int) -> tuple[str, ...]:
    rows = 1 << n
    parity = "".join(str(row.bit_count() & 1) for row in range(rows))
    # A constant half folds from n=5 into level L over the live parity half.
    fold = parity[: rows // 2] + "1" * (rows // 2)
    if n < 6:
        return (parity, fold)
    if n >= 11:
        # At depth three all 240 unequal-half octets need distinct names.
        # The repeated 00110011 has equal halves (0101), named only after
        # those 240. It therefore takes two chars, just like two four-row
        # cells. At most 64 chars are saved on the original 256 octets;
        # even the top decoder rules alone cost more than 192 + 64.
        alphabet = "".join(f"{i:08b}" for i in range(256))
        tables = parity, fold, alphabet + "00110011" * (rows // 8 - 256)
        if 16 <= n <= 25:
            return (*tables, _skew_table(n))
        return tables
    # An odd stride cycles through the octets. Offset each subsequent
    # cycle so its leading input remains essential after projection.
    octets = "".join(f"{(73 * i + (i >> 8)) % 256:08b}" for i in range(rows // 8))
    return parity, fold, octets
