"""Thing of Shock Boolean program generator: a timed multiplexer diagram.

Each input is a node whose starting counter is the bit, so a one pulses
at tick 0.  Every other node starts at its ready tick r: in shock until
then, it discards pulses, and its countdown pulse at r - 1 lands on a
receiver still in shock.  Calm at r, it counts the pulses sent at r, and
a count of k pulses k ticks later.

Level h, ready at r = 2 + 3h, tests essential input m - 1 - h.  Relays
delay the input to r; a NOT combiner ready at r - 2 sees the input and a
clock at r - 1, and pulses at r only without the input, its own pulse at
r - 1 masking the clock.  A multiplexer is two AND combiners ready at r,
one on its left child and the negation, one on its right child and the
input, and a merge ready at r + 2: one pulse makes a combiner pulse at
r + 1, while the merge is in shock, and two at r + 2, so the merge holds
1 at r + 3 exactly when the selected child pulsed at r.  A constant 1
child is a clock, a constant 0 one is nothing, and equal children share
one node, so the read counter at 2 + 3m is the answer.

Size:
    O(T/log T) multiplexers, each named in O(log T) chars: O(T);
    n=4 parity: 565 chars, n=10 random 1847: 10,386 chars

Decisions:
    The merge filters its own combiners and the NOT combiner feeds the AND
    unfiltered: 3 nodes a multiplexer, not the screen's 5, and 3 ticks a
    level, not 4 ([ablations.merge_filter_20261129]: 10386 chars, not 19278).
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.thing_of_shock.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
_DIGITS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
#: A subtree that never pulses: it needs no node.
_ZERO = -1


def _name(index: int) -> str:
    """Base 62, shortest first: no name is reserved or starts a comment."""
    digits = _DIGITS[index % 62]
    while index >= 62:
        index = index // 62 - 1
        digits = _DIGITS[index % 62] + digits
    return digits


def _ready(level: int) -> int:
    return 2 + 3 * level


class _Graph:
    """Nodes as starting counters (None for an input) and their sources."""

    def __init__(self, inputs: int) -> None:
        self.counters: list[int | None] = [None] * inputs
        self.sources: list[tuple[int, ...]] = [()] * inputs
        self.clocks: dict[int, int] = {}
        self.muxes: dict[tuple[int, int, int], int] = {}

    def node(self, counter: int, *sources: int) -> int:
        self.counters.append(counter)
        self.sources.append(tuple(s for s in sources if s != _ZERO))
        return len(self.counters) - 1

    def clock(self, tick: int) -> int:
        """A node whose one pulse is at ``tick``."""
        if tick not in self.clocks:
            self.clocks[tick] = self.node(tick + 1)
        return self.clocks[tick]

    def test(self, slot: int, level: int) -> tuple[int, int]:
        """The negated and the plain input, each pulsing at the level's ready tick."""
        r = _ready(level)
        signal = slot
        for tick in range(r - 2):
            signal = self.node(tick, signal)
        negated = self.node(r - 2, signal, self.clock(r - 1))
        for tick in range(r - 2, r):
            signal = self.node(tick, signal)
        return negated, signal

    def choose(self, left: int, right: int, bit: tuple[int, int], level: int) -> int:
        """Pulse at the next level's ready tick with the child the bit selects."""
        if left == right and left in (_ZERO, self.clocks.get(_ready(level))):
            # A constant child is a constant: nothing, or the next clock.
            return left if left == _ZERO else self.clock(_ready(level + 1))
        key = (left, right, level)
        if key not in self.muxes:
            r = _ready(level)
            negated, plain = bit
            both = [
                self.node(r, child, signal)
                for child, signal in ((left, negated), (right, plain))
                if child != _ZERO
            ]
            self.muxes[key] = self.node(r + 2, *both)
        return self.muxes[key]


def _diagram(graph: _Graph, used: list[int], table: str) -> int:
    """Build the shared multiplexer diagram, bottom level first; return its root."""
    level = [_ZERO if bit == "0" else graph.clock(_ready(0)) for bit in table]
    for h, slot in enumerate(reversed(used)):
        bit = graph.test(slot, h)
        level = [
            graph.choose(level[i], level[i + 1], bit, h)
            for i in range(0, len(level), 2)
        ]
    return level[0]


def _render(graph: _Graph, root: int, tick: int) -> TemplateLayout:
    """Input lines, counters grouped by value, edges grouped by sources."""
    by_value: dict[int, list[int]] = {}
    by_sources: dict[tuple[int, ...], list[int]] = {}
    uses = [0] * len(graph.counters)
    for node, counter in enumerate(graph.counters):
        if counter:
            by_value.setdefault(counter, []).append(node)
            uses[node] += 1
        if graph.sources[node]:
            group = by_sources.setdefault(graph.sources[node], [])
            if not group:
                for source in graph.sources[node]:
                    uses[source] += 1
            group.append(node)
            uses[node] += 1
    # The most mentioned nodes take the shortest names.
    order = sorted(range(len(uses)), key=lambda node: -uses[node])
    names = [""] * len(uses)
    for rank, node in enumerate(order):
        names[node] = _name(rank)
    tokens: list[str | InputSlot] = []
    for node, counter in enumerate(graph.counters):
        if counter is None:
            tokens.extend((f"{names[node]} = ", _INPUT, "\n"))
    lines = [
        f"{' '.join(names[x] for x in group)} = {value}"
        for value, group in by_value.items()
    ]
    lines += [
        f"{' '.join(names[s] for s in sources)} -> {' '.join(names[x] for x in group)}"
        for sources, group in by_sources.items()
    ]
    lines.append(f"{names[root]} @ {tick}")
    tokens.append("\n".join(lines) + "\n")
    return layout_fragments(tokens)


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    graph = _Graph(n)
    if (bit := constant_output(truth_table)) is not None:
        # The inputs stand alone; a counter of 1 or 0 is read at tick 0.
        return _render(graph, graph.node(int(bit)), 0)
    used = essential_inputs(truth_table, n)
    root = _diagram(graph, used, read_at(truth_table, used, n))
    return _render(graph, root, _ready(len(used)))


def thing_of_shock(truth_table: str) -> str:
    """Build a graph whose read counter is ``truth_table[row]`` for the inputs."""
    return _layout(truth_table).source


def thing_of_shock_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def thing_of_shock_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Keep the emitted lines: each is one command and none can be split."""
    return request.template_source()
