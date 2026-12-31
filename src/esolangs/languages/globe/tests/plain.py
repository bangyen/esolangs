"""The simplest Globe generator: read the inputs, then halve the rows by parity.

``?`` reads a ``0`` or ``1``, which skips the next 48 or 49 uses: ``q`` and
``r`` spend them in turn, and the swapped step of the next read, ``r`` after a
``0`` and ``q`` after a ``1``, writes ``A`` or ``B`` before ``Z``.  A count of
the inputs left falls on each swapped step; at 0, ``a`` enters ``I``.  The
newline after the last input is the last read.

The string is then the inputs and the table, ``X`` or ``Y`` a row.  In ``S``
every row and each ``B`` is odd, so the rows at odd parity go, and each input
becomes the parity of those before it; the row a step keeps is the total parity
of its inputs.  ``T`` leaves the loop at one row.
"""

_SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def _count(m: int) -> str:
    return "Z" + str(m).translate(_SUB)


def _position(row: int, n: int) -> int:
    """Where row ``row`` sits: bit j of it is the total parity S sees at step j."""
    word = [(row >> (n - 1 - i)) & 1 for i in range(n)]
    position = 0
    for step in range(n):
        position |= (sum(word) % 2) << step
        word = [sum(word[:i]) % 2 for i in range(n)]
    return position


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    rows = ["X"] * len(table)
    for row, bit in enumerate(table):
        rows[_position(row, n)] = "XY"[int(bit)]
    reader = ["j0:k?", "k1:q", "q0:r?", "r0:q?", "r1Z:AZ", "q1Z:BZ", "r1:a", "q1:a"]
    reader += ["a0:r?", "a1:I", f"a0{_count(0)}:@1"]
    reader += [f"-1{_count(m)}:{_count(m - 1)}" for m in range(1, n + 2)]
    each = ord("0") // max(1, n - 1)
    again = [f"T0:S{'+' * each}"] if n > 1 else []
    rules = [f"I0:S{'+' * (ord('0') - each * (n - 1))}", "S1A:B", "S0B:A@1"]
    rules += ["S1X:@1", "S1Y:@1", "S0:T", "S1:T"]
    rules += [*again, "T0X:X@1", "T0Y:Y@1", "T1:F", "F0Y:Y@1", "F0:$!", "F1:$+!"]
    return (
        _count(n + 1) + "Z" + "".join(rows) + " j\n" + "\n".join(reader + rules) + "\n"
    )


def _rows(rows: str) -> tuple[list[str], list[str]]:
    return [*rows], []


ROUTES = {
    "constants": ("constant_output", None),
    "blocks": ("_packed", _rows),
    "weighted sums": ("counted_lookups", ()),
}
