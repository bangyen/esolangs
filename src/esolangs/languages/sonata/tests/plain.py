"""The simplest Sonata generator: a rule for each row answering 1, then 0."""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    # The answer stands alone, but behind = at n=1, where a row's rule reads it.
    mark = "=" if n == 1 else ""
    rules = [f"{row:0{n}b}->{mark}1\n" for row, bit in enumerate(table) if bit == "1"]
    rest = "".join(f"^{c}" for c in _LETTERS[:n])
    return "".join(rules) + f"{rest}->{mark}0\n"


_LETTERS = "abcdefghijklmnopqrstuvwxyz"

ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "index": ("_indexed", None),
    "rows in pairs": ("_paired", None),
    "rows in symbols": ("_SIZES", ()),
    "state walk": ("_walk", None),
}
