"""Named witnesses for the generated resource bounds."""

from tests.proofs._witness_builders import _forbin_worst


def _layered_word_table() -> str:
    """Delay new byte names until all pairs of earlier bytes have appeared."""
    alphabet = [0, 255, *range(1, 255)]
    words = []
    for i, byte in enumerate(alphabet):
        words.extend(f"{other:08b}{byte:08b}" for other in alphabet[:i])
        words.extend(f"{byte:08b}{other:08b}" for other in alphabet[: i + 1])
    prefix = "".join(word + words[(i + 1) % len(words)] for i, word in enumerate(words))
    last = words[-512:]
    table = prefix + "".join(
        word + last[(i + offset) % len(last)]
        for offset in range(2, 386)
        for i, word in enumerate(last)
    )
    # Four-byte patterns over the constant bytes consume short identifiers
    # before the frequently called nonconstant byte functions are named.
    quads = ["".join(bit * 8 for bit in f"{i:04b}") for i in range(1, 15)]
    front = "".join(quads + quads[1:] + quads[:1] + quads[:2])
    # Repeat adjacent word pairs just before the two-letter names run out.
    # An odd run switches alignment, keeping the enclosing branches distinct.
    start = 32 * 48**2
    end = start + 32 * 57
    extra = table[start:end]
    return front + table[:end] + extra + table[end : -len(front) - len(extra)]


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n == 23:
        return (_layered_word_table(),)
    if n in (21, 22):
        words = [f"{i:016b}" for i in range(1 << 16)]
        table = "".join(
            word + words[(i + offset) % len(words)]
            for offset in range(1, 1 + (1 << (n - 21)))
            for i, word in enumerate(words)
        )
        return (table,)
    original = _forbin_worst(n)
    if n == 5:
        return (original, "00000000111111110000000100000010")
    if 6 <= n <= 20:
        blocks = 1 << (n - 4)
        first = int(n < 20)
        table = "".join(f"{i:016b}" for i in range(first, first + blocks))
        return (original, table)
    return (original,)
