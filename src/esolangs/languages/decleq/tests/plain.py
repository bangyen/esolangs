"""The simplest Decleq generator: a full decision tree of countdowns.

Every input is read into the first operand of a copy, ``v cell next``, which
sets its cell from cell v less 1: cells 0 and 48 hold 0 or less, cells 1 and
49 an address, so one decrement jumps on an input of 0 or 48 and not on 1 or
49.  The reads start late enough to put one at cell 48.  Cell 0 is negative
after the first jump, which makes ``0 0 c`` a jump.  Two gadgets print the
digits and halt.
"""

from itertools import count

#: The gadgets' addresses, and the first input's cell.
ZERO, ONE, FIRST = 3, 9, 17


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    start = max(-(-(FIRST + n) // 3) * 3, 48 - 3 * (n - 1))
    code: list[object] = [0, FIRST, start]
    code += [-2, 15, 6, 0, 0, "end", -2, 16, 12, 0, 0, "end", 48, 49]
    code += [0] * (start - FIRST)
    copies = start + 3 * n
    for i in range(n):
        code += [-1, copies + 3 * i, len(code) + 3]
    for i in range(n):
        code += [0, FIRST + i, len(code) + 3]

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
    "number words": ("_WordLookup.emit", ...),
    "state walk": ("machine", None),
    "loop words": ("LOOP_WORDS", False),
}
