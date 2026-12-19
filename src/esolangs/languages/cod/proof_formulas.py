"""Resource bounds for the COD generator."""

from esolangs.languages.cod.generator import _HEIGHT, _code, _layout


def source_terms(_: int, program: str) -> dict[str, int]:
    """C: the program's columns."""
    return {"C": len(program.split("\n", 1)[0])}


def area(n: int, _: str = "") -> int:
    """Cells of the widest tree: no node folds and every leaf arm adds 2.

    A node's columns grow with its code and its arms' adds; a fold drops a
    child and a smaller answer narrows a leaf, so neither can widen it.
    """
    columns = 6 + _layout(None, *_adds(n))["width"]
    for height in range(1, n):
        node = _layout(_code(height, 1), *_adds(height))["width"]
        columns += (1 << (n - height)) * node
    return _HEIGHT * columns


def _adds(height: int) -> tuple[int, int]:
    if height == 1:
        return 2, 2
    return _code(height - 1, 1), _code(height - 1, 0)
