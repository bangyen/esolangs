"""The simplest Sonata generator: a rule for each row answering 1, then 0."""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    rules = [f"{row:0{n}b}->=1\n" for row, bit in enumerate(table) if bit == "1"]
    # The answer has two characters, so two s-vars would match it again.
    rest = ["0^a", "1^a"] if n == 2 else ["".join(f"^{c}" for c in _LETTERS[:n])]
    return "".join(rules + [f"{bits}->=0\n" for bits in rest])


_LETTERS = "abcdefghijklmnopqrstuvwxyz"

ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "index": ("_indexed", None),
    "rows in pairs": ("_paired", None),
    "rows in symbols": ("_SIZES", ()),
    "state walk": ("_walk", None),
}
