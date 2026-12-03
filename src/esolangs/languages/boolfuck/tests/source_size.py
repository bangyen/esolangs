"""Exact crossing of Boolfuck's tree and gate lengths from nine inputs."""

from tests.support.witness_tables import parity


def _crossing(n: int) -> tuple[int, int, int]:
    """Return the maximum and the counts of constant-pair and XOR octets."""
    blocks = 1 << (n - 3)
    tree = 85 * blocks + 2 * n * n + 12 * n - 11
    gates = 72 * blocks + 2 * n * n + 10 * n + 63
    choices = []
    # Replacing fourteen XOR octets and one constant pair by ordinary
    # octets preserves the tree price and adds one gate character.
    for xor in range(1, 15):
        crossing = (tree - gates + 4 * xor) // 55
        for constant in (crossing, crossing + 1):
            size = min(tree + 3 * xor - 42 * constant, gates - xor + 13 * constant)
            choices.append((size, constant, xor))
    return max(choices)


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the shorter construction at its integer crossing."""
    return {"S": _crossing(n)[0]}


def size_witness(n: int) -> str:
    """Separate sibling blocks by orientation while realizing the two prices."""
    if n <= 2:
        return "10" if n == 1 else "1011"
    if n < 9:
        table = parity(n)
        if n == 8:
            return table[:-8] + "10111001"
        return "01101011" + table[8:]

    _, constant, xor = _crossing(n)
    words = []
    for i in range(1 << (n - 3)):
        if i % 2 and i // 2 < constant:
            words.append("11110000")
        else:
            pair = ("10011111", "11111001") if xor else ("10111111", "11111011")
            words.append(pair[i.bit_count() % 2])
            xor = max(0, xor - 1)
    return "".join(words)
