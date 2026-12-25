"""COD halting decided in polynomial time, for docs/proofs/halting-cost.md#cod.

A cod's class is its value if that is at most ``bound`` = (S + 1)^2 in size (S = 4
open cells, the states), and else its sign.  Any bound gives the right answer; the
proof that the loops are few needs this one.  Moves see only whether a value is 0,
so (state, class) is a finite graph X, exact until a cod of a signed class reaches
0: a *crossing*.  Each loop finds X's first event (a failure, read or meeting):
one comes within |X|^2 ticks or never.  If one comes, run exactly to it.  If none,
jump by doubling tables to the tick before the first crossing.  With neither, the
run halts iff no cod is left.
"""

from __future__ import annotations

from typing import cast

from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.cod.interpreter import (
    _advance,
    _Cod,
    _move,
    _parse,
)
from esolangs.languages.cod.tests.cod_compiler import readers

BIG = 10**9  # the class of a value beyond the bound, with its sign
_STAND_IN = 10**6  # a value of that class
_INF = 10**400

#: A cod in X: row, column, heading and class.
type Node = tuple[int, int, str, int]
#: After 2**j ticks: a node, the weight, and the least (greatest) weight at a
#: position of class +BIG (-BIG).
type Leap = tuple[Node, int, int, int]
type Step = tuple[str | None, list[tuple[Node, int]], tuple[int, int] | None]


class _Graph:
    def __init__(self, code: str, bound: int | None) -> None:
        self.image = _parse(code)
        cells = sum(ch != "~" for row in self.image.grid for ch in row)
        self.bound = (4 * cells + 1) ** 2 if bound is None else bound
        self.steps: dict[Node, Step] = {}
        self.table: dict[tuple[Node, int], list[Leap]] = {}

    def node(self, cod: _Cod) -> Node:
        r, c, d, v = cod
        return (r, c, d, v if abs(v) <= self.bound else BIG if v > 0 else -BIG)

    def step(self, x: Node) -> Step:
        """Return the event ("read", "fail" or None), children and next cell."""
        if x in self.steps:
            return self.steps[x]
        r, c, d, k = x
        v = k if abs(k) < BIG else _STAND_IN if k > 0 else -_STAND_IN
        cod = cast("_Cod", (r, c, d, v))
        out: Step
        try:
            to = _move(self.image, cod)[:2]
            if readers((cod,), self.image):
                out = ("read", [], to)
            else:
                after, _ = _advance((cod,), self.image, ())
                kids = []
                for r2, c2, d2, v2 in after:
                    k2 = k if abs(k) >= BIG else self.node((r2, c2, d2, v2))[3]
                    kids.append(((r2, c2, d2, k2), v2 - v))
                out = (None, kids, to)
        except (ProgramError, HaltError):
            out = ("fail", [], None)
        self.steps[x] = out
        return out

    def first_event(self, nodes: list[Node]) -> int | None:
        """Return the ticks until X's first event from these cods, or None."""
        best: int | None = None
        seen: set[Node] = set()
        frontier, t = set(nodes), 0
        twins: dict[int, set[tuple[Node, Node]]] = {}
        while frontier and (best is None or t < best):
            later: set[Node] = set()
            for x in frontier - seen:
                seen.add(x)
                event, kids, _ = self.step(x)
                if event:
                    best = t + 1 if best is None else min(best, t + 1)
                ys = sorted(y for y, _ in kids)
                later.update(ys)
                if len(ys) == 2:
                    twins.setdefault(t + 1, set()).add((ys[0], ys[1]))
            frontier, t = later - seen, t + 1
        # Pairs: two cods now, or two from one split, and their descendants.
        layer: dict[int, set[tuple[Node, Node]]] = {
            0: {
                (min(a, b), max(a, b))
                for i, a in enumerate(nodes)
                for b in nodes[i + 1 :]
            }
        }
        met: set[tuple[Node, Node]] = set()
        t = 0
        while (layer.get(t) or t <= max(twins, default=0)) and (
            best is None or t + 1 < best
        ):
            later2: set[tuple[Node, Node]] = set()
            for a, b in (layer.pop(t, set()) | twins.get(t, set())) - met:
                met.add((a, b))
                ea, ka, ta = self.step(a)
                eb, kb, tb = self.step(b)
                if ea or eb:
                    continue  # counted above
                pa, pb = a[:2], b[:2]
                if (ta != pa and ta == pb) or (tb != pb and tb == pa) or ta == tb:
                    best = t + 1
                    break
                later2 |= {(min(y, z), max(y, z)) for y, _ in ka for z, _ in kb}
            layer[t + 1] = layer.get(t + 1, set()) | later2
            t += 1
        return best

    def leaps(self, x: Node, j: int) -> list[Leap]:
        """Return the cods 2**j ticks after one at ``x``, building levels bottom up."""
        need = [(x, j)]
        while need:
            y, k = need[-1]
            if (y, k) in self.table:
                need.pop()
            elif k == 0:
                _, kids, _ = self.step(y)
                self.table[y, 0] = [
                    (z, w, w if z[3] == BIG else _INF, w if z[3] == -BIG else -_INF)
                    for z, w in kids
                ]
            elif (y, k - 1) not in self.table:
                need.append((y, k - 1))
            elif missing := [
                (z, k - 1)
                for z, *_ in self.table[y, k - 1]
                if (z, k - 1) not in self.table
            ]:
                need.extend(missing)
            else:
                self.table[y, k] = [
                    (u, w1 + w2, min(m1, w1 + m2), max(n1, w1 + n2))
                    for z, w1, m1, n1 in self.table[y, k - 1]
                    for u, w2, m2, n2 in self.table[z, k - 1]
                ]
        return self.table[x, j]


def decide(
    code: str,
    numbers: list[int],
    *,
    bound: int | None = None,
    blind: bool = False,
    loops: int = 1000,
) -> tuple[str, int]:
    """Return how the run ends ("halt", "error" or "forever") and the loops taken.

    ``blind`` ignores crossings, a control.  Raises AssertionError past ``loops``.
    """
    graph = _Graph(code, bound)
    image = graph.image
    state = image.start
    feed = list(numbers)
    for loop in range(loops):
        if not state:
            return "halt", loop
        ticks = graph.first_event([graph.node(cod) for cod in state])
        if ticks is not None:
            for _ in range(ticks):
                try:
                    k = readers(state, image)
                    if k > len(feed):
                        return "error", loop
                    state, _ = _advance(state, image, feed[:k])
                    feed = feed[k:]
                except (ProgramError, HaltError):
                    return "error", loop
                if not state:
                    return "halt", loop
            continue
        # No event in X: jump to the tick before the first crossing.
        size = len(graph.steps) + 2 * graph.bound + 8
        largest = max([abs(v) for *_, v in state] + [abs(v) for v in feed] + [1])
        top = ((largest + size) * 2 * size).bit_length() + 1
        cods = [(graph.node(cod), cod[3]) for cod in state]
        jumped = 0
        for j in range(top, -1, -1):
            after = [
                (y, v + w, v + m <= 0 or v + n >= 0)
                for x, v in cods
                for y, w, m, n in graph.leaps(x, j)
            ]
            if blind or not any(cross for *_, cross in after):
                cods = [(y, v) for y, v, _ in after]
                jumped += 1 << j
        if jumped == (1 << (top + 1)) - 1:
            return ("forever" if cods else "halt"), loop
        state = tuple(cast("_Cod", (*y[:3], v)) for y, v in cods)
        try:
            state, _ = _advance(state, image, ())  # the crossing, run exactly
        except (ProgramError, HaltError):
            return "error", loop
    raise AssertionError("too many loops")
