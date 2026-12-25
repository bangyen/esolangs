"""The simplest Globe generator: each input deletes every other row left.

The string is the inputs and the table, ``X`` or ``Y`` a row.  An input's level
makes its ``B`` odd and every row odd, so the rows at odd parity go: the odd ones
on a 0, the even ones on a 1.  The last input's level comes first.
"""

SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    levels = ["", *(str(k).translate(SUBSCRIPTS) for k in range(n - 1))]
    inputs = "".join("?" + level for level in levels)
    rows = table.translate(str.maketrans("01", "XY"))
    rules = [f"I0:S{levels[-1]}{'+' * ord('0')}", "S₋1X:@1", "S₋1Y:@1"]
    states = ["F", *("S" + level for level in levels)]
    for level, after, here in reversed(
        [*zip(levels, states[:-1], states[1:], strict=True)]
    ):
        rules.append(f"{here}0B{level}:B{level}@1")
        # A second step in S keeps the row a 0 kept.
        rules += [f"{here}0:{after}"] * bool(level) + [f"{here}1:{after}"]
    rules += ["F0Y:Y@1", "F0:$!", "F1:$+!"]
    return inputs + rows + " I\n" + "\n".join(rules) + "\n"


def _every_input(_: str, n: int) -> list[int]:
    return list(range(n))


def _rows(rows: str, *_: int) -> tuple[int, list[str], list[str]]:
    return 0, ["XY"[int(row)] for row in rows], []


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "blocks": ("_packed", _rows),
    "weighted sums": ("counted_lookups", ()),
}
