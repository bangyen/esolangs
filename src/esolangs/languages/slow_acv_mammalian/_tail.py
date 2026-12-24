"""The toggle table's slots and the tail that prints their parity."""

from collections.abc import Sequence
from typing import Protocol

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.languages.slow_acv_mammalian._banking import _PRINT, _exact_append, _route
from esolangs.languages.slow_acv_mammalian._sums import _MODULUS, _W, _replay, _Sums
from esolangs.languages.slow_acv_mammalian.dialect import ARRAYS as _ARRAYS

#: Tail tokens reserved after the last slot; SPRINT pads the unused front.
_TOGGLE_ROOM = 48


class _Run(Protocol):
    """What :func:`_toggled` writes after the landing: ``room`` tokens."""

    room: int

    def tokens(self) -> list[str]:
        """Return them."""


class _ToggleTail:
    """Plant the print arrays, solve the dispatch head and the parity tail.

    The dispatch lands with ``acc`` = array 16's sum ``A`` on array 16,
    whose head ``h`` is a multiple of 23 there.  Every token after the
    landing runs: DIGEST flips ``acc`` between ``A`` and 0, and SPRINT is
    a no-op in both (``A`` exceeds array 16's length; ``h`` moves 23).
    The tail then splits on ``acc``: ``s1`` SEEDs and a SPRINT send the
    0 run to array ``Z`` and leave the ``A`` run on 16; EXCRETE clears
    both; ``s2`` SEEDs and a SPRINT send them to print arrays 18 and 12,
    each ``[head, digit, 1]``.  CONSUME takes the digit and PRONOUNCE
    prints it; a head of at least 49 makes the LEAPFROG after it halt.
    """

    def __init__(self, array: int = _W, *, late: int = 0) -> None:
        self.room = _TOGGLE_ROOM + late
        # Ignored inputs left to read: ACCEPT appends to array 0 alone, and
        # past the split nothing reads it.
        self.late = late
        self.split: tuple[int, int] = (0, 0)
        # The dispatch array: 16, or 0 for the Horner arm.
        self.array = array

    def close(self, st: _Sums) -> list[str]:
        """Return the print plants and the dispatch, replayed onto ``st``."""
        tokens: list[str] = []
        for digit, array in enumerate(_PRINT):
            tokens += _route(st, array)
            tokens += _exact_append(st, _ASCII_ZERO + digit)
            # The final LEAPFROG needs a nonzero last cell, of any value.
            tokens += _exact_append(st, 1, nonzero=st.thrifty)
        tokens += _route(st, self.array)
        dispatch = [*["SEED"] * self._solve(st), "DIGEST", "LEAPFROG"]
        _replay(st, dispatch)
        return tokens + dispatch

    def _solve(self, st: _Sums) -> int:
        best: tuple[int, int, int, int] | None = None
        p0, p1 = _PRINT
        w, step = self.array, self.array + 1
        for d in range(_MODULUS):
            h = (st.heads[w] + step * d) % _MODULUS
            if h % _ARRAYS:
                continue
            for s in range(self.room - self.late - 7):
                if (w + (h + step * s) % _MODULUS) % _ARRAYS != p1:
                    continue
                if any(
                    (st.heads[p] + (p + 1) * (d + s)) % _MODULUS <= _ASCII_ZERO
                    for p in _PRINT
                ):
                    continue
                for s1 in range(s + 1):
                    z = (w + (h + step * s1) % _MODULUS) % _ARRAYS
                    if z in (w, p0):
                        continue
                    head = (st.heads[z] + (z + 1) * (d + s)) % _MODULUS
                    if (z + head) % _ARRAYS == p0 and (best is None or d + s < best[0]):
                        best = (d + s, d, s1, s - s1)
        if best is None:  # pragma: no cover - every head class is reachable
            raise AssertionError("no toggle tail fits the reserved room")
        self.split = best[2:]
        return best[1]

    def tokens(self) -> list[str]:
        s1, s2 = self.split
        tail = ["SEED"] * s1 + ["SPRINT", "EXCRETE"]
        tail += ["ACCEPT"] * self.late + ["SEED"] * s2
        # The closing SPRINT guards ``cont``, which the opening jump targets.
        tail += ["SPRINT", "CONSUME", "PRONOUNCE", "LEAPFROG", "SPRINT"]
        return ["SPRINT"] * (self.room - len(tail)) + tail


def _toggled(
    tokens: list[str],
    slots: dict[int, str],
    base: int,
    end: int,
    toggle: _Run,
    resume: str,
) -> str:
    """Fill the landing from ``base`` to ``end`` by the rows' ``slots``."""
    # Walk back from the tail: a slot runs DIGEST when the parity after it
    # disagrees with its row; the ``A`` (even) run prints 1.
    shift = resume == "at"
    odd = False
    for pos in range(end - 1, base - 1, -1):
        held = slots.get(pos)
        flip = held is not None and odd != (held == "0")
        tokens[pos - shift] = "DIGEST" if flip else "SPRINT"
        odd ^= flip
    tokens[base - 1 if not shift else end - 1] = "SPRINT"
    tokens[end : end + toggle.room] = toggle.tokens()
    return " ".join(tokens)


def _gaps(weights: Sequence[int]) -> tuple[list[int], int]:
    """Count the ignored inputs, weight 0, before each other one, and after the last."""
    gaps, ignored = [], 0
    for weight in weights:
        if weight:
            gaps.append(ignored)
            ignored = 0
        else:
            ignored += 1
    return gaps, ignored
