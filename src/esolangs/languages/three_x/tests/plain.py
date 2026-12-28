"""The simplest 3x generator: push the answers, then discard the row's number of them.

``3^`` pushes a set answer, as key 3 holds 0, and a clear one is 3.  A set input
discards its weight by twos, itself with the first pair or before it.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    words = ["3333xv", *("3^" if bit == "1" else "3" for bit in reversed(table))]
    for i in range(n):
        weight = 1 << n - 1 - i
        words.append("?(" + ("v" if weight == 1 else "3v" + "v" * (weight // 2)))
        words.append("333x)3v")
    return "".join([*words, "3#3x!"])


ROUTES = {
    "constants": ("_constant_table", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "signed weights": ("signed_sums", ()),
    "two rows an entry": ("_pair_lookup", None),
    "blocks popped whole": ("_block_inputs", 0),
    "state walk": ("_walk", None),
    "run walk": ("_RUN_WALK", False),
    "weight-one guard": ("_GUARD_ONE", False),
}
