"""Very logical esolang rewrite and workspace bounds from the generated source.

Execution: a row fires each source combinator atom at most once. A bound
subtree's two copies sit in the two halves of a ``?`` node, one of which the
row drops, so each source atom fires at most once; the ``L I (C C x)``
inside ``W`` copies the two ``C`` atoms beside ``x``, which sit on the spine
and fire, two more rewrites a ``W``. The row then fires one ``?`` per input
bit (one more for the trailing ``? I I`` in skip mode), one leaf bit, and the
halting step. With C/G/I/L the source atom counts, W the ``_W`` spellings,
and skip 1 for a trailing ``? I I``:

    E = (C + 2W) + G + (I - 1) + L + skip + (n + skip) + 2

attained on the parity table at every arity (n=8: 148 steps).

Workspace: the live term peaks before the first input read. The ``?`` walk
only drops branches afterwards, and a let left inside a branch duplicates
only a subterm of that branch, which the already-unfolded full tree
dominates, so the peak is a function of the program term alone: the
input-free combinator prefix, reduced with the interpreter's own term
functions, tracked for its maximum live atoms P (expression and frames
peaked separately, as WrittenState does). Bits are 8P + 2*bl(n) + skip:
8 bits per live atom, the input counters reach bl(n) bits each, and the
trailing skip read sets input_ended (1 bit). Attained on every table: P is
that program's own peak.
"""

from functools import cache

from esolangs.languages.very_logical_esolang.generator import (
    _SKIP,
    _STEP,
    _W,
    _numeral,
    _unlambda,
)
from esolangs.languages.very_logical_esolang.interpreter import (
    _advance,
    _Machine,
    _prepare_source,
    _State,
)
from esolangs.runtime.combinators import count, stack
from esolangs.runtime.io import ScriptedIO

#: ``W`` as the generator spells it; a chance match only loosens the bound.
_W_TEXT = _unlambda(_W)
_SKIP_TEXT = _unlambda(_SKIP)


def _atoms(program: str) -> int:
    """Return the source's atom count: Unlambda syntax spells 2A - 1 chars."""
    return (len(program) + 1) // 2


def _term_atoms(term: object) -> int:
    """Return the atom count of a parsed term (strings are atoms)."""
    if isinstance(term, str):
        return 1
    if isinstance(term, tuple):
        return sum(_term_atoms(item) for item in term)
    return 0


def _live_atoms(state: _State) -> tuple[int, int]:
    """Return (expression, frames) live atoms of a machine state."""
    head, args, frame = state
    expr = (head, tuple(stack((head, args))[1:]))
    expr_atoms = _term_atoms(expr)
    frame_atoms = 0
    current = frame
    while current is not None:
        _outer, done, todo, parent = current
        frame_atoms += 1 + _term_atoms(done) + _term_atoms(todo)
        current = parent
    return expr_atoms, frame_atoms


def _prefix_peak(program: str) -> int:
    """Return the max live atoms during the input-free combinator prefix.

    Reduces the parsed program with the interpreter's own term functions
    until the head is a ``?`` with two arguments (the first input read).
    No input is read and no row is run; the peak is a function of the term.
    """
    state: _State | None = _prepare_source(program)
    peak_expr = peak_frames = 0
    steps = 0
    while state is not None:
        head, args, _frame = state
        if head == "?" and count(args, 2) == 2:
            break
        expr_atoms, frame_atoms = _live_atoms(state)
        peak_expr = max(peak_expr, expr_atoms)
        peak_frames = max(peak_frames, frame_atoms)
        state, _out = _advance(state, None)
        steps += 1
        if steps > 100000:
            raise RuntimeError("input-free prefix did not terminate")
    if state is not None:
        expr_atoms, frame_atoms = _live_atoms(state)
        peak_expr = max(peak_expr, expr_atoms)
        peak_frames = max(peak_frames, frame_atoms)
    return peak_expr + peak_frames


@cache
def _lookup_walk(n: int, program: str) -> tuple[int, int]:
    """Return a lookup program's most steps and live atoms over every row.

    Its closures are copied by ``W`` and forced after the reads, so no
    prefix peak bounds it: every row runs, expression and frames peaked
    separately as for the prefix.  Shared subterms are counted once per
    object, unfolded as :func:`_term_atoms` counts them.
    """
    sizes: dict[int, tuple[object, int]] = {}

    def atoms(term: object) -> int:
        if isinstance(term, str):
            return 1
        if not isinstance(term, tuple):
            return 0
        hit = sizes.get(id(term))
        if hit is None or hit[0] is not term:
            hit = sizes[id(term)] = term, sum(atoms(item) for item in term)
        return hit[1]

    steps = peak = 0
    for row in range(1 << n):
        machine = _Machine(program, ScriptedIO(format(row, f"0{n}b")))
        taken = peak_expr = peak_frames = 0
        while (state := machine.state) is not None:
            head, args, frame = state
            peak_expr = max(peak_expr, atoms((head, tuple(stack((head, args))[1:]))))
            frames = 0
            while frame is not None:
                _outer, done, todo, frame = frame
                frames += 1 + atoms(done) + atoms(todo)
            peak_frames = max(peak_frames, frames)
            machine.step()
            taken += 1
        steps, peak = max(steps, taken), max(peak, peak_expr + peak_frames)
    return steps, peak


def size_terms(n: int, _program: str) -> dict[str, int]:
    """N: the lookup's numeral, the shorter of successors and binary."""
    return {"N": len(_numeral(n))}


def execution_terms(n: int, program: str) -> dict[str, int]:
    """E: each combinator atom once, two more rewrites a ``W``, then the walk.

    One ``?`` per input bit (plus one for a trailing ``? I I``), one leaf
    bit, and the halting step; the trailing ``I`` is the halting step, so
    only I - 1 of the source ``I`` atoms rewrite.
    """
    if _STEP in program:
        return {"E": _lookup_walk(n, program)[0]}
    src = program.replace("`", "")
    skip = 1 if program.endswith(_SKIP_TEXT) else 0
    combinators = (
        src.count("c")
        + 2 * program.count(_W_TEXT)
        + src.count("g")
        + (src.count("i") - 1)
        + src.count("l")
    )
    return {"E": combinators + skip + (n + skip) + 2}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """V: 8 bits per live atom at the prefix peak, plus the input counters."""
    if _STEP in program:
        return {"V": 8 * _lookup_walk(n, program)[1] + 2 * n.bit_length()}
    skip = 1 if program.endswith(_SKIP_TEXT) else 0
    return {"V": 8 * _prefix_peak(program) + 2 * n.bit_length() + skip}
