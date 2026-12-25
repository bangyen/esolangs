"""Shakespeare source wrapping: one speech a line, like a script."""

from __future__ import annotations

import re

from esolangs.generation.wrap import balance_score, wrap_space_delimited

# A speaker cue (``Ajax:``) after a sentence or stage direction ends.  ``Act
# I:`` and ``Scene I:`` are not cues: a roman numeral has no lowercase letter.
_CUE = re.compile(r"(?<=[.!?\]])\s*(?=[A-Z][a-z]+:)")
#: Between two of the cast, whose list has no space to break at.
_CAST = re.compile(r"(?<=,a\.)(?=[A-Z][a-z]+,)")


def _shakespeare(program: str, width: int) -> str:
    """Start each speech on its own line and wrap each to ``width``.

    A cast list longer than a line is broken between its names.
    """
    if any(len(word) > width for word in program.split()):
        program = _CAST.sub(" ", program)
    return "\n".join(
        wrap_space_delimited(speech, width) for speech in _CUE.split(program)
    )


def _balance_shakespeare(program: str) -> str:
    """Return the squarest speech-a-line layout, or ``program`` if squarer.

    Widths are tried upward until a layout is wider than the best side, past
    which a greedy wrap only widens.
    """
    words = _CAST.sub(" ", program).split()
    if not words:
        return program
    best = program
    for width in range(max(map(len, words)), len(program) + 1):
        candidate = _shakespeare(program, width)
        if max(map(len, candidate.split("\n"))) > balance_score(best)[0]:
            break
        best = min(best, candidate, key=balance_score)
    return best
