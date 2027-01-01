"""The simplest Cyclic tag generator: count the row in zeros, then meet its rule.

An input's 1 appends its weight, and the marker behind the inputs appends itself,
then meets its row's rule alone: empty for a 0, so the queue runs dry; for a 1,
zeros to the next 1 row's rule and a ``1``, so the lone 1 laps the 1 rows.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    rules = ["0" * (1 << n - 1 - i) for i in range(n)] + ["1"]
    lap, ones = n + 1 + len(table), [j for j, bit in enumerate(table) if bit == "1"]
    hops = {j: (ones[(k + 1) % len(ones)] - j - 1) % lap for k, j in enumerate(ones)}
    rules += ["0" * hops[j] + "1" if j in hops else "" for j in range(len(table))]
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
