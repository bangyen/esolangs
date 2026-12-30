"""The simplest Blindfolded Arithmetic generator: a number shifted by the row.

``b`` holds an answer a bit.  The input is a 1 and then the bits as decimal
digits.  Each input's digit, last first, is ``u - 10 (u / 10)``, and divides
``b`` by ``2**2**k`` or by 1, squared up from ``1 + bit``; ``i`` ends as the
lowest bit left.
"""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    code = ["a=i/i", "c=a+a"]
    for entry in reversed(table):
        code += ["b=b+b"] + ["b=b+a"] * int(entry)
    # c = 10.
    code += ["c=c+c", "c=c+a", "c=c+c"]
    for k in range(n):
        x, y = "id" if k % 2 == 0 else "di"
        code += [f"{y}={x}/c", f"e={y}*c", f"{x}={x}-e", f"{x}={x}+a"]
        code += [f"{x}={x}*{x}"] * k + [f"b=b/{x}"]
    code += ["c=a+a", "e=b/c", "e=e*c", "i=b-e", "e=e-e", "e=e/e"]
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
