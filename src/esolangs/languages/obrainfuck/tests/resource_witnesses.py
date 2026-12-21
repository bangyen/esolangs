"""Tables attaining oBrainfuck's bounds."""

from esolangs.languages.brainfuck.tests.resource_witnesses import _size_table


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the size witness and one whose index wraps round."""
    size = (
        ("10", "0111", "00101101", "0001000001101011")[n - 1]
        if n <= 4
        else _size_table(n)
    )
    if n < 3:
        return (size,) if n == 1 else (size, "1001", "1110")
    # Every table at n = 3: 00011100 reaches 263,343 commands, 00000111 548 bits.
    extra = ("00011100", "00000111") if n == 3 else ()
    return *extra, size, "0" * (1 << n - 2) + size[1 << n - 2 :]
