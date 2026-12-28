"""The simplest Emblema generator: an index doubled in place, then a test a row."""

from esolangs._bindings import TEMPLATE_CHAR


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    # From two inputs on the first is read before the +, halving the index.
    early = n >= 2
    line = "st" + (TEMPLATE_CHAR * 2 + "+" if early else "+")
    line += ("{+}" + TEMPLATE_CHAR * 2) * (n - early)
    if "1" in table:
        # Doubled where that is shorter than a run.
        k = n - 1 - early
        offset = min("+" * (1 << k), "+" + "{+}" * k, key=len)
        tests = "+".join({"0": "", "1": "on"}[bit] for bit in table.rstrip("0"))
        line += "{!+!r}*" + offset + tests
    # The line halts itself at 0: both registers zeroed, its own label.
    return f"{line}*!*st\non*+!*+on"


ROUTES = {
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "held inputs": ("_held_lookup", lambda *_: None),
    "three held inputs": ("_WIDE", 2),
    "interleaved halves": ("_interleaved", lambda _: []),
    "symmetric count": ("_counted", lambda *_: []),
    "shared walk": ("shared_emblema", lambda *_, **__: None),
    "halves in step": ("shared.named_orders", lambda order: (order, list(order))),
    "agreeing points": (
        "shared._sent",
        lambda points, code: (-1 if {code, code + 2} & points.keys() else None,) * 2,
    ),
    "kept codes": ("shared._single", lambda _: {}),
}
