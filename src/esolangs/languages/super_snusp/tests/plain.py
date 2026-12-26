"""The simplest Super SNUSP generator: one line shifting the table by the row."""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    reads = [f">,%{{{1 << k}*${{<+$" for k in range(n - 1, 0, -1)] + [">,%{<+$"]
    return f'"48{{2{{0{"".join(reads)}>{int(table[::-1], 2)}<{{>]$%$+.'


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "row by doubling": ("_places", False),
    "weighted sums": ("signed_sums", []),
    "state walk": ("walked", None),
}
