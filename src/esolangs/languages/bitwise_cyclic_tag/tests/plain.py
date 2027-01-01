"""The simplest generator: count the row in zeros, then meet its rule.

An input's 1 appends its weight, and the marker behind the inputs appends itself,
then meets its row's rule alone: empty for a 0, so the data empties; for a 1,
zeros to the next 1 row's rule and a ``1``, so the lone 1 laps the 1 rows.
A rule is ``1c`` for each of its bits, then ``0``.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    rules = ["0" * (1 << n - 1 - i) for i in range(n)] + ["1"]
    lap, ones = n + 1 + len(table), [j for j, bit in enumerate(table) if bit == "1"]
    hops = {j: (ones[(k + 1) % len(ones)] - j - 1) % lap for k, j in enumerate(ones)}
    rules += ["0" * hops[j] + "1" if j in hops else "" for j in range(len(table))]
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
    "lags below D": ("_lags", _three_lags),
    "compiled tag program": ("_tag_compiled", ...),
}
