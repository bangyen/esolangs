"""Resource bounds for the COD generator."""

from esolangs.generation.reachable import all_row_bounds
from esolangs.languages.cod.generator import _RISES, _WIRE, _Block, _layout


def source_terms(_: int, program: str) -> dict[str, int]:
    """C and H: the program's columns and rows."""
    rows = program.split("\n")
    return {"C": len(rows[0]), "H": len(rows)}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the bits of the live cods and the cursor, over every row."""
    return {"W": all_row_bounds("COD", program, n)[1]}


def area(n: int, _: str = "") -> int:
    """Cells no program of ``n`` inputs exceeds."""
    return min(
        (_columns(n, cut, rise) + 3) * (_WIRE + 2 + rise)
        for cut in range(min(3, max(1, n - 1)))
        for rise in _RISES
    )


def _columns(n: int, cut: int, rise: int) -> int:
    """Columns covering every table drawn with ``cut`` and ``rise``.

    Every node of the full tree is charged, its arms sending the largest
    label there is, and then every function of ``cut`` inputs.  A constant
    block or an ignored read is narrower than the nodes it stands for.
    """
    shared = 1 << (1 << cut) if cut else 0
    low = max(n + 1 - cut, cut + 1)
    top = low + shared if cut else 2

    def subtree(height: int, code: int, tree_cut: int, label: int) -> int:
        """Columns of a block reached by ``code`` and of those under it."""
        total = 0
        for h in range(height, tree_cut, -1):
            nodes = 1 << (height - h)
            at = h + 2 - tree_cut
            arms = (label, label) if h == tree_cut + 1 else (at - 1, None)
            if h == height:
                total += _layout(_Block(code, "wire", *arms), rise).width
                continue
            row = _layout(_Block(at, "row", *arms), rise).width
            wire = _layout(_Block(at, "wire", *arms), rise).width
            total += nodes // 2 * (row + wire)
        return total

    # The root is charged a tap it does not have.
    total = subtree(n, n + 2 - cut, cut, top)
    return total + sum(subtree(cut, low + 1 + i, 0, 2) for i in range(shared))
