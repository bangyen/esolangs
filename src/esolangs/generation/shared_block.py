"""Select repeated residuals from the tree that survives sibling folding."""

from __future__ import annotations

from dataclasses import dataclass

from esolangs.generation.helpers import subtree_ids


@dataclass(frozen=True, slots=True)
class ContinuationCost[KeyT]:
    """A local maximum plus its eventual normal or deferred continuation."""

    value: int
    children: tuple[ContinuationCost[KeyT], ...] = ()
    target: KeyT | None = None

    def evaluate(self, tails: dict[KeyT | None, int]) -> int:
        """Return the worst reachable cost with the supplied continuations."""
        return self.value + (
            max(child.evaluate(tails) for child in self.children)
            if self.children
            else tails[self.target]
        )


def repeated_block(table: str) -> tuple[int, int] | None:
    """Return (depth, first row) with greatest repeated-span saving, or None."""
    found = _repeated_blocks(table)
    if not found:
        return None
    depth, row, _ = max(found, key=lambda block: block[2])
    return depth, row


def repeated_blocks(table: str) -> tuple[tuple[int, int], ...]:
    """Return the greatest repeated-span residual at each folded tree level."""
    best: dict[int, tuple[int, int]] = {}
    for depth, row, saving in _repeated_blocks(table):
        if depth not in best or saving > best[depth][1]:
            best[depth] = row, saving
    return tuple((depth, row) for depth, (row, _) in best.items())


def _repeated_blocks(table: str) -> list[tuple[int, int, int]]:
    ids = subtree_ids(table)
    n = len(ids) - 1
    live = {ids[0][0]: (1, 0)}
    found: list[tuple[int, int, int]] = []
    for depth in range(n):
        span = 1 << (n - depth)
        following: dict[int, tuple[int, int]] = {}
        for key, (copies, row) in live.items():
            if key < 2:
                continue
            saving = (copies - 1) * span
            # Single raw states can repeat after identifying complements.
            if span >= 4 and saving > 0:
                found.append((depth, row, saving))
            block = row // span
            zero, one = ids[depth + 1][2 * block : 2 * block + 2]
            children = (
                [(zero, row)] if zero == one else [(zero, row), (one, row + span // 2)]
            )
            for child, first in children:
                previous, kept_first = following.get(child, (0, first))
                following[child] = (previous + copies, kept_first)
        live = following
    return found
