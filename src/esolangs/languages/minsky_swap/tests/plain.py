"""The simplest Minsky Swap generator: add up the row number, then a ``~`` a row."""

from esolangs._bindings import TEMPLATE_CHAR


def plain(table: str) -> str:
    """Line 1 jumps the leaves: lines 2 to 4 set a 1 and halt, line 3 halts on a 0.

    Every halt lands on a last ``*``, leaving the pointer on the second register.
    An input is ``*`` or ``+`` with the pointer on the count: ``S~+...+**`` has
    a 1 add one, which the ``~`` takes, then the weight; a 0 swaps to the other
    register, at 0, so the ``~`` jumps to the last swap back.  Weight 1 is
    ``+S~``, the ``~`` jumping back to the input.  The last cascade has a jump to
    a leaf for every row.
    """
    n = len(table).bit_length() - 1
    code = "~+*~*"
    jumps = [5, 0]
    for weight in (1 << place for place in reversed(range(n))):
        if weight == 1:
            code += "+" + TEMPLATE_CHAR + "~"
            jumps.append(len(code) - 1)
        else:
            code += TEMPLATE_CHAR + "~" + "+" * weight + "**"
            jumps.append(len(code))
    code += "~" * len(table)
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
    "count": ("_counted", None),
}
