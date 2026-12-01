"""Named witnesses for the generated resource bounds."""

from itertools import product

from tests.proofs._witness_builders import _brainif_worst


def _longest_path(n: int) -> str:
    """Make each lower residual on the all-one row take both gotos."""
    if n <= 3:
        return ("10", "1110", "10111010")[n - 1]
    a, b, c, d = "00", "01", "10", "11"
    for _ in range(n - 3):
        a, b, c, d = a + b, c + d, a + c, c + c
    return a + b + c + d


def larger_size_witness(n: int) -> str:
    """Attain the widest surviving addresses with the minimum elisions."""
    if n == 5:
        symbols = ("01", "11", "10", "00")
        return "".join(symbols[int(symbol)] for symbol in "0100231310111221")

    symbols = ("01", "00", "10", "11")
    pairs: list[tuple[int, int]] = []
    for left in range(3):
        pairs.append((left, 3))
        pairs.extend(
            pair for pair in product(range(left + 1), repeat=2) if max(pair) == left
        )
    pairs.extend((3, right) for right in range(4))
    return "".join(symbols[a] + symbols[b] for a, b in pairs)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    size = ("", "10", "1110", "11100100", "1110010011010101")
    extra = (size[n],) if n <= 4 else ()
    if n in (5, 6):
        extra = (larger_size_witness(n),)
    return (_brainif_worst(n) if n >= 2 else "11", _longest_path(n), *extra)
