"""Resource bounds for the COD generator."""

from functools import cache

from esolangs.languages.cod.generator import _HEIGHT, _code, _layout


def source_terms(_: int, program: str) -> dict[str, int]:
    """C: the program's columns."""
    return {"C": len(program.split("\n", 1)[0])}


def area(n: int, _: str = "") -> int:
    """Cells of the widest tree: no node folds and every leaf arm adds 2.

    A node's columns grow with its arms' adds, so an answer of 0 only
    narrows a leaf; a fold trades a first child (at least one node) for
    one bit-0 arm (at most ``13 + code`` columns), so it never widens.
    """
    root = _layout(None, *_adds(n), wire=-1)["width"]
    return _HEIGHT * (1 + root + _below(n) + 6)


def _adds(height: int) -> tuple[int, int | None]:
    return (2, 2) if height == 1 else (_code(height - 1), None)


@cache
def _block(height: int, code: int | None) -> int:
    """Columns of a worst block whose root has ``height`` and address."""
    node = _layout(code, *_adds(height), wire=2)["width"]
    return node + _below(height)


def _below(height: int) -> int:
    if height == 1:
        return 0
    return _block(height - 1, None) + _block(height - 1, _code(height - 1))
