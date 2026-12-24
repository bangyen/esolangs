"""Write repeated lines once and let ``Copy`` lay down the rest."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import groupby


def runs(blocks: Sequence[tuple[str, ...]], rest: list[str]) -> list[str]:
    """Return the ``blocks``' lines then ``rest``, each run of equal blocks copied."""
    for block, run in reversed([(b, len([*same])) for b, same in groupby(blocks)]):
        rest = repeated([*block] * run, len(block), rest)
    return rest


def repeated(lines: list[str], period: int, rest: list[str]) -> list[str]:
    """Return ``lines`` then ``rest``, writing one period and copying it on.

    The copies double what stands, over blank lines, or over ``rest`` once
    it is copied past them.  Unless ``lines`` repeat, they are written out.
    """
    written = [*lines, *rest]
    left = len(lines) - period
    if left <= 0 or lines[period:] != lines[:-period]:
        return written
    options = [written]
    for moved in (False, True):
        sizes = [min(period, left)]
        while (done := sum(sizes)) < left:
            sizes.append(min(done, left - done))
        # The copies stand between the period and the lines they write.
        here, room = period, period + moved + len(sizes)
        code = lines[:period]
        if moved:
            code.append(_copy(here, room + left, room, len(rest)))
        for rank, size in enumerate(sizes):
            source = room if rank else 0
            code.append(_copy(len(code), room + sum(sizes[:rank]), source, size))
        options.append([*code, *([] if moved else [""] * left), *rest])
    return min(options, key=_length)


def _copy(here: int, to: int, source: int, size: int) -> str:
    return f"Copy {to - here} {source - here} {size}"


def _length(lines: Sequence[str]) -> int:
    return sum(map(len, lines)) + len(lines)
