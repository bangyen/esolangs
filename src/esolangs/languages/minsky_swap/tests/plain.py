"""The simplest Minsky Swap generator: add up the row number, then a ``~`` a row."""

from esolangs._bindings import TEMPLATE_CHAR


def plain(table: str) -> str:
    """Line 1 jumps the leaves: lines 2 to 4 set a 1 and halt, line 3 halts on a 0.

    Every halt lands on a last ``*``, leaving the pointer on the second register.
    A run is ``++`` or ``**``, so its ``~~`` falls into the ``+``s on a 1 and
    jumps them on a 0.  The last cascade has a jump to a leaf for every row.
    """
    n = len(table).bit_length() - 1
    code = "~+*~"
    jumps = [5, 0]
    for weight in (1 << place for place in reversed(range(n))):
        code += TEMPLATE_CHAR * 2 + "~~*" + "+" * weight + "*"
        jumps += [len(code) + 1] * 2
    code += "*" + "~" * len(table)
    jumps += [3 - int(bit) for bit in table]
    # A halt jumps one past the end, to a last ``*``: the pointer ends on the answer.
    end = len(code) + 1
    code += "*"
    return f"{code}\n{' '.join(str(jump or end) for jump in jumps)}"


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: (tuple(1 << place for place in reversed(range(n))), table),
    ),
    "weighted sums": ("signed_sum", None),
    "diagram": ("_diagram", (["~" * 10**6], [])),
    "held inputs": ("_stacked", (["~" * 10**6], [])),
    "doubled sum": ("_doubled", None),
}
