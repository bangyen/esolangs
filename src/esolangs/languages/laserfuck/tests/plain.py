r"""The simplest LaserFuck generator: a decision tree over inputs brought to 0 or 1.

The first three columns turn any starting heading right.  Cell 0 counts 48 off
cells 1..n and ends at 0, the answer unless a leaf adds one.  A nonzero cell
turns the beam at ``v`` onto the row that starts below it, and a leaf brings
every input under zero, where it is not printed.
"""

from esolangs.languages.laserfuck._runs import _FIXED, _chunk_inputs, _Code


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    reads = "," + ">," * (n - 1) + "<" * n
    top = " }}}>++++++++}<++++++>-#/)" + reads + "}"
    home = len(top) - 1
    top += "->" * n + "-" + "<" * n + "#/)"
    under = "|o^" + " " * 10 + "^" + " " * 10 + "{"
    under = under.ljust(home) + "^" + " " * (3 * n + 2) + "{"
    rows = [top, under, " _"]

    def draw(at: int, column: int, first: int, depth: int) -> None:
        """Write the subtree whose rows start at ``first``, entered on row ``at``."""
        rows.extend([""] * (at + 1 - len(rows)))
        rows[at] = rows[at].ljust(column)
        if depth == n:
            for bit in f"{first:0{n}b}"[::-1]:
                rows[at] += "--<" if bit == "1" else "-<"
            rows[at] += "+x" if table[first] == "1" else "x"
            return
        rows[at] += ">#v)"
        draw(at, column + 4, first, depth + 1)
        half = 1 << (n - 1 - depth)
        nonlocal lowest
        lowest += 1
        rows.extend([""] * (lowest + 1 - len(rows)))
        rows[lowest] = rows[lowest].ljust(column + 2) + "\\"
        draw(lowest, column + 3, first + half, depth + 1)

    lowest = 0
    draw(0, len(top), 0, 0)
    return "\n".join(rows)


def _apart(table: str) -> list[list[int]]:
    """Number every subtree of a level differently."""
    n = len(table).bit_length() - 1
    return [list(range(1 << depth)) for depth in range(n + 1)]


def _fixed_code(_: str, kept: list[int]) -> list[tuple[_Code, int]]:
    """The run lengths' one code, at the usual split."""
    return [(_FIXED, _chunk_inputs(kept))]


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("subtree_ids", _apart),
    "weighted lookup": ("_laserfuck_lookup", ...),
    "runs": ("laserfuck_runs", ...),
    "ranked codes": ("_runs._variants", _fixed_code),
    "accumulator lookup": ("_ACCUMULATE", False),
}
