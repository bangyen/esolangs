"""FRACTRAN Boolean programs race a reduced decision diagram and packed exponents.

From eight essential inputs the packed exponents are several words a fraction
([ablations.chunked_words_20261220]).  A table symmetric in its essential
inputs puts them all on the prime 3, whose exponent is then their count, and
spends a fraction a count.

Size:
    Worst-case Theta(T) text; n=10 parity: 98 chars,
    n=10 random 1847: 1,491 chars. Constants at n=8 take 71/75 chars.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import islice

from esolangs.factor_primes import prime_segments
from esolangs.generation.decision import reduced_diagram
from esolangs.generation.fraction_templates import fraction_template, wrap_fractions
from esolangs.generation.helpers import (
    _validate_truth_table,
)
from esolangs.generation.lookup import constant_output, symmetric_outputs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import TemplateLayout
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import balance_score
from esolangs.languages.fractran.interpreter.index import SMALL_BASE
from esolangs.languages.fractran.packed import bank_count, chunked, packed


@dataclass(frozen=True)
class _Leaf:
    """A leaf of the diagram: the answer, and the level it stops reading at."""

    answer: str
    depth: int


@dataclass(frozen=True)
class _Node:
    """An internal node: the input it reads, and its children's indices."""

    depth: int
    zero: int
    one: int


def _primes(count: int) -> list[int]:
    """Return the first ``count`` primes, 2 first."""
    stream = (prime for *_, segment in prime_segments(count + 2) for prime in segment)
    return list(islice(stream, count))


def _tree(truth_table: str, n: int) -> list[_Leaf | _Node]:
    """Return the decision diagram, post-order, root last."""
    diagram, root = reduced_diagram(truth_table, n)
    seen: dict[int, int] = {}
    nodes: list[_Leaf | _Node] = []

    def walk(key: int) -> int:
        if key not in seen:
            if key < 2:
                nodes.append(_Leaf(str(key), n))
            else:
                entry = diagram[key]
                zero, one = walk(entry.zero), walk(entry.one)
                nodes.append(_Node(entry.level, zero, one))
            seen[key] = len(nodes) - 1
        return seen[key]

    # First-encounter postorder keeps native state-prime assignment stable.
    walk(root)
    return nodes


def _nodes(
    nodes: list[_Leaf | _Node], states: list[int], inputs: list[int]
) -> list[str]:
    """Return two fractions per node; leaf edges carry the answer directly."""
    fractions: list[str] = []
    for index, entry in enumerate(nodes):
        if isinstance(entry, _Leaf):
            continue
        # The one-child first: the zero-child is the else, by priority.
        # A large guard is spelled as its primes, which the index factors.
        one, zero = entry.one, entry.zero
        state, bit = states[index], inputs[entry.depth]
        product = state * bit
        guard = product if product <= SMALL_BASE else f"{state}*{bit}"
        fractions.append(f"{states[one]}/{guard}")
        fractions.append(f"{states[zero]}/{state}")
    return fractions


def _unread(nodes: list[_Leaf | _Node], n: int) -> set[int]:
    """Return the inputs some path never reads: each needs a clear.

    A path skips the depths an edge jumps over, and a leaf skips every depth
    from its own down.
    """
    unread = set(range(nodes[-1].depth))
    for entry in nodes:
        if isinstance(entry, _Leaf):
            unread.update(range(entry.depth, n))
        else:
            for child in (entry.zero, entry.one):
                unread.update(range(entry.depth + 1, nodes[child].depth))
    return unread


def _plain(truth_table: str, n: int, *, small_root: bool = False) -> TemplateLayout:
    """Return the table as a decision diagram: every level read.

    Only ``2`` is reserved, so the inputs and states take the smallest primes
    there are, and a run is a step a level and a clear for
    each input a path left unread.
    """
    nodes = _tree(truth_table, n)
    primes = _primes(1 + n + sum(isinstance(entry, _Node) for entry in nodes))
    inputs = primes[1 : 1 + n]
    state_primes = iter(primes[1 + n :])
    # Leaf edges remove one command on every nonconstant run; see
    # [ablations.leaf_inline]. Only internal nodes need state primes.
    states = [
        1 + int(entry.answer) if isinstance(entry, _Leaf) else next(state_primes)
        for entry in nodes
    ]
    if small_root:
        first = next(i for i, entry in enumerate(nodes) if isinstance(entry, _Node))
        states[first], states[-1] = states[-1], states[first]
    fractions = _nodes(nodes, states, inputs)
    unread = _unread(nodes, n)
    fractions += [f"1/{p}" for depth, p in enumerate(inputs) if depth in unread]
    return fraction_template(inputs, fractions, root=str(states[-1]))


def _widest(program: str) -> int:
    """Return the longest token's length."""
    return max(map(len, program.split()))


def fractran(truth_table: str, width: int | None = None) -> str:
    """Return a template halting at 1 or 2 for the selected truth-table bit."""
    return _layout(truth_table, width).source


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (digit_value := constant_output(truth_table)) is not None:
        bit = int(digit_value)
        inputs = _primes(n + bit)[bit:]
        layout = fraction_template(
            inputs, [f"1/{prime}" for prime in inputs], root="2" if bit else ""
        )
        return wrap_fractions(layout, width)
    layout = _plain(truth_table, n)
    if width is not None and (floor := _widest(layout.source)) > width:
        narrow = _plain(truth_table, n, small_root=True)
        if _widest(narrow.source) < floor:
            layout = narrow
    if n >= 5:
        essential = len(essential_inputs(truth_table, n))
        if essential >= 8:
            primes = _primes(bank_count(essential) + essential + 4)[3:]
            lookup = chunked(truth_table, n, primes)
        else:
            lookup = packed(truth_table, n, _primes(n + 2)[3:])
        if len(lookup.source) < len(layout.source) and (
            width is None
            or _widest(lookup.source) <= max(width, _widest(layout.source))
        ):
            layout = lookup
    used = essential_inputs(truth_table, n)
    counts = symmetric_outputs(read_at(truth_table, used, n), len(used))
    if counts is not None and len(used) > 1:
        counted = _counted(counts, used, n)
        if len(counted.source) < len(layout.source) and (
            width is None
            or _widest(counted.source) <= max(width, _widest(layout.source))
        ):
            layout = counted
    return wrap_fractions(layout, width)


def _counted(counts: str, used: list[int], n: int) -> TemplateLayout:
    """Return the template whose essential inputs share the prime 3.

    The exponent of 3 is their count of ones.  From the top count down to
    the first that answers unlike zero ones, a fraction takes exactly its
    count's power of 3 and sets or clears the 2; ``1/3`` then drains the
    lower counts, whose answer the start holds.  The top run of equal
    answers may instead take one fraction that leaves a marker, which two
    more pass back and forth to drain the 3s before any lower count's
    fraction sees them.  An ignored input is on 5.
    Majority at n=12: 1,057 -> 75 chars.
    """
    low = counts[0]
    kept = len(counts) - len(counts.lstrip(low))
    turn = {"0": "2/", "1": "1/2*"}[low]

    def power(c: int) -> str:
        return "3" if c == 1 else f"3^{c}"

    def exact(top: int) -> list[str]:
        return [
            ("1/" if counts[c] == low else turn) + power(c)
            for c in range(top, kept - 1, -1)
        ]

    drain = ["1/3"] * (kept > 1)
    ignored = ["1/5"] * (len(used) < n)
    mark, other = (7, 11) if ignored else (5, 7)
    run = len(counts) - len(counts.rstrip(counts[-1]))
    last = len(counts) - run
    close = f"1/{mark}" if counts[-1] == low else f"{turn}{mark}"
    marked = [
        f"{other}/{3 * mark}",
        f"{mark}/{other}",
        f"{mark}/{power(last)}",
        *exact(last - 1),
        *drain,
        close,
    ]
    fractions = min(
        exact(len(counts) - 1) + drain, marked, key=lambda f: sum(map(len, f)) + len(f)
    )
    inputs = [3 if i in used else 5 for i in range(n)]
    return fraction_template(
        inputs, fractions + ignored, root="2" if low == "1" else ""
    )


def fractran_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table, request.width)


def _balanced(layout: TemplateLayout) -> TemplateLayout:
    tokens = layout.source.split()
    width = balanced_token_width(tokens, " ", minimum=max(map(len, tokens)))
    return wrap_fractions(layout, width)


def fractran_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Compare the supported fraction layouts at their squarest token widths."""
    layout = request.template_source()
    best = _balanced(layout)
    if len(request.table) < 32 or constant_output(request.table) is not None:
        return best

    # A width request can change the root spelling or exclude a wider packed
    # header. At five inputs their best sides can differ by three columns.
    narrow = _layout(request.table, 1)
    floor = _widest(layout.source)
    candidates = [best, _balanced(narrow)]
    if _widest(narrow.source) < floor:
        candidates.append(_balanced(_layout(request.table, floor - 1)))
    return min(candidates, key=lambda candidate: balance_score(candidate.source))
