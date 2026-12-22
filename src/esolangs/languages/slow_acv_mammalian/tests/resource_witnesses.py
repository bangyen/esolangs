"""Projection witnesses for the default Mammalian dialect."""


def projected_parity(n: int, mask: int) -> str:
    """Use exactly the subset of inputs selected by mask."""
    return "".join(str((row & mask).bit_count() % 2) for row in range(1 << n))


def positional_witness(n: int) -> str:
    """Flip parity at row one: asymmetric, so the full positional layout stays."""
    table = projected_parity(n, (1 << n) - 1)
    return table[0] + "0" + table[2:]
