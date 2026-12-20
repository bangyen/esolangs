"""Semantic workspace bounds for the default (``swap_marker="new"``) dialect."""


def workspace(n: int, program: str) -> int:
    """Program-grid bits, the data marks at the widest coordinates, positions.

    Each ``*`` or ``-`` of the program runs at most once and writes one mark,
    and the second grid runs one ``*``; a pointer moves a cell a step from
    inside the box. The longest row takes at most 15T+33n+21 commands: all
    147 at n=2, 0.005 of them at n=16. Read-only dialect names are excluded.
    """
    lines = program.split("\n")
    width, height = max(map(len, lines)), len(lines)
    bits, writes = 0, 1
    for y, line in enumerate(lines):
        for x, char in enumerate(line):
            if char not in " ><^v":
                bits += 8 + max(1, x.bit_length()) + max(1, y.bit_length())
                writes += char in "*-"
    reach = max(width, height) + (15 << n) + 33 * n + 21
    coord = reach.bit_length() + 1
    return bits + writes * (8 + 2 * coord) + 4 * coord + 5 + max(1, n.bit_length())
