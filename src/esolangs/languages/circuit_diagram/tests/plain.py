"""The simplest Circuit Diagram generator: one wire holds the table, inputs halve it.

``d`` draws the table a square at a time: ``b`` appends a 0 and ``c`` a 1.  ``e``
folds two wires into the first, xored with the second if the input is set, so the
table is stored as the coefficients of its xor of products.
"""

_NAMES = "efghijklmpqr"


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    # The first input folds neighbours, so it is the lowest bit of an entry.
    bits = [int(table[int(f"{row:0{n}b}"[::-1], 2)]) for row in range(1 << n)]
    for i in range(n):
        for row in range(1 << n):
            if row >> i & 1:
                bits[row] ^= bits[row ^ 1 << i]
    side = 1 << (n + 1) // 2
    rows = [bits[at : at + side] for at in range(0, 1 << n, side)]
    lines = ["{b", "-n-:", "(-:", "}", "{c", "-n-:", ")-:", "}", "{d"]
    for i, (first, *rest) in enumerate(rows):
        start = "()"[first] if i else ""
        lines.append(start + "".join("-" + "bc"[bit] for bit in rest) + "-:")
    lines += ["}", "{e", "    .~.-:", "-2-<  |", "    \\ .", "-----A", "}"]
    for name, inner, wide in zip(
        _NAMES[1:], _NAMES, (4 << i for i in range(n - 1)), strict=False
    ):
        label, half = f"-{wide}-", f"-{wide // 2}-".ljust(4, "-")
        margin, end = " " * (len(label) + 1), f"-{inner}-:"
        at = len(margin) + 1 + len(half)
        lines += [f"{{{name}", margin + "." + half + end[1:]]
        lines += [(label + "<").ljust(at - 1) + "/"]
        lines += [margin + "." + "=-".rjust(len(half), "-") + end[1:]]
        lines += ["-" * (at - 3) + ".-.", "}"]
    lines.append("()"[bits[0]] + "-d.")
    for i in reversed(range(n)):
        lines.append("-" * (2 * (n - i) + 2) + _NAMES[i] + ("." if i else "-:"))
    return "\n".join(lines)


ROUTES = {
    "fold": ("_linear_shared_layout", None),
    "and-or tree": ("balanced_and_or", None),
    "class counts": ("counted_lookup", None),
    "signed weights": ("signed_sum", None),
    "split": ("split_circuits", ()),
    "state walk": ("walk_circuit", None),
}
