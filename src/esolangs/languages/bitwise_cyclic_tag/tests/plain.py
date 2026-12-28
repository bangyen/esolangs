"""The simplest generator: count the row in zeros, then meet its rule.

An input's 1 appends its weight, and the marker behind the inputs appends itself,
then meets its row's rule: empty for a 1, ``0`` for a 0, the last bit deleted.
A rule is ``1c`` for each of its bits, then ``0``.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    rules = ["0" * (1 << n - 1 - i) for i in range(n)] + ["1"]
    rules += ["" if answer == "1" else "0" for answer in table]
    program = "".join("".join("1" + bit for bit in rule) + "0" for rule in rules)
    return program + "," + "$" * n + "1"


def _every_input(_: str, n: int) -> list[int]:
    return list(range(n))


def _three_lags(_: int) -> range:
    return range(3)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "blocks": ("_blocks", None),
    "shared weights": ("signed_sum", None),
    "wrapped sums": ("_wrapped", None),
    "alternating pads": ("_alternating", None),
    "lags below D": ("_lags", _three_lags),
}
