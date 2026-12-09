"""Round-per-level tag-system diagram: each level's distinct subtables once.

Shared by the productions-and-queue tag generators: :class:`TagDiagram`
plans it.
"""

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.template import InputSlot


class TagDiagram:
    """Round-per-level diagram: each distinct subtable once per level.

    Round r >= 1 holds the shifter (``0`` iff x_{r-1} is set), then one
    P-bit copy per later set input, its ``1`` at 3k for distance k, then the
    level r-1 node's region G.1.H.  Phase is additive within a round, so an
    input's only trace is presence: a copy is read at base + x_{r-2} +
    x_{r-1} + 3k and productions 3k..3k+2 all re-append it one closer (the
    shifter at k=1).  The node's ``1`` lands on production B + 2c + x_{r-1};
    G = B + 2c' - x cancels the start's drift and the region's length P - x
    restores the next start to base + x_{r-1}.  Last-level productions
    append the answer, deleted last at an empty phase.  Inputs enter at 3(i+1)
    in round 0; an ignored one waits for empty phase 0-2.  Productions are
    rotated so an essential first input is the first queued bit.  An absent copy
    shifts later reads by P, so every copy and region costs about P
    characters with P = 3m + 2 + 2N for N level nodes: about P^2 in all.
    """

    def __init__(self, n: int, used: list[int], table: str, slot: InputSlot) -> None:
        """Give each (level, subtable) a node slot, in first-occurrence order."""
        m = len(used)
        ids = subtree_ids(table)
        self.slot: dict[tuple[int, int], int] = {}
        self.halves: list[tuple[int, int, int]] = []
        for depth in range(m):
            below = ids[depth + 1]
            for block, node in enumerate(ids[depth]):
                if (depth, node) not in self.slot:
                    self.slot[depth, node] = len(self.halves)
                    self.halves.append((depth, below[2 * block], below[2 * block + 1]))
        self.n, self.m, self.used, self.input = n, m, used, slot
        self.base = 3 * m + 2
        self.period = self.base + 2 * len(self.halves)

    def _start(self) -> int:
        """Phase of the first queued bit: an essential first input reads at 3."""
        return 3 if self.used[0] == 0 else 0

    def queue(self) -> list[str | InputSlot]:
        """Round 0: inputs at phase 3(i+1), the root marker, then a lead back to 0."""
        period, rank = self.period, {slot: i for i, slot in enumerate(self.used)}
        queue: list[str | InputSlot] = []
        phase = self._start()
        for slot in range(self.n):
            level = rank.get(slot)
            target = 3 * level + 3 if level is not None else phase if phase < 3 else 0
            queue += ("0" * ((target - phase) % period), self.input)
            phase = target + 1
        queue += ("0" * (3 * self.m + 1 - phase), "1", "0" * (period - self.base))
        return queue

    def rule_bits(self) -> int:
        """Total production length, by formula: building them costs O(P^2)."""
        m, period = self.m, self.period
        copies = 3 + 3 * period * (m - 2) + period if m > 1 else 1
        nodes = sum(
            2 if depth == m - 1 else 2 * period - 1 for depth, _, _ in self.halves
        )
        return copies + period + nodes

    def queue_bits(self) -> int:
        """Round-0 queue length, an input slot counting one."""
        return sum(len(i) if isinstance(i, str) else 1 for i in self.queue())

    def productions(self) -> list[str]:
        """Productions by phase, rotated so the queue opens on its first input."""
        m, period, base = self.m, self.period, self.base

        def copy(k: int) -> str:
            return "0" * (3 * k) + "1" + "0" * (period - 3 * k - 1) if k else "0"

        def region(node: int, bit: int) -> str:
            return (
                "0" * (base + 2 * node - bit)
                + "1"
                + "0" * (period - base - 2 * node - 1)
            )

        rules = [""] * period
        for k in range(1, m):
            rules[3 * k : 3 * k + 3] = [copy(k - 1)] * 3
        rules[3 * m] = copy(m - 1)
        rules[3 * m + 1] = region(0, 0)
        for node, (depth, *children) in enumerate(self.halves):
            for bit, child in enumerate(children):
                last = depth == m - 1
                rules[base + 2 * node + bit] = (
                    str(child) if last else region(self.slot[depth + 1, child], bit)
                )
        # Production i serves phase i + start, so round 0 needs no lead.
        start = self._start()
        return rules[start:] + rules[:start]
