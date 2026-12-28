"""The simplest Blindfolded Arithmetic generator: a number shifted by the row.

``b`` holds an answer a bit.  Each input's bit, last first, divides it by
``2**2**k`` or by 1, squared up from ``1 + bit``, and ``i`` ends as the lowest
bit left.
"""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    code = ["a=i/i", "c=a+a"]
    for entry in reversed(table):
        code += ["b=b+b"] + ["b=b+a"] * int(entry)
    code.append("i=i-a")
    for k in range(n):
        x, y = "id" if k % 2 == 0 else "di"
        code += [f"{y}={x}/c", f"{x}={x}-{y}", f"{x}={x}-{y}", f"{x}={x}+a"]
        code += [f"{x}={x}*{x}"] * k + [f"b=b/{x}"]
    code += ["e=b/c", "e=e*c", "i=b-e", "e=e-e", "e=e/e"]
    return ";".join(code)


def _every_input(table: str, n: int) -> WeightedLookup:
    return WeightedLookup(tuple(1 << k for k in reversed(range(n))), table)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("input_weights", _every_input),
    "four factors": ("_digits", None),
    "weighted sums": ("signed_lookups", []),
    "state walk": ("walked", None),
    "horner lookup": ("_horner", ...),
    "looped lookup": ("_looped", ...),
}
