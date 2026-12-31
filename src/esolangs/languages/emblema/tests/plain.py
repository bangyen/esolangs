"""The simplest Emblema generator: an index doubled in both registers, a test a row."""

import string
from functools import cache

from esolangs._bindings import TEMPLATE_CHAR


@cache
def _number(value: int) -> str:
    """``+`` runs and doubling blocks, the shortest."""
    if value < 2:
        return "+" * value
    doubled = f"{_number(value // 2)}{{+}}{'+' * (value % 2)}"
    return min("+" * value, doubled, key=len)


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    line, label = "st", "st"
    for i in range(n):
        # From the second input on, kept above 0 and doubled in both registers.
        line += "+!+{+!+!}" if i == 1 else "{+!+!}" if i else ""
        # Read while a = b: a 0 swaps and jumps, a 1 raises both.
        label = "a" + (string.ascii_letters + string.digits)[i]
        line += f"{TEMPLATE_CHAR}{label}!+{label}\n{label}"
    if "1" in table:
        offset = _number(1 << (n - 1)) if n >= 2 else ""
        tests = "+".join({"0": "", "1": "on"}[bit] for bit in table.rstrip("0"))
        line += "*" + offset + tests
    # Each input swaps once, and +!+ once: a halt that would end on b swaps
    # again, so every table ends with a current.
    halt = "*!*!" if (n + (n >= 2)) % 2 == 0 else "*!*"
    # The line halts itself at 0: both registers zeroed, its own label.
    return f"{line}{halt}{label}\non{halt}+on"


ROUTES = {
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "held inputs": ("_held_lookup", lambda *_: None),
    "three held inputs": ("_WIDE", 2),
    "weighed leads": ("_WEIGHED", 1),
    "symmetric count": ("_counted", lambda *_: []),
    "shared walk": ("shared_emblema", lambda *_, **__: None),
    "halves in step": ("shared.named_orders", lambda order: (order, list(order))),
    "agreeing points": (
        "shared._sent",
        lambda points, code: (-1 if {code, code + 1} & points.keys() else None,) * 2,
    ),
    "kept codes": ("shared._single", lambda _: {}),
}
