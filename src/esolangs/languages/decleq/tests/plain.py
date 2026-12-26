"""The simplest Decleq generator: a full decision tree of countdowns.

Every input is read, and a loop of 47 passes takes them all from 48 or 49 to 1
or 2, so one more decrement jumps on a 0.  Cell 0 is negative after the entry
jump, which makes ``0 0 c`` a jump.  Two gadgets print the digits and halt.
"""

from itertools import count

#: The gadgets' addresses, and the first input's cell.
ZERO, ONE, FIRST = 3, 9, 17


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    passes = FIRST + n
    start = -(-(passes + 1) // 3) * 3
    code: list[object] = [0, 0, start]
    code += [-2, 15, 6, 0, 0, "end", -2, 16, 12, 0, 0, "end", 48, 49]
    code += [0] * n + [47] + [0] * (start - passes - 1)
    inputs = range(FIRST, passes)
    for cell in inputs:
        code += [-1, cell, len(code) + 3]
    loop = len(code)
    for cell in inputs:
        code += [cell, cell, 0]
    code += [passes, passes, len(code) + 6, 0, 0, loop]

    def draw(entries: str, cell: int) -> None:
        half = len(entries) // 2
        branch = len(code) + 2
        code.extend([cell, cell, 0])
        if half == 1:
            zero, one = (ONE if entry == "1" else ZERO for entry in entries)
            code[branch] = zero
            code.extend([0, 0, one])
            return
        draw(entries[half:], cell + 1)
        code[branch] = len(code)
        draw(entries[:half], cell + 1)

    draw(table, FIRST)
    # A last decrement, of a digit no longer needed, runs off the end.
    text = " ".join(str(len(code) if part == "end" else part) for part in code)
    return f"{text} 15 15 {len(code)}"


def _unshared(table: str) -> tuple[tuple[int, ...], ...]:
    """Number every subtree above the answers apart."""
    ids = count(2)
    levels = range(len(table).bit_length() - 1)
    return (
        *(tuple(next(ids) for _ in range(1 << level)) for level in levels),
        tuple(map(int, table)),
    )


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _, n: [*range(n)]),
    "shared subtrees": ("subtree_ids", _unshared),
    "signed weights": ("signed_lookups", []),
    "packed words": ("Lookup.emit", ...),
    "four-row words": ("_WORDS", (8,)),
    "eight-row words": ("_WORDS", (4,)),
    "state walk": ("machine", None),
}
