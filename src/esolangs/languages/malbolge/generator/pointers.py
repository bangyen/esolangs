"""The pointer cells, left as source characters: any character leads to an answer.

``j`` over a cell holding ``v`` goes on at ``v + 1``, so a cell ``c`` holding
``c - 1`` keeps the data pointer: a *sink*.  Four of the eight such cells have a
cell :data:`_PAST` further on whose character ``p`` turns into an answer.  Every
other pointer cell holds the instruction character that sends it to a cell nearer
some sink, so a table character names an answer by the cell it points at, and
nothing is written while the program runs.
"""

from __future__ import annotations

from functools import cache

from .isa import _ACTIVE, _ENCODING_PERIOD, _SOURCE_BYTES, _char_for

#: The sink of each answer, as a function of the last input's value.
_SINKS = {"00": 59, "11": 41, "01": 67, "10": 50}
#: From a sink to its answer cell.
_PAST = 5
#: Pointer cells the build works in: 113 can hold the 80 its constants need.
_SPARED = (113, 122, 123, 124, 125)
#: The start lands here and walks on from the next cell.
_LANDING = 126
#: Every 64th cell in turn: the rule closes the cover in 26 rounds.
_STRIDE = 64


def _targets(cell: int) -> list[int]:
    """Return where ``j`` can go on from ``cell``, by its instruction character."""
    return sorted(_char_for(op, cell) + 1 for op in _ACTIVE)


@cache
def _pointers() -> tuple[dict[int, int], dict[int, str], int]:
    """Return each pointer cell's target and answer, and the most jumps to a sink.

    A table cell's address leaves it eight characters, so eight pointer cells, and
    each answer must be among them.  Each cell in turn points where the fewest
    answers stay missing, taking the next target on a tie, until none is.
    """
    kept = {*_SPARED, _LANDING, *_SINKS.values()}
    kept |= {sink + _PAST for sink in _SINKS.values()}
    cells = [c for c in range(_SOURCE_BYTES.start + 1, _LANDING) if c not in kept]
    # A bit for each address, modulo the period, whose character can name the cell.
    named = {
        cell: sum(
            1 << address
            for address in range(_ENCODING_PERIOD)
            if cell in _targets(address)
        )
        for cell in (*cells, *_SINKS.values())
    }
    every = (1 << _ENCODING_PERIOD) - 1
    to = {sink: sink for sink in _SINKS.values()}
    answer = {sink: label for label, sink in _SINKS.items()}

    def path(cell: int) -> list[int]:
        cells = [cell]
        while to[cells[-1]] != cells[-1]:
            cells.append(to[cells[-1]])
        return cells

    def covered(moving: set[int]) -> dict[str, int]:
        have = dict.fromkeys(_SINKS, 0)
        for cell in to:
            if cell not in moving:
                have[answer[cell]] |= named[cell]
        return have

    while any(have != every for have in covered(set()).values()):
        for turn in range(len(cells)):
            cell = cells[_STRIDE * turn % len(cells)]
            moving = {c for c in to if cell in path(c)} | {cell}
            targets = [t for t in _targets(cell) if t in to and t not in moving]
            if not targets:
                continue
            after = targets.index(to[cell]) + 1 if cell in to else 0
            brought = 0
            for moved in moving:
                brought |= named[moved]
            gains = {
                label: (brought & ~have).bit_count()
                for label, have in covered(moving).items()
            }
            to[cell] = max(
                targets[after:] + targets[:after], key=lambda t: gains[answer[t]]
            )
            answer |= dict.fromkeys(moving, answer[to[cell]])
    return to, answer, max(len(path(cell)) - 1 for cell in to)


def _table_char(address: int, answers: str) -> int:
    """Return the least character at ``address`` whose pointer cell has ``answers``."""
    _, answer, _ = _pointers()
    return next(t - 1 for t in _targets(address) if answer.get(t) == answers)
