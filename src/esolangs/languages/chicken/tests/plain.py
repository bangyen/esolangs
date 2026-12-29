"""The simplest Chicken generator: a line a row, found by Horner's rule."""


def plain(table: str) -> str:
    half = len(table) // 2
    n = half.bit_length()
    lines = []
    for at in range(n):
        # Double the row number, then add input[at] == true.
        lines += [12, 4] * (at > 0) + [10 + at, 6, 1, 1, 1, 5, 5, 2]
    lines += [6, 0, 0]
    # The registers and the pushed base are three cells more.
    base = -(-(len(lines) + 3) // half)
    lines = [10 + base, *lines, *[0] * (base * half - len(lines) - 3)]
    lines += map(int, table)
    return "".join(" ".join(["chicken"] * k) + "\n" for k in lines).removesuffix("\n")


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "input loop": ("_loop", None),
    "counted-down loop": ("COUNTDOWN", False),
    "rows after the code": ("_added", None),
    "scanned pairs": ("_scan", None),
    "state walk": ("_walk", None),
}
