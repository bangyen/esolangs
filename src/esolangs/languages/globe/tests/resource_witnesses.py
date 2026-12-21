"""Tables attaining the execution and source-size bounds."""


def _pair_table(n: int) -> str:
    """Every octet whose even and odd rows differ, in distinct ordered pairs.

    Sixteen-row blocks then cost more rules than they save cells, so the
    layout stops at eight rows with all 240 names: the bound from n = 15.
    """
    octets = [o for o in map("{:08b}".format, range(256)) if o[0::2] != o[1::2]]
    pairs = [left + right for left in octets for right in octets]
    return "".join(pairs[i % len(pairs)] for i in range((1 << n) // 16))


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
        if 15 <= n <= 25:
            return (*tables, _pair_table(n))
        return tables
    # An odd stride cycles through the octets. Offset each subsequent
    # cycle so its leading input remains essential after projection.
    octets = "".join(f"{(73 * i + (i >> 8)) % 256:08b}" for i in range(rows // 8))
    return parity, fold, octets
