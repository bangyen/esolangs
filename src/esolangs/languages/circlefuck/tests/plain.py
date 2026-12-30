"""The simplest Circlefuck generator: a set input deletes its weight of the table."""


def plain(table: str) -> str:
    # The first cell is the bit's; the digits after it run as no-ops.
    half, reads = len(table) // 2, ""
    while half:
        reads += ",{++++++[->--------<]}[->" + "}" * half + "<]"
        half //= 2
    return f"0{table}{reads}>.@"


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "signed weights": ("signed_sums", ()),
    "packed rows": ("_packed", None),
    "eight-bit low digit": ("_LOW", 7),
    "whole bytes": ("_WHOLE_BITS", 0),
    "state walk": ("_walk", None),
    "nested walk": ("_nested", None),
}
