"""FRACTRAN Boolean programs race a reduced decision diagram and packed exponents.

The diagram tests the inputs in the best of up to four orders (:func:`_plain`;
n=12 parity of a & b: 2,938 -> 443 chars).
From eight essential inputs the packed exponents are several words a fraction
([ablations.chunked_words_20261220]).  A table symmetric in its essential
inputs puts them all on the prime 3, whose exponent is then their count, and
spends a fraction a run of equal answers.  Any other table is counted by the
signed sum of its inputs where few sums decide it, as in a comparison.
Where the leading inputs leave only two tables, one program finds which and a
second reads that bit first (:func:`_split`).  A table a small state machine
answers races one set of fractions that moves the state
(:func:`~esolangs.languages.fractran.walk.walked`; two adjacent ones at n=12:
452 -> 298 chars).

Size:
    Worst-case Theta(T) text; n=10 parity: 98 chars,
    n=10 random 1847: 1,491 chars. Constants at n=8 take 71/75 chars.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import lru_cache
from itertools import islice, product, starmap
from math import prod

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.factor_primes import prime_segments
from esolangs.generation.decision import folding_orders, reduced_diagram
from esolangs.generation.fraction_templates import fraction_template, wrap_fractions
from esolangs.generation.helpers import (
    _validate_truth_table,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import STATES, machines
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sum,
    split_tables,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import TemplateLayout
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import balance_score
from esolangs.languages.fractran.interpreter.index import SMALL_BASE
from esolangs.languages.fractran.packed import bank_count, chunked, packed
from esolangs.languages.fractran.walk import walked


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
    """Return the shortest diagram over the input orders worth testing.

    A node tests its input's prime, whichever it is, so any order serves.
    """
    return min(
        (
            _diagram(read_at(truth_table, order, n), order, small_root=small_root)
            for order in folding_orders(truth_table)
        ),
        key=lambda layout: len(layout.source),
    )


def _diagram(
    truth_table: str, order: Sequence[int], *, small_root: bool
) -> TemplateLayout:
    """Return the table as a decision diagram: level k reads input ``order[k]``.

    Only ``2`` is reserved, so the inputs and states take the smallest primes
    there are, and a run is a step a level and a clear for
    each input a path left unread.
    """
    n = len(order)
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
    factors = [prime for _, prime in sorted(zip(order, inputs, strict=True))]
    return fraction_template(factors, fractions, root=str(states[-1]))


def _factors(base: int) -> list[int]:
    """Return ``base``'s primes with multiplicity."""
    found: list[int] = []
    divisor = 2
    while divisor * divisor <= base:
        while not base % divisor:
            found.append(divisor)
            base //= divisor
        divisor += 1
    return [*found, base] if base > 1 else found


def _terms(layout: TemplateLayout) -> tuple[list[str], list[int], list[str]]:
    """Return the start's constant factors, its inputs' bases and the fractions."""
    start, *fractions = layout.source.split()
    factors = start.split("*")
    slot = TEMPLATE_CHAR
    root = [factor for factor in factors if slot not in factor]
    bases = [int(factor.split("^")[0]) for factor in factors if slot in factor]
    return root, bases, fractions


def _split(first: TemplateLayout, second: TemplateLayout) -> TemplateLayout:
    """Run ``first``, then ``second`` on its answer and its own inputs.

    ``second``'s fractions follow, so none fires until ``first`` has halted.
    ``first`` moves to primes ``second`` leaves unused.  Its answer and a flag
    become ``second``'s first input; the flag keeps ``second``'s 2 out of that
    fraction.
    """
    root, bases, fractions = _terms(first)
    later_root, later_bases, later = _terms(second)

    def named(tokens: list[str]) -> set[int]:
        return {
            prime
            for token in tokens
            for factor in token.replace("/", "*").split("*")
            for prime in _factors(int(factor.split("^")[0]))
        }

    mine = named([*root, *map(str, bases), *fractions])
    theirs = named([*later_root, *map(str, later_bases), *later])
    spare = [p for p in _primes(len(mine) + len(theirs) + 1) if p not in theirs]
    renamed = dict(zip(sorted(mine | {2}), spare, strict=False))
    flag = spare[len(renamed)]

    def move(product: str) -> str:
        moved = []
        for factor in product.split("*"):
            base, caret, exponent = factor.partition("^")
            value = prod(renamed[p] for p in _factors(int(base)))
            moved.append(f"{value}{caret}{exponent}")
        return "*".join(moved)

    return fraction_template(
        [*(int(move(str(base))) for base in bases), *later_bases[1:]],
        [
            *("/".join(map(move, fraction.split("/"))) for fraction in fractions),
            f"{later_bases[0]}/{renamed[2] * flag}",
            f"1/{flag}",
            *later,
        ],
        root="*".join([*map(move, root), *later_root, str(flag)]),
    )


def _split_layouts(truth_table: str, n: int) -> Iterator[TemplateLayout]:
    """Yield a bit looked up first and read by a second lookup, where it serves.

    From four inputs: at three it saves 6 chars over all 256 tables and adds
    24 steps.
    """
    for _, bits, rest in split_tables(truth_table, n) if n > 3 else ():
        # Raced joined: a piece's shortest layout may name more primes.
        yield from starmap(_split, product(_pieces(bits), _pieces(rest)))


# A piece may split again, so shorter pieces come up many times.
@lru_cache(maxsize=256)
def _pieces(truth_table: str) -> tuple[TemplateLayout, ...]:
    """Return a split table's layouts as :func:`_layout`, by count and by bank."""
    n = _validate_truth_table(truth_table)
    found = [_layout(truth_table, None), *_count_layouts(truth_table, n)]
    if n >= 5:
        found.append(_bank(truth_table, n))
    return tuple(found)


def _bank(truth_table: str, n: int) -> TemplateLayout:
    """Return the table packed into exponents, by banks from eight inputs."""
    essential = len(essential_inputs(truth_table, n))
    if essential >= 8:
        return chunked(
            truth_table, n, _primes(bank_count(essential) + essential + 4)[3:]
        )
    return packed(truth_table, n, _primes(n + 2)[3:])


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
        lookup = _bank(truth_table, n)
        if len(lookup.source) < len(layout.source) and (
            width is None
            or _widest(lookup.source) <= max(width, _widest(layout.source))
        ):
            layout = lookup
    for counted in (
        *_count_layouts(truth_table, n),
        *_split_layouts(truth_table, n),
        *_walk_layouts(truth_table, n, len(layout.source) // _STATE_CHARS),
    ):
        if len(counted.source) < len(layout.source) and (
            width is None
            or _widest(counted.source) <= max(width, _widest(layout.source))
        ):
            layout = counted
    return wrap_fractions(layout, width)


#: What a walk spends a state, more or less: a machine past the length to beat
#: over this is not looked for, which takes seconds on a random table.
_STATE_CHARS = 16


def _walk_layouts(
    truth_table: str, n: int, states: int = STATES
) -> Iterator[TemplateLayout]:
    """Yield the state-machine walks, from four inputs."""
    if n < 4:
        return
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    for order, found in machines(table, len(used), min(states, STATES)):
        primes = _primes(3 + 2 * n + len(found.answers))[3:]
        yield walked(found, [used[i] for i in order], n, primes)


def _count_layouts(truth_table: str, n: int) -> Iterator[TemplateLayout]:
    """Yield the table's counts by class, then by signed sum from either end."""
    if (classes := counted_lookup(input_weights(truth_table, n))) is not None:
        yield _counted(*classes)
    used = essential_inputs(truth_table, n)
    if (signed := signed_sum(read_at(truth_table, used, n), len(used))) is None:
        return
    weight = dict(zip(used, signed.weights, strict=True))
    weights = tuple(weight.get(i, 0) for i in range(n))
    yield _counted(weights, signed.outputs)
    yield _counted(tuple(-w for w in weights), signed.outputs[::-1])


def _counted(weights: tuple[int, ...], counts: str) -> TemplateLayout:
    """Return the template whose essential inputs are counted on the prime 3.

    The exponent of 3 is their count of ones, or the weighted count where
    they interchange only within classes (:func:`_class_primes`).  From the
    top count down to the first that answers unlike the least, a fraction a
    run of equal answers takes the 3s of the run's least count and sets or
    clears the 2.  The rest of the count then falls among the least counts,
    whose answer the start holds and ``1/3`` drains; a longer run is cut.
    The top run may instead take one fraction that leaves a marker, which
    two more pass back and forth to drain the 3s before any lower count's
    fraction sees them.  Drains of ``n + 1`` counts or more take powers of
    ``n + 1`` 3s, so a run stays under ``2n`` steps a power.  A negative
    weight takes its 3s from as many as the start holds, so ``counts`` begins
    at the least sum.
    Majority at n=12: 1,057 -> 57 chars; two classes of six: 809 -> 66;
    a < b: 2,840 -> 149.
    """
    offset = -sum(weight for weight in weights if weight < 0)
    low = counts[0]
    kept = len(counts) - len(counts.lstrip(low))
    turn = {"0": "2/", "1": "1/2*"}[low]
    bases, loads, spare = _class_primes(weights)

    def power(c: int) -> str:
        return "3" if c == 1 else f"3^{c}"

    def strides(most: int) -> list[int]:
        """The 3s a drain of up to ``most`` takes at once, largest first."""
        found = [1] * (most > 0)
        while found and found[0] * (len(weights) + 1) <= most:
            found.insert(0, found[0] * (len(weights) + 1))
        return found

    def answers(top: int) -> list[str]:
        """A fraction a run of equal answers, cut where it is over ``kept`` long."""
        found = []
        while top >= kept:
            # A copy of the counts below each run was x9.1 the work for x4 the table.
            least = top - kept + 1
            unlike = "10"[int(counts[top])]
            least = max(least, counts.rfind(unlike, least, top) + 1)
            found.append(("1/" if counts[top] == low else turn) + power(least))
            top = least - 1
        return found

    drain = [f"1/{power(stride)}" for stride in strides(kept - 1)]
    ignored = [f"1/{spare[0]}"] * (0 in weights)
    mark, other = spare[1:] if ignored else spare[:2]
    run = len(counts) - len(counts.rstrip(counts[-1]))
    last = len(counts) - run
    close = f"1/{mark}" if counts[-1] == low else f"{turn}{mark}"
    marked = [
        *(
            f"{other}/{3 * mark}" if stride == 1 else f"{other}/{mark}*{power(stride)}"
            for stride in strides(run - 1) or [1]
        ),
        f"{mark}/{other}",
        f"{mark}/{power(last)}",
        *answers(last - 1),
        *drain,
        close,
    ]
    fractions = min(
        answers(len(counts) - 1) + drain,
        marked,
        key=lambda f: sum(map(len, f)) + len(f),
    )
    root = ["2"] * (low == "1") + [power(offset)] * (offset > 0)
    return fraction_template(bases, [*loads, *fractions, *ignored], root="*".join(root))


def _class_primes(
    weights: tuple[int, ...],
) -> tuple[list[int], list[str], tuple[int, int, int]]:
    """Each input's base, the fractions loading classes onto 3, three free primes.

    A class of weight w is on ``3**w`` where that is a base the interpreter
    indexes and shorter, else on a prime p of its own under ``3^w/p``, or
    ``1/3^w*p`` for a weight of -w.  An ignored input is on the first free prime.
    """
    heavy = sorted({weight for weight in weights if weight not in (0, 1)}, key=abs)
    primes = iter(_primes(len(heavy) + 5)[2:])
    base, loads, prime = {1: 3}, [], next(primes)
    for weight in heavy:
        if weight < 0:
            taken = 3**-weight * prime if weight > -6 else SMALL_BASE + 1
            small = str(taken) if taken <= SMALL_BASE else f"3^{-weight}*{prime}"
            base[weight] = prime
            loads.append(f"1/{small}")
            prime = next(primes)
            continue
        load = f"3^{weight}/{prime}"
        extra = len(str(3**weight)) - len(str(prime)) if weight < 6 else 0
        if weight < 6 and weights.count(weight) * extra <= len(load):
            base[weight] = 3**weight
        else:
            base[weight] = prime
            loads.append(load)
            prime = next(primes)
    base[0] = prime
    return [base[w] for w in weights], loads, (prime, next(primes), next(primes))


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
