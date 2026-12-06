"""Very logical esolang rewrite and workspace bounds from the generated source.

A row reduces each source atom at most once: a bound subtree's copies sit
in the two halves of ``?`` nodes, one of which is dropped, and the row
visits each subtree once.  ``L I (C C x)`` inside ``W`` copies the two
``C`` atoms beside ``x``: two more rewrites a ``W``.  A leaf ``O b`` copies
the trailing ``? I I``, whose copy is left normal.

The expanded term holds a subtree's atoms once per path to it in the
subtree graph, at most T paths, and each ``W`` adds two atoms per copy:
at most 2AT atoms of 8 bits for A source atoms.
"""

from esolangs.languages.very_logical_esolang.generator import _SKIP, _W, _unlambda

#: ``W`` as the generator spells it; a chance match only loosens the bound.
_W_TEXT = _unlambda(_W)
_SKIP_TEXT = _unlambda(_SKIP)


def _atoms(program: str) -> int:
    """Return the source's atom count: Unlambda syntax spells 2A - 1 chars."""
    return (len(program) + 1) // 2


def execution_terms(_: int, program: str) -> dict[str, int]:
    """E: every atom once, two more rewrites a ``W``, and the halting step.

    A trailing ``? I I`` leaves its copy, normalized in three more steps.
    """
    tail = 3 if program.endswith(_SKIP_TEXT) else 0
    return {"E": _atoms(program) + 2 * program.count(_W_TEXT) + 1 + tail}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """V: 8 bits for each of at most 2AT atoms, and the input counters."""
    return {"V": 16 * _atoms(program) * (1 << n) + 2 * n.bit_length() + 16}
