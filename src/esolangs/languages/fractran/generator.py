"""FRACTRAN Boolean programs: a reduced decision diagram, a sum or packed exponents.

An input is the exponent of a prime, and a node of the diagram two fractions.
Where few weighted sums of the inputs decide the table, they add up on the
prime 3, and a fraction a run of equal answers tests the sum
(:func:`_counted`; majority at n=12: 57 chars).  From five inputs the answers
may be exponents, several words a fraction, and the row the exponent of 5 that
picks one (:mod:`~esolangs.languages.fractran.packed`; random at n=12: 2,871
chars), its bit read a fraction per chunk bit or by a fixed halving loop,
whichever is shorter.  Or one word of 16 answers a fraction goes straight
onto 3, the high inputs counting its group on 7, and the halving loop reads it
(:func:`~esolangs.languages.fractran.packed.direct`; random 1847 at n=8: 353
chars for 506).

Size:
    Worst-case Theta(T) text; n=10 parity: 120 chars,
    n=10 random 1847: 996 chars. Constants at n=8 take 35/37 chars.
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
from esolangs.generation.projection import (
    read_at,
    readings,
    signed_sum,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import TemplateLayout
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import balance_score
from esolangs.languages.fractran.interpreter.index import SMALL_BASE
from esolangs.languages.fractran.packed import direct, packed, power

# The packed route's halving decoder, raced against the per-bit one; see
# [ablations.halving_decoder_20261227].
_HALVING = True
# The direct route, one word a fraction onto 3, raced after the packed ones; its
# group count on 7 and its power slots; see [ablations.direct_word_20261228].
_DIRECT = True
_GROUP = True
_POWERS = True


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


def _diagram(truth_table: str, n: int, *, small_root: bool = False) -> TemplateLayout:
    """Return the table as a decision diagram: level k reads input k.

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
        # A constant has no node, only its leaf.
        first = next((i for i, e in enumerate(nodes) if isinstance(e, _Node)), -1)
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
    layout = _diagram(truth_table, n)
    if width is not None and (floor := _widest(layout.source)) > width:
        narrow = _diagram(truth_table, n, small_root=True)
        if _widest(narrow.source) < floor:
            layout = narrow
    others = [
        build(truth_table, used, n)
        for used in readings(truth_table, n)
        for build in (_summed, _addressed, _halved, _direct)
        # Below seven inputs the direct route's ~10^5 steps a row buy little.
        if build is not _direct or len(used) >= 7
    ]
    for other in others:
        if (
            other is not None
            and len(other.source) < len(layout.source)
            and (
                width is None
                or _widest(other.source) <= max(width, _widest(layout.source))
            )
        ):
            layout = other
    return wrap_fractions(layout, width)


def _addressed(truth_table: str, used: list[int], n: int) -> TemplateLayout | None:
    """Return the table packed into exponents, from five inputs it reads."""
    if len(used) < 5:
        return None
    return packed(truth_table, used, n, _primes(2 * n + 2)[3:])


def _halved(truth_table: str, used: list[int], n: int) -> TemplateLayout | None:
    """Return the packed table read by the halving decoder, raced after the other."""
    if not _HALVING or len(used) < 5:
        return None
    return packed(truth_table, used, n, _primes(2 * n + 10)[3:], halved=True)


def _direct(truth_table: str, used: list[int], n: int) -> TemplateLayout | None:
    """Return the table a word a fraction, the word picked straight onto 3."""
    if not _DIRECT or len(used) < 5:
        return None
    return direct(
        truth_table,
        used,
        n,
        _primes(2 * n + 12)[3:],
        group=_GROUP,
        limit=SMALL_BASE * _POWERS,
    )


def _summed(truth_table: str, used: list[int], n: int) -> TemplateLayout | None:
    """Return the table counted by a weighted sum of its inputs, where one serves."""
    if (signed := signed_sum(read_at(truth_table, used, n), len(used))) is None:
        return None
    weight = dict(zip(used, signed.weights, strict=True))
    return _counted(tuple(weight.get(i, 0) for i in range(n)), signed.outputs)


def _counted(weights: tuple[int, ...], counts: str) -> TemplateLayout:
    """Return the template whose weighted inputs are counted on the prime 3.

    An input of weight 1 is on 3; another weight has a prime of its own, which
    a first fraction trades for its 3s, or a negative one for as many of those
    the start holds, so ``counts`` begins at the least sum.  From the top count
    down to the first that answers unlike the least, a fraction a run of equal
    answers takes the 3s of the run's least count and sets or clears the 2.  The
    rest of the count then falls among the least counts, whose answer the start
    holds and ``1/3`` drains; a longer run is cut.  Drains of ``n + 1`` counts or
    more take powers of ``n + 1`` 3s, so a run stays under ``2n`` steps a power.
    """
    offset = -sum(weight for weight in weights if weight < 0)
    low = counts[0]
    kept = len(counts) - len(counts.lstrip(low))
    turn = {"0": "2/", "1": "1/2*"}[low]
    heavy = sorted({weight for weight in weights if weight not in (0, 1)}, key=abs)
    ignored, *own = _primes(len(heavy) + 3)[2:]
    base = {0: ignored, 1: 3, **dict(zip(heavy, own, strict=True))}
    fractions = [
        f"{power(3, weight)}/{base[weight]}"
        if weight > 0
        else f"1/{power(3, -weight)}*{base[weight]}"
        for weight in heavy
    ]
    top = len(counts) - 1
    while top >= kept:
        # A copy of the counts below each run was x9.1 the work for x4 the table.
        least = top - kept + 1
        unlike = "10"[int(counts[top])]
        least = max(least, counts.rfind(unlike, least, top) + 1)
        fractions.append(("1/" if counts[top] == low else turn) + power(3, least))
        top = least - 1
    strides = [1] * (kept > 1)
    while strides and strides[-1] * (len(weights) + 1) <= kept - 1:
        strides.append(strides[-1] * (len(weights) + 1))
    fractions += [f"1/{power(3, stride)}" for stride in reversed(strides)]
    fractions += [f"1/{ignored}"] * (0 in weights)
    root = ["2"] * (low == "1") + [power(3, offset)] * (offset > 0)
    return fraction_template([base[w] for w in weights], fractions, root="*".join(root))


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
    # A width request can change the root spelling or exclude a layout with a
    # wider token: XOR's best sides are 11 columns and 10.
    narrow = _layout(request.table, 1)
    floor = _widest(layout.source)
    candidates = [best, _balanced(narrow)]
    if _widest(narrow.source) < floor:
        candidates.append(_balanced(_layout(request.table, floor - 1)))
    return min(candidates, key=lambda candidate: balance_score(candidate.source))
