"""1-866-025-4037 rewrites and workspace, exact for all but a bare-leaf tree.

:func:`~esolangs.languages.one_866_025_4037.generator._shared` applies the
root's read to every level's list at once, and a tree of coded leaves is
applied to their arguments, so either spine is a ``?`` with more arguments
than the bare tree's two, or than a skip's ``k k k X``.  Rows
that reach the same subtable hold the same expression from then on, so
walking the states between reads
(:func:`~esolangs.generation.reachable.worst_run`) prices every row: K is
the longest run and W the largest expression, at 8 bits an atom, plus
2bl(n) for the read count and cursor.  A bare tree has neither term.
"""

from esolangs.generation.reachable import worst_run
from esolangs.languages.one_866_025_4037.interpreter import _Machine, _prepare_source
from esolangs.runtime.combinators import Term
from esolangs.runtime.io import ScriptedIO


def execution_terms(n: int, program: str) -> dict[str, int]:
    """K: the program's most rewrites, zero for a bare tree."""
    return {"K": _walk(n, program)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the program's most bits, zero for a bare tree."""
    atoms = _walk(n, program)[1]
    return {"W": 8 * atoms + 2 * n.bit_length() if atoms else 0}


def _bare_tree(program: str) -> bool:
    head, args = _prepare_source(program)
    spine: list[Term] = []
    while args is not None and len(spine) < 5:
        spine.append(args[0])
        args = args[1]
    skip = len(spine) == 4 and spine[:3] == ["k", "k", "k"]
    return head == "?" and (len(spine) == 2 or skip)


def _walk(n: int, program: str) -> tuple[int, int]:
    if _bare_tree(program):
        return 0, 0
    sizes: dict[int, tuple[Term, int]] = {}

    def atoms(term: Term) -> int:
        if isinstance(term, str):
            return 1
        hit = sizes.get(id(term))
        if hit is None or hit[0] is not term:
            hit = sizes[id(term)] = term, atoms(term[0]) + atoms(term[1])
        return hit[1]

    def expression(machine: _Machine) -> int:
        head, args = machine.state
        total = atoms(head)
        while args is not None:
            total, args = total + atoms(args[0]), args[1]
        return total

    return worst_run(
        lambda bits: _Machine(program, ScriptedIO("".join(map(str, bits)))),
        lambda machine: machine.io.progress(),
        expression,
        n,
    )
