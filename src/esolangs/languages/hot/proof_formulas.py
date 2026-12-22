"""Hot rewrites and workspace for the shared and lookup routes, exact per program.

:func:`~esolangs.languages.hot.generator._shared` applies the root's read
to every level's list at once, so its spine starts ``A A 0`` with more than
the tree's two branches after it.  Rows that reach the same subtable hold
the same expression from then on, so walking the states between reads
(:func:`~esolangs.generation.reachable.worst_run`) prices every row: K is
the longest run and W the largest expression, at ``hot-v1``'s 8 bits an
atom, plus 3 + bl(n) for the stream's flags and cursor.  The same walk
prices a :func:`~esolangs.languages.hot.generator.lookup` program, whose
S-copied selectors count unfolded.  Any other route has neither.
"""

from functools import cache

from esolangs.generation.reachable import worst_run
from esolangs.languages.hot.interpreter import _Machine, _prepare_source
from esolangs.runtime.combinators import Term
from esolangs.runtime.io import ScriptedIO


def execution_terms(n: int, program: str) -> dict[str, int]:
    """K: the shared or lookup route's most rewrites, zero for the rest."""
    return {"K": _walk(n, program)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the most bits; zero for a tree through n = 6, whose form is attained."""
    atoms = _walk(n, program, trees=n > 6)[1]
    return {"W": 8 * atoms + 3 + n.bit_length() if atoms else 0}


def _shared(program: str) -> bool:
    head, args = _prepare_source(program)
    spine = 0
    while args is not None and spine < 6:
        if spine == 0 and args[0] != "A":
            return False
        spine, args = spine + 1, args[1]
    return head == "A" and spine > 4


@cache
def _walk(n: int, program: str, *, trees: bool = False) -> tuple[int, int]:
    if not (trees or _shared(program) or program.startswith("D")):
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
