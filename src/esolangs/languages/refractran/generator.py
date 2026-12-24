"""REFRACTRAN Boolean generator: a bank of packed chunks or a decision diagram.

The shortest wins.  A bank (``bank.py``) holds a chunk of rows a fraction.
The diagram takes three fractions a node: the integer carries one counter,
and an odd marker per visited node whose child had an earlier parent.
Reverse search tests the selected input and releases the child counter.
Labels are the smallest primes past the inputs, in reading order.
A node divides by its input's prime, so the levels may test the inputs in any
order: as given or with their halves in step, from either end, the one of
fewest nodes (n=12 a < b: 3,948 -> 369 chars).
A table few states answer races a walk of them (:mod:`.walk`): n=12 runs by
threes 1,119 -> 675 chars.  Two adjacent ones keep the diagram, 471 to 632.
Where the table is two halves xored, two diagrams run in turn, the first
one's answer the second's first input (:func:`_split_layouts`).
A table symmetric in its essential inputs puts them on one prime and spends
a fraction a count (:func:`_counted_layout`); inputs that interchange only
within classes are on a power of it a class.
Constants omit fractions. Parity exchanges pairs of factors of two for
threes, leaving the result in the low bit. Inputs are ordered exponents.

Size:
    O(T) characters; n=10 random 1847: 1,676 chars. Constants: 4n + 1 chars.
"""

from collections.abc import Iterator, Sequence

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.decision import DecisionNode, reduced_diagram
from esolangs.generation.fraction_templates import fraction_template, wrap_fractions
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import STATES, machines
from esolangs.generation.projection import (
    counted_lookups,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import TemplateLayout
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import balance_score
from esolangs.languages.refractran.bank import bank, primes_through
from esolangs.languages.refractran.walk import walked
from esolangs.runtime.memory import format_integer


def input_primes(n: int) -> list[int]:
    """Reserve 2 and 3 for the terminal counters."""
    rank = n + 2
    return primes_through(2 * rank * (rank.bit_length() + 1))[2:rank]


def label_primes(inputs: list[int], count: int) -> list[int]:
    """Return the ``count`` smallest primes past the input primes."""
    rank = len(inputs) + 2 + count
    return primes_through(2 * rank * (rank.bit_length() + 1))[len(inputs) + 2 : rank]


def edge_marks(
    diagram: tuple[DecisionNode, ...], nodes: range
) -> list[tuple[bool, bool]]:
    """Whether each node's zero and one edges carry the node's marker.

    A released child passes the fractions of its later parents; their
    markers keep those from firing.  The first parent has no earlier one
    to guard against, so its edge goes bare.
    """
    referenced: set[int] = set()
    marks = []
    for node in nodes:
        _, zero, one = diagram[node]
        marks.append((zero in referenced, one in referenced))
        referenced.update((zero, one))
    return marks


def bank_widths(n: int) -> range:
    """Low inputs a chunk: near ``log2(n)``, where columns cost as much as chunks."""
    middle = n.bit_length()
    # From 16 inputs the narrowest never wins and its guards take seconds.
    return range(max(1, middle - (n < 16)), min(n, middle + 1) + 1)


def _fewest(table: str, n: int) -> tuple[tuple[DecisionNode, ...], int, list[int]]:
    """Return the diagram of fewest nodes over the named orders, and its order."""
    used = essential_inputs(table, n)
    ignored = [i for i in range(n) if i not in used]
    orders = [[*order, *ignored] for order in named_orders(used)]
    drawn = [(*reduced_diagram(read_at(table, order, n), n), order) for order in orders]
    return min(drawn, key=lambda option: len(option[0]))


def _layouts(table: str) -> list[TemplateLayout]:
    """The constant or parity form alone, else the diagram and every bank."""
    n = _validate_truth_table(table)
    if (bias := parity_bias(table)) is not None:
        # The first forward 1/3 misses. Each subsequent reflection at 1/4
        # consumes two powers of two and returns through 1/3, adding a three.
        return [fraction_template([2] * n, ["1/3", "1/4"], root=str(2 - bias))]
    diagram, root = reduced_diagram(table, n)
    if root < 2:
        return [fraction_template([3] * n, [], root="1" if root else "2")]
    used = essential_inputs(table, n)
    banks = [bank(table, n, used, low) for low in bank_widths(len(used))]
    layouts = [_diagram_layout(diagram, root, range(n)), *banks]
    # A node tests its input's prime, whichever it is, so any order serves; the
    # diagram of fewest nodes is the one worth drawing.
    fewest = _fewest(table, n)
    if len(fewest[0]) < len(diagram):
        layouts.append(_diagram_layout(*fewest))
    shortest = min(len(layout.source) for layout in layouts)
    # The k denominators alone are over k**2 / 5 digits.
    layouts += [
        _counted_layout(*lookup)
        for lookup in counted_lookups(input_weights(table, n, essential=used))
        if len(lookup.table) ** 2 < 5 * shortest
    ]
    layouts += _split_layouts(table, n)
    states = min(map(len, (layout.source for layout in layouts))) // _STATE_CHARS
    return [*layouts, *_walk_layouts(table, n, states)]


#: What a walk spends a state, more or less: a machine past the length to beat
#: over this is not looked for.
_STATE_CHARS = 20


def _walk_layouts(table: str, n: int, states: int) -> Iterator[TemplateLayout]:
    """Yield the state-machine walks of at most ``states`` states."""
    used = essential_inputs(table, n)
    found = machines(read_at(table, used, n), len(used), min(states, STATES))
    for order, machine in found:
        yield walked(machine, [used[i] for i in order], n)


def _split_layouts(table: str, n: int) -> Iterator[TemplateLayout]:
    """Yield two diagrams run in turn, the first's answer the second's input 0.

    Past the first list the value holds its leaf, 2 or 3, which one of two
    fractions trades for the second's root, with the second's input prime
    where the leaf is 3.  Either turns back once: the first list ends in a
    ``1/p``, and a ``1/s`` parts the two, so the next scan is forward.  The
    second's primes are its own, and no scan of it reaches back past its root.
    """
    for m, first, second in split_tables(table, n):
        low, root1, order1 = _fewest(first, m)
        high, root2, order2 = _fewest(second, n - m + 1)
        # A prime an input, then the bit's: the second's input 0.
        primes = input_primes(n + 1)
        spots = [primes[n], *primes[m:n]]
        fractions, start, taken = _wired(
            low, root1, [primes[i] for i in order1], primes, 0
        )
        later, entry, taken = _wired(
            high, root2, [spots[i] for i in order2], primes, taken
        )
        spacer = label_primes(primes, taken + 1)[-1]
        join = [f"{entry}/2", f"1/{spacer}", f"{entry * primes[n]}/3"]
        yield fraction_template(
            primes[:n], [*fractions, *join, *later], root=str(start)
        )


def _counted_layout(weights: tuple[int, ...], counts: str) -> TemplateLayout:
    """Return the layout whose essential inputs share the prime 3.

    The exponent of 3 is their count of ones; inputs that interchange only
    within classes are on ``3**w``, w a weight a class, and it is the
    weighted count.  From the top count down, the
    first fraction to divide is the count's own: it leaves a prime of its own,
    doubled where the count answers 0, which no earlier fraction divides on
    the way back.  Zero ones reach a closing ``2/1`` where they answer 0.
    An ignored input is on 5.  The count cannot ride 2: a doubled numerator
    would cancel against the denominator (``10/2048`` is ``5/1024``).
    Majority at n=12: 1,212 -> 138 chars; two against ten: 1,358 -> 466.
    """
    ignored = 0 in weights
    odd = iter(primes_through(8 * len(counts) + 16)[2 + ignored :])
    fractions = [
        f"{next(odd) * (2 - int(counts[c]))}/{format_integer(3**c)}"
        for c in range(len(counts) - 1, 0, -1)
    ]
    if counts[0] == "0":
        fractions.append("2/1")
    return fraction_template(
        [3**weight if weight else 5 for weight in weights], fractions
    )


def _diagram_layout(
    diagram: tuple[DecisionNode, ...], root: int, order: Sequence[int]
) -> TemplateLayout:
    """Emit three fractions a node, parents first.

    ``order`` is the input each level tests; the first takes the least prime.
    """
    inputs = input_primes(len(order))
    fractions, start, _ = _wired(diagram, root, inputs, inputs, 0)
    primes = dict(zip(order, inputs, strict=True))
    return fraction_template(
        [primes[i] for i in range(len(order))], fractions, root=str(start)
    )


def _wired(
    diagram: tuple[DecisionNode, ...],
    root: int,
    levels: list[int],
    inputs: list[int],
    taken: int,
) -> tuple[list[str], int, int]:
    """Return a diagram's fractions, its root's label and the labels now taken.

    ``levels`` holds the prime each depth tests; labels are the primes past
    ``inputs``, after the ``taken`` ones.
    """
    # Every created node is reachable: folding equal children retains their
    # common reference. The indices already put children before parents.
    nodes = range(len(diagram) - 1, 1, -1)
    marks = edge_marks(diagram, nodes)
    # Node ``v``'s marker is keyed ``-v``; terminals keep 2 and 3.
    met = [root]
    for node, (zero_marked, one_marked) in zip(nodes, marks, strict=True):
        _, zero, one = diagram[node]
        met += [zero, -node] if zero_marked else [zero]
        met += [one, -node] if one_marked else [one]
        met.append(node)
    keys = [key for key in dict.fromkeys(met) if key not in (0, 1)]
    end = taken + len(keys)
    label = dict(zip(keys, label_primes(inputs, end)[taken:], strict=True))
    label |= {0: 2, 1: 3}
    fractions: list[str] = []
    for node, (zero_marked, one_marked) in zip(nodes, marks, strict=True):
        depth, zero, one = diagram[node]
        marker = label.get(-node, 1)
        zero_label = label[zero] * marker if zero_marked else label[zero]
        one_label = label[one] * marker if one_marked else label[one]
        # Release the selected child on reflection; 1/counter reflects.
        fractions += [
            f"1/{zero_label}",
            f"{levels[depth]}/{one_label}",
            f"1/{label[node]}",
        ]
    return fractions, label[root], end


def _layout(table: str) -> TemplateLayout:
    """The shortest layout, the diagram on ties."""
    return min(_layouts(table), key=lambda layout: len(layout.source))


def refractran(truth_table: str, width: int | None = None) -> str:
    """Return a template whose final integer is odd exactly for answer one."""
    return wrap_fractions(_layout(truth_table), width).source


def _balanced(layout: TemplateLayout) -> TemplateLayout:
    tokens = layout.source.split()
    width = balanced_token_width(tokens, " ", minimum=max(map(len, tokens)))
    return wrap_fractions(layout, width)


def refractran_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    if request.balance:
        layouts = _layouts(request.table)
        return min(
            (*layouts, *map(_balanced, layouts)),
            key=lambda item: balance_score(item.source),
        )
    return wrap_fractions(_layout(request.table), request.width)
