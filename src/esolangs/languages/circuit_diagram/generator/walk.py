"""A small state machine as gates: one stage an input, a wire a state.

State ``u`` is above ``t`` when every later input that ``t`` accepts ``u``
accepts too.  A wire is 1 in its state and never unless the machine is in it
or above, and the answer ORs the accepting wires.  So a state takes a wire
from each state moving into it, one into a state above may join or not, and
``11`` adjacent keeps ``x`` and ``found | (prev & x)`` a stage.
"""

from __future__ import annotations

from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.circuit_diagram.generator.tracks import (
    TrackLayout,
    _Reads,
    _Tracks,
)

#: The most states tried: a stage costs a few gates a state, and at n=12 six
#: states (``01011`` contained) already draw larger than the lookup.
_STATES = 6

#: A constant, or a node's number.
type _Net = bool | int


class _Netlist:
    """Gates over the inputs, constants folded and repeats shared."""

    def __init__(self, inputs: int) -> None:
        #: ``("i",)``, ``("~", a)`` or ``(glyph, a, b)``.
        self.nodes: list[tuple[str, int, int]] = [("i", i, i) for i in range(inputs)]
        self.seen: dict[tuple[str, int, int], int] = {}

    def node(self, kind: str, a: int, b: int) -> int:
        key = (kind, min(a, b), max(a, b))
        if key not in self.seen:
            self.seen[key] = len(self.nodes)
            self.nodes.append(key)
        return self.seen[key]

    def invert(self, a: _Net) -> _Net:
        if isinstance(a, bool):
            return not a
        kind, left, right = self.nodes[a]
        if kind == "~":
            return left
        if kind in "aoAO":
            return self.node(kind.swapcase(), left, right)
        return self.node("~", a, a)

    def gate(self, kind: str, a: _Net, b: _Net) -> _Net:
        """``a`` AND or OR ``b``, two inverted arms read by the dual gate."""
        absorbing = kind == "o"
        if isinstance(a, bool):
            return a if a is absorbing else b
        if isinstance(b, bool):
            return b if b is absorbing else a
        if a == b:
            return a
        if self.nodes[a][0] == "~" and self.nodes[b][0] == "~":
            dual = "O" if kind == "a" else "A"
            return self.node(dual, self.nodes[a][1], self.nodes[b][1])
        return self.node(kind, a, b)

    def any(self, arms: list[_Net]) -> _Net:
        out: _Net = False
        for arm in arms:
            out = self.gate("o", out, arm)
        return out

    def live(self, root: int) -> list[int]:
        """Return the gates ``root`` reads, inputs excluded, in order."""
        needed = {root}
        for at in range(len(self.nodes) - 1, -1, -1):
            kind, a, b = self.nodes[at]
            if at in needed and kind != "i":
                needed |= {a, b}
        return [at for at in sorted(needed) if self.nodes[at][0] != "i"]


def _above(found: Machine, answers: list[bool | None]) -> set[tuple[int, int]]:
    """Return the pairs ``(t, u)`` with ``u`` accepting all that ``t`` does."""
    states = range(len(answers))
    pairs = {
        (t, u)
        for t in states
        for u in states
        if not (answers[t] is True and answers[u] is False)
    }
    while True:
        kept = {
            (t, u)
            for t, u in pairs
            if all(
                half[t] is None or half[u] is None or (half[t], half[u]) in pairs
                for half in found.moves
            )
        }
        if kept == pairs:
            return pairs
        pairs = kept


def _net(
    found: Machine, used: list[int], inputs: int, *, wanted: bool
) -> tuple[_Netlist, _Net]:
    """Return the gates of the walk whose wires OR up to answering ``wanted``."""
    states = range(len(found.answers))
    answers = [None if a is None else a is wanted for a in found.answers]
    above = _above(found, answers)
    # A state below every other may hold its wire at 1 throughout.
    bottom = {t for t in states if all((t, u) in above for u in states)}
    net = _Netlist(inputs)
    wires: dict[int, _Net] = {s: s == found.start or s in bottom for s in states}
    for i in used:
        after: dict[int, _Net] = dict.fromkeys(bottom, True)
        for to in wires.keys() - bottom:
            arms: list[set[int]] = []
            sure = []
            for half in found.moves:
                sources = {s for s in wires if half[s] == to and wires[s] is not False}
                over = {
                    s
                    for s in wires
                    if (into := half[s]) is not None and (to, into) in above
                }
                # A constant wire moving to this state or above settles it.
                sure.append(any(wires[s] is True for s in over))
                arms.append(sources)
            both = arms[0] & arms[1]
            if sure[0]:
                arms[0], both = set(), set()
            if sure[1]:
                arms[1], both = set(), set()
            shared = net.any([wires[s] for s in sorted(both)])
            zero, one = (
                True if true else net.any([wires[s] for s in sorted(arm - both)])
                for arm, true in zip(arms, sure, strict=True)
            )
            if zero is True and one is True:
                after[to] = True
                continue
            terms = net.gate(
                "o",
                net.gate("a", net.invert(i), zero),
                net.gate("a", i, one),
            )
            after[to] = net.gate("o", shared, terms)
        wires = {s: after[s] for s in states}
    answer = net.any([w for s, w in wires.items() if answers[s]])
    return net, answer if wanted else net.invert(answer)


def _draw(net: _Netlist, root: int, builder: _Reads, inputs: int) -> None:
    """Emit ``root``'s gates; both of the tracks' passes make the same calls."""
    signal = {i: builder.input_bus() for i in range(inputs)}
    for at in net.live(root):
        kind, a, b = net.nodes[at]
        if kind == "~":
            signal[at] = builder.invert(signal[a])
        else:
            signal[at] = builder.gate(kind, signal[a], signal[b])
    builder.output(signal[root])


def walk_circuit(table: str, inputs: int, ceiling: int) -> TrackLayout | None:
    """Return the walk with the fewest gates, or None where it cannot fit."""
    used = essential_inputs(table, inputs)
    found = machine(read_at(table, used, inputs), _STATES)
    if found is None or len(used) < 2:
        return None
    nets = [_net(found, used, inputs, wanted=wanted) for wanted in (True, False)]
    drawn = [(net, root) for net, root in nets if not isinstance(root, bool)]
    if not drawn:
        return None
    net, root = min(drawn, key=lambda pair: len(pair[0].live(pair[1])))
    gates = len(net.live(root))
    # Three columns a gate and the print, by the port rows.
    if not gates or (3 * gates + 2) * (2 * inputs - 1) > ceiling:
        return None
    reads = _Reads()
    _draw(net, root, reads, inputs)
    tracks = _Tracks(reads.reads, inputs, gates)
    _draw(net, root, tracks, inputs)
    return tracks.layout
