"""The simplest Cyclic tag generator: count the row in zeros, then meet its rule.

An input's 1 appends its weight, and the marker behind the inputs appends itself,
then meets its row's rule: empty for a 1, ``0`` for a 0, the last bit deleted.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    rules = ["0" * (1 << n - 1 - i) for i in range(n)] + ["1"]
    rules += ["" if answer == "1" else "0" for answer in table]
    return ";".join(rules) + "," + "$" * n + "1"


def _every_input(_: str, n: int) -> list[int]:
    return list(range(n))


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "shared weights": ("_shared_sum", None),
    "signed weights": ("signed_sum", None),
    "modular blocks": ("_MODULAR", False),
}
