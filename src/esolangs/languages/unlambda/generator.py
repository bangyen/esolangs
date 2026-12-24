"""Unlambda Boolean program generator: a decision tree of promises.

A node, ``` `@`d`k``s``?0i`dZ``?1i`dO ```, reads, takes both ``?`` flags at
once (the zero half's read would replace the character tested), and returns
``s`` over its halves' ``d`` promises; ``?c`` gives ``i`` on a match, else
``v``.  A repeated subtree ``X`` is bound once, ``` `N`dX ```; a half that is
``X`` is ``i`` first under ``s``, so ``X`` is forced, and reads, once.
A node over constants ``0`` and ``1`` above the last level races ``|`` and a
promise that reads the rest, then prints the captured character: one chain
at 6 chars a read against two at 4 (n=8 x1 79 -> 67 chars).
Subtrees are named by :class:`~esolangs.generation.helpers.SubtreeDiagram`;
each node binds the one within ``_REACH`` levels that shortens it most, if
any does, and a bound node's subtree sees only its own share. From
eleven inputs, a bound promise covers at most T/n rows, keeping the
workspace linear in T.

A flat list races in (:func:`_pair_list`): ``K^j`` of a
selector applied to one element per row pair, one char per row.
An ignored input is read past for four chars, so the list indexes only
the essential inputs.  A table symmetric in them races a counted list
(:func:`_counted_list`): each read is ``k`` or ``i`` applied to the rest, so
the ones drop that many of its ``n + 1`` outputs by count.  Inputs the table
cannot tell apart otherwise share a weight, each read repeated that often by
a numeral over the outputs by a count a class ([ablations.class_weights]).  A
negative weight's read drops on a 0.  Where the leading inputs leave only two
tables, ``c`` escapes a first list with the ``k`` or ``i`` a second drops by.
A rest that splits again takes another.
A table that few states answer (:mod:`esolangs.generation.machine`) races one
step repeated by a numeral (:func:`_walk`): two adjacent ones at n=12
3,043 -> 158 chars.  Two numbers' bits are taken in step (:func:`_paired_walk`):
a < b 1,056 -> 272 chars.

Size:
    At most T+35n-2 from n=3, the list's length; a counted list over m
    essential inputs is 22m+10 and 4 an ignored input.
    n=10 random 1847: 1,372 chars, n=12 random 1847: 4,514 chars.
    n=11 majority: 252 chars.
    Root constants use 4n+2 chars and 14n+2 machine steps; nested leaves
    retain their absorbing value.

Decisions:
    Inline halves read twice a level (arguments evaluate first); ``?1``
    tested after the zero half fired both; a ``λ``-bound ``X`` forces on supply.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import cache
from itertools import groupby

from esolangs.generation.helpers import (
    SubtreeDiagram,
    _validate_truth_table,
)
from esolangs.generation.machine import Machine, machine, paired, ranked
from esolangs.generation.projection import (
    SplitLookup,
    WeightedLookup,
    chained_lookups,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: ``@`` reads a character and applies its argument -- the promise of everything
#: after the read -- to ``i``, or to ``v`` at end of input.
_READ = "`@`d"
#: A shared node: read, then return a function of the share that ``k``
#: keeps from the read's flag.
_OPEN = _READ + "`k"
#: ``s`` hands the share to both selected halves, the unselected one ``v``.
_SPLIT = "``s"
#: A half that is the share: ``i``, placed first so the other half's ``v``
#: result forces it.
_BOUND = "i"
#: A skip's half that is the share, which nothing else would force.
_FORCE_BOUND = "``si`kv"
#: How many levels below a node a bound subtree may sit; bounds the candidates
#: per node (2**4) so the build visits O(T) nodes.
_REACH = 4
#: A last-level node over leaves ``0`` and ``1`` is the input itself: ``|``
#: hands ``.c`` for the character read; ``s i (k v)`` prints it and keeps ``v``.
_ECHO = "`|``si`kv"
#: ``e -> e v``: run the printer ``e``, leaving ``v`` to absorb what follows.
_PRINT = "``si`kv"
#: Over ``1`` and ``0`` it is the complement: on a ``0`` read print ``1`` and
#: exit (safe, the read is the last), else print ``0``.
_NOT = "``s``?0i``s.1e.0"
#: Above the last level ``|`` hands ``.c`` to ``s (k (d D)) i``: forcing the
#: promise reads the rest (``D`` is that many ``@ d k`` reads, then ``_ECHO``'s
#: printer), and the printer is applied to ``.c``, the character read here.
_ECHO_AFTER = "`|``s`k`d{}``si`kvi"
_READ_ON = "`@`d`k"
#: One ``?`` test and one promise wrapper.
_TEST = "``?{}i"
_PROMISE = "`d"
#: Read one bit character and return ``k`` on ``'0'`` or `` `ki `` on ``'1'``,
#: as short as any reader of seven leaves.
_READ_SEL = "`@`d``c``s`?0c?1k"


#: ``f -> f . f``.
_TWICE = "``s``s`kski"
#: Read one bit character and return ``k`` on ``'1'`` or ``i`` on ``'0'``; the
#: shortest of every reader with at most seven leaves after its ``@``.
_READ_K = "``@i```c`?1`sc`skk"
#: Read and ignore one character, returning the value of what follows.
_READ_PAST = "``@i"
#: ``s -> s``, after reading and ignoring one character.
_PASS = "``s``s`k@`kii"
#: ``e -> `kv (.0 (e (`?1 s) (`?0 i e) (s P e)))``, P printing 1 and exiting on
#: any argument: else ``.0`` prints 0 and ``kv`` absorbs every later element.
#: Both ``?`` tests settle while the selector is built, on the last bit.
_PAIR_SELECT = "``s`k`kv``s`k.0``s``s``si`k`?1s`?0i`s``s`ke.1"
#: The answer to rows 0 and 1 of a pair, as the element that gives it.
_PAIR_ELEMENT = {"00": "k", "01": "i", "10": "c", "11": "s"}


def _pair_list(
    rows: str, n: int, essential: Sequence[int], first: str = _READ_K
) -> str:
    """Apply ``K^j`` of a pair selector to one element per row pair.

    j is the row with its last input dropped, doubled at each earlier bit:
    ``j -> 2j + b`` is ``f -> f . f . K^b``.  ``K x y = x``, so each element
    peels one K until the selector meets element j.  Every element runs:
    O(T) steps.  ``rows`` indexes the ``essential`` inputs; every other one
    is read past, a trailing one in front of the first element.  ``first``
    reads the first input.
    """
    gaps = [b - a - 1 for a, b in zip([-1, *essential], [*essential, n], strict=True)]
    index = ""
    for rank, gap in enumerate(gaps[:-2]):
        step = _READ_PAST * gap + (_READ_K if rank else first)
        index = f"``s`k`{_TWICE}{index}{step}" if index else step
    select = _READ_PAST * (gaps[-2] + 1) + _PAIR_SELECT
    elements = [_PAIR_ELEMENT[rows[r : r + 2]] for r in range(0, len(rows), 2)]
    return (
        "`" * len(elements)
        + (f"`{index}" if index else "")
        + select
        + _READ_PAST * gaps[-1]
        + "".join(elements)
    )


def _numerals(limit: int) -> list[str]:
    """Return the shortest ``f -> f . f . ...`` for each count to ``limit``.

    ``S (S (K S) K)`` composes one more ``f``; ``S (K a) b`` multiplies.
    Counts ascend: a weight can be a quarter of the table.
    """
    forms = ["", "i"] + [""] * (limit - 1)
    for count in range(1, limit + 1):
        if count > 1:
            successor = "``s``s`ksk" + forms[count - 1]
            product = forms[count]
            forms[count] = min(filter(None, (successor, product)), key=len)
        for low in range(2, min(count, limit // count) + 1):
            product = "``s`k" + forms[low] + forms[count]
            known = forms[low * count]
            if not known or len(product) <= len(known):
                forms[low * count] = product
    return forms


def _counted_list(outputs: str, weights: Sequence[int]) -> str:
    """Apply ``K^count`` of a printer to the outputs by count.

    Each weighted read is ``k`` on a 1 and ``i`` on a 0, repeated its weight
    over and applied to the rest, so every one drops that many elements and
    the printer meets ``outputs`` at the sum; ``v`` absorbs the elements after
    it.
    """
    return _dropping(outputs, _readers(weights))


def _dropping(outputs: str, readers: Sequence[str]) -> str:
    """Return :func:`_counted_list` from its reads, ``""`` an ignored one."""
    reads = "".join("`" + read if read else _READ_PAST for read in readers)
    elements = "".join("." + bit for bit in outputs)
    return "`" * len(outputs) + reads + _PRINT + elements


def _readers(weights: Sequence[int]) -> list[str]:
    """Return a read that is ``K`` its weight over where the input counts."""
    numerals = _numerals(max(map(abs, weights)))

    def weighed(weight: int) -> str:
        # A negative weight drops at a 0.
        read = _READ_K.replace("?1", "?0") if weight < 0 else _READ_K
        return read if abs(weight) == 1 else "`" + numerals[abs(weight)] + read

    return [weighed(weight) if weight else "" for weight in weights]


#: ``x -> READ (g x) (h x)``, before ``g`` and ``h``: read a bit and choose.
_CHOOSE = "``s``s``s`k@`k" + _READ_SEL.removeprefix("`@")
#: Up to this many states each drops all the entries but its own.
_WHOLE = 3


def _walk(found: Machine, n: int, kept: Sequence[int]) -> str:
    """Repeat one step over ``found``'s states, one input in ``kept`` each.

    ``s -> READ (s a_0 a_1 ..) (s c_0 c_1 ..)``: the state ``s`` selects among
    the states that follow each on a 0 and on a 1, and the bit read selects
    between the two.  State j drops j entries.  Up to three states it drops
    the rest too; past them ``c`` leaves the rest behind, 11% shorter at five
    and 31% at ten.  An ignored input before the walk or after it is read past
    where it comes up; between runs a level reads and keeps the state, and the
    step is bound once.
    """
    width = len(found.answers)
    moves, answers, start = ranked(found, lambda j: len(_state(width, j)))
    step = _step(width, moves)
    lead, late = kept[0], n - 1 - kept[-1]
    flags = [i in kept for i in range(lead, n - late)]
    runs = [(on, len(list(run))) for on, run in groupby(flags)]
    numerals = _numerals(max(count for on, count in runs if on))
    # The chain maps the step to the walk, the first run innermost.
    chain = numerals[runs[0][1]]
    for on, count in runs[1:]:
        if on:
            chain = "``s``s`ks``s`kk" + numerals[count] + chain
        else:
            chain = ("``s`k`s`k" + _PASS) * count + chain
    walk = f"``{chain}{step}{_READ_PAST * lead}{_state(width, start)}"
    return _answered(walk, answers, _READ_PAST * late)


def _paired_walk(found: Machine, n: int) -> str:
    """Walk the halves of ``n`` even inputs in step, ``found`` taking a bit of each.

    ``f -> READ (s -> P_0 (f s)) (s -> P_1 (f s))`` repeated on ``i``: ``P_a`` is
    the step of a second bit read beside an ``a``, and the first bit's runs
    innermost.
    """
    width = len(found.answers)
    moves, answers, start = ranked(found, lambda j: len(_state(width, j)))
    body = _CHOOSE + "".join(
        "`s`k" + _step(width, half) for half in (moves[:2], moves[2:])
    )
    numeral = _numerals(n // 2)[n // 2]
    return _answered(f"```{numeral}{body}i{_state(width, start)}", answers)


def _state(width: int, j: int) -> str:
    """Return state ``j`` of ``width``, which selects an entry (:func:`_walk`)."""
    if width > _WHOLE:
        return "``s`kk" * (j - 1) + "k" if j else "i"
    rest = width - 1 - j
    return "`k" * j + ("``s`kk" * (rest - 1) + "k" if rest else "i")


def _step(width: int, moves: Sequence[Sequence[int]]) -> str:
    """Return the step that reads a bit and takes a state to the next."""
    step = _CHOOSE
    for half in moves:
        step += "``s`kc`s`k" * (width > _WHOLE) + "``s" * width + "i"
        step += "".join("`k" + _state(width, j) for j in half)
    return step


def _answered(walk: str, answers: Sequence[bool], late: str = "") -> str:
    """Apply the state that ``walk`` leaves to the answers."""
    width = len(answers)
    entries = late + "".join(f".{int(answer)}" for answer in answers)
    if width > _WHOLE:
        return "`" * width + f"`{walk}{_PRINT}{entries}"
    return "`" + "`" * width + walk + entries + "v"


def _chosen(outputs: str, readers: list[str], *, clear: bool) -> str:
    """Read the leading inputs and return ``k`` where their bit counts, else ``i``.

    ``c`` applied to ``x -> K^sum x e_0 e_1 ..``: the continuation meets the
    entry and leaves the rest behind.  ``clear`` counts a 0.
    """
    composed = readers.pop()
    for read in reversed(readers):
        composed = f"``s`k{read}{composed}" if read else _READ_PAST + composed
    entries = "".join("`k" + "ik"[(bit == "1") != clear] for bit in outputs)
    return "`c" + "``s" * len(outputs) + composed + entries


def _split_lists(splits: Sequence[SplitLookup]) -> list[str]:
    """Drop the last list's entries by the leading inputs' bit, then the rest.

    :func:`~esolangs.generation.projection.chained_lookups`' indexes.
    """
    lead = 0
    held: list[str] = []
    for first, state, _ in splits:
        start, lead = lead, max(i for i, w in enumerate(first.weights) if w) + 1
        readers = held + _readers(first.weights[start:lead])
        chosen = _chosen(first.table, readers, clear=state < 0)
        numeral = _numerals(abs(state))[abs(state)]
        weighed = chosen if abs(state) == 1 else "`" + numeral + chosen
        held = [weighed]
    weights, outputs = splits[-1].second
    routes = [_dropping(outputs, [weighed, *_readers(weights[lead:])])]
    later = [i - lead + 1 for i in range(lead, len(weights)) if weights[i]]
    if len(outputs) == 2 << len(later) and state == 1 << len(later):
        # A row index: two rows an element.
        total = len(weights) - lead + 1
        routes.append(_pair_list(outputs, total, [0, *later], chosen))
    return routes


def _pair_tree(diagram: SubtreeDiagram, n: int) -> str:
    """Build a pure SKI pair tree of ``.0``/``.1`` leaves fed by ``n`` selectors.

    A constant subtree takes the selectors it skips before it prints, so
    every input is read first.
    """
    halves = diagram.halves

    @cache
    def build(key: int, below: int) -> str:
        if key < 2:
            return "`k" * below + f".{key}"
        zero, one = halves[key]
        if zero == one:
            return "`k" + build(zero, below - 1)
        return "``s``si`k" + build(zero, below - 1) + "`k" + build(one, below - 1)

    return "`" * (n + 1) + build(diagram.root, n) + _READ_SEL * n + "v"


def _leaf(n: int, level: int, bit: str) -> str:
    # Each delayed read applies the result to its input flag. The
    # printed leaf returns v, absorbing those applications and its caller's.
    return _READ * (n - level) + f"`.{bit}v"


def unlambda(truth_table: str) -> str:
    """Return an Unlambda program: ``n`` ``0``/``1`` characters in, the answer out."""
    n = _validate_truth_table(truth_table)
    diagram = SubtreeDiagram(truth_table)
    halves, level_of, reaches = diagram.halves, diagram.level, diagram.reaches
    # At most n continuation copies of a share may be live at once.
    share_depth = (n - 1).bit_length() if n >= 11 else 0

    # Each candidate is built as text and the shortest kept, so the length
    # chosen by is the program.  A half is copied into every enclosing node:
    # O(T * n) characters, no slower than a cost model plus writer to n=18.
    @cache
    def tree(level: int, key: int, share: int | None) -> str:
        if key < 2:
            return _leaf(n, level, str(key))
        # A share the subtree never reaches is dropped, so it never splits the cache.
        if share is not None and not reaches(key, share):
            share = None
        return min((node(key, share), *bound(key)), key=len)

    @cache
    def node(key: int, share: int | None) -> str:
        zero, one = halves[key]
        level = level_of[key] + 1
        if level == n and zero + one == 1:
            return _OPEN + (_ECHO if zero == 0 else _NOT)
        if (zero, one) == (0, 1):
            echo = _OPEN + _ECHO_AFTER.format(_READ_ON * (n - level))
            return min(echo, _split(level, zero, one, share), key=len)
        return _split(level, zero, one, share)

    def _split(level: int, zero: int, one: int, share: int | None) -> str:
        if zero == one:
            # Halves agree: read, then run the one half.
            return _OPEN + (_FORCE_BOUND if zero == share else tree(level, zero, share))
        order = [("1", one), ("0", zero)] if one == share else [("0", zero), ("1", one)]
        return (
            _OPEN
            + _SPLIT
            + "".join(
                _TEST.format(digit)
                + (_BOUND if half == share else _PROMISE + tree(level, half, share))
                for digit, half in order
            )
        )

    @cache
    def bound(key: int) -> list[str]:
        """Return the shortest ``` `N`dX ``` over the ``X`` worth binding, if any."""
        candidates = (
            "`" + node(key, name) + _PROMISE + tree(level_of[name], name, None)
            for name in diagram.repeated_near(key, _REACH)
            if level_of[name] >= share_depth
        )
        # Race kept: against the first candidate only it saves 33-34% on majority
        # (n=8,10), 14-20% on threshold-3, 8-15% on a 3-block pool, 2% on random.
        return sorted(candidates, key=len)[:1]  # stable: the first shortest

    root = diagram.root
    if root < 2:
        # Each read forces the next promise; the final flag applies the printer.
        return _READ * n + f".{root}"
    # The root is applied to a share either way: ``v`` when nothing is bound.
    best = min(("`" + node(root, None) + "v", *bound(root)), key=len)
    # Pure SKI pair tree beats bound promises on dense tables
    # ([ablations.pair_tree]); the list costs one char a row ([ablations.pair_list]).
    used = essential_inputs(truth_table, n)
    rows = read_at(truth_table, used, n)
    routes = [best, _pair_tree(diagram, n), _pair_list(rows, n, used)]
    projected = input_weights(truth_table, n)
    # A lone essential input is its own count.
    counted = projected if len(used) == 1 else counted_lookup(projected)
    # An output costs three characters.
    if counted and 3 * len(counted.table) < min(map(len, routes)):
        routes.append(_counted_list(counted.table, counted.weights))
    for signed in signed_lookups(projected):
        if 3 * len(signed.table) < min(map(len, routes)):
            routes.append(_counted_list(signed.table, signed.weights))
    for chain in chained_lookups(projected, _entries_length):
        routes += _split_lists(chain)
    if found := machine(rows):
        routes.append(_walk(found, n, used))
    if n % 2 == 0 and (pairs := paired(truth_table, n)):
        routes.append(_paired_walk(pairs, n))
    return min(routes, key=len)


def _entries_length(lookup: WeightedLookup) -> int:
    """Price an index by its entries; one a row pairs them."""
    kept = sum(map(bool, lookup.weights))
    return len(lookup.table) * (2 if len(lookup.table) == 1 << kept else 3)


def unlambda_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return unlambda(request.table)
