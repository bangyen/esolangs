"""Witnesses for packed queue and frame peaks."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Keep a full byte in the second half with every input essential.

    From n=9 each quarter holds one 0, so no constant part is shorter.  At
    n=9 a constant half still runs longest: its other half stays in pairs.
    """
    size = 1 << n
    if n < 9:
        return ("10" + "1" * (size - 2),)
    quarter = size // 4
    dense = "".join("1" * at + "0" + "1" * (quarter - 1 - at) for at in (1, 2, 4, 7))
    return (dense, "0" * 256 + dense[:256]) if n == 9 else (dense,)
