"""The simplest Globe generator: each input deletes every other row left.

The string is the inputs and the table, ``X`` or ``Y`` a row.  In ``S`` every row
and the last input left are odd, so the rows at odd parity go: the odd ones on a 0,
the even ones on a 1.  ``T`` leaves the loop at one row.
"""

SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    levels = ["", *(str(k).translate(SUBSCRIPTS) for k in range(n - 1))]
    inputs = "".join("?" + level for level in reversed(levels))
    rows = table.translate(str.maketrans("01", "XY"))
    each = ord("0") // max(1, n - 1)
    again = [f"T0:S{'+' * each}"] if n > 1 else []
    rules = [f"I0:S{'+' * (ord('0') - each * (n - 1))}"]
    rules += ["S0B:@1", "S1X:@1", "S1Y:@1", "S0:T", "S1:T"]
    # The next input loses its subscript.
    rules += [f"S0B{levels[k]}:B{levels[k - 1]}" for k in range(1, n)]
    rules += [*again, "T0X:X@1", "T0Y:Y@1", "T1:F", "F0Y:Y@1", "F0:$!", "F1:$+!"]
    return inputs + rows + " I\n" + "\n".join(rules) + "\n"


def _every_input(_: str, n: int) -> list[int]:
    return list(range(n))


def _rows(rows: str) -> tuple[list[str], list[str]]:
    return [*rows], []


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "blocks": ("_packed", _rows),
    "weighted sums": ("counted_lookups", ()),
    "prefix parity": ("_MIXED", False),
}
