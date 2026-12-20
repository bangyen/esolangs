"""Proof that a machine on one stack runs forever: docs/proofs/weaker-classes.md."""

from __future__ import annotations

from collections.abc import Hashable


class Lasso:
    """Finds a repeat of the control above a part of the stack left alone."""

    def __init__(self) -> None:
        self._records: list[tuple[int, Hashable]] = []
        self._keys: set[Hashable] = set()

    def closes(self, key: Hashable, height: int) -> bool:
        """Return whether this step repeats an earlier one.

        ``key`` is all that a step reads: the control and the top few values.  The
        run repeats forever if it was the same before, with a stack as high or
        lower, and the stack has not been lower than that since.
        """
        while self._records and self._records[-1][0] > height:
            self._keys.discard(self._records.pop()[1])
        if key in self._keys:
            return True
        self._records.append((height, key))
        self._keys.add(key)
        return False
