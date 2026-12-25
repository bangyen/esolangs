"""The simplest Emblema generator: an index doubled in place, then a test a row."""

from esolangs._bindings import TEMPLATE_CHAR


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    line = "st+" + ("{+}" + TEMPLATE_CHAR * 2) * n
    if "1" in table:
        # Doubled where that is shorter than a run.
        offset = min("+" * (1 << n - 1), "+" + "{+}" * (n - 1), key=len)
        tests = "+".join({"0": "", "1": "on"}[bit] for bit in table.rstrip("0"))
        line += "{!+!r}*" + offset + tests
    space = " " * line.endswith("on")
    return f"{line}{space}zr\non*+!*+on\nzr*!*zr"


ROUTES = {
    "ignored inputs": ("essential_inputs", lambda _, n: list(range(n))),
    "held inputs": ("_held_lookup", lambda *_: None),
    "symmetric count": ("_counted", lambda *_: []),
    "shared walk": ("shared_emblema", lambda *_, **__: None),
    "halves in step": ("shared.named_orders", lambda order: (order, list(order))),
    "agreeing points": ("shared._agrees", lambda points, point, _: point not in points),
    "kept codes": ("shared._single", lambda _: {}),
}
