"""Underload Boolean generator: drop lists or a list tree; narrow, a promise tree.

Drop list.  One four-character slot per input holds ``(~~)`` for 0 or
``(~!)`` for 1.  Over the essential inputs, each selector is swapped up,
doubled by ``:*`` once per place and appended, so the row index ``r``
becomes ``r`` copies of ``~!`` among no-op ``~~``.  The table's entries are
pushed last-first, a repeat as ``:``, under a dummy ``()``; running them
with the drops appended removes ``r`` entries from under the dummy, and
``!S`` prints entry ``r``.  ``0110`` (exclusive or) on inputs 1, 0 runs as

    (~!)(~~)~:**((0)(1):(0)())~*^!S

and prints 1.

Counted list.  A table symmetric in its essential inputs appends their selectors
undoubled, so the drops count the ones, and the entries are its ``n + 1`` outputs by
count.  Inputs the table cannot tell apart otherwise share a weight, their selectors
repeated that often, over the outputs by a count a class
([ablations.class_weights]).  A negative weight's selector is turned over
first.  Where the leading inputs leave only two tables, a first list's entry
is a drop for a second list over the later ones.
A rest that splits again takes another.
Threshold-2 on four inputs is the selectors and

    ~*~*~*((1)::(0):())~*^!S

Coded entries ([ablations.coded_entries]).  From three essential inputs an
entry may instead hold a program of at most three commands; between
``_PREPARE`` and ``_UNPACK`` it leaves four answers on the stack.  The
last two inputs become drops among those, the rest drops among the entries.

List tree ([ablations.list_tree]).  A decision tree on the same pair: a node
``(B)~(!A)~()~^!^`` runs ``A`` or ``B`` by the selector on top; a leaf pushes
its bit and ends the run, so the drop before a leaf child goes.

State walk (:mod:`.walk`).  A table that a machine of at most 127 states
answers, reading the inputs from the last, races one step's string repeated an
input ([ablations.state_machine]).  Two numbers' bits come in step from two
lists: a < b at n=12 372 -> 247 chars.

Every default-width table, constants included, embeds the list pair: one
pair a mode, never a table's (docs/limitations.md "Parameterized
generators").  A constant pushes and drops its selectors, then prints; at
widths under 5 each fill drops an empty push or merges it into a dummy.

Promise tree (widths under 5).  Each input builds its selector from
``()(~)``, its one-character fill ``!`` or ``*``, and ``(!)*``, after the
inert prefix ``()!``; the decision tree is pushed as one string and run with
``^``, and ``S`` prints the bit it leaves.  A node ``(A)~(B)~^^`` tucks its
halves under the input block on top, and the input keeps one and runs it.
A leaf pushes its bit, ``(0)`` or ``(1)``. Named AND/OR and threshold-2
tails, their duals and complements retain unused selectors beneath the
answer.  At default width the tree's five-character pair ``(!^:)``/``(~!^)``
was 64% shorter on AND/OR at ten inputs but changed the pair by table, so
it was dropped (2026-12-22).

A repeated subtree ``X`` is pushed once as ``(X)`` at a node above its copies
and *carried*: kept on top, with the next input block right below it.  A
carrying node opens with ``~`` to put that input back on top, and its selector
leaves ``X`` on top again for the half it runs, so only one half ever needs it
and nothing is duplicated. A copy of ``X`` is ``^``; other halves drop it,
except the named terminal tails that retain it beneath the answer.

Size:
    Coded entries are at most 5T/4+n^2+2n+56 chars, the worst case from
    n=6.  Tree carries are priced before terminal drops are erased; halves
    are copied into enclosing nodes, O(T * n) construction work.
    A counted list over n essential inputs is 7n+10 chars and 2 a change of
    output by count.
    n=10 parity: 100 chars, n=10 and: 82 chars, n=10 random 1847:
    1,138 chars.
    Constants push/drop each selector: 5n+4 chars, 2n+2 commands;
    written workspace 16n+bl(5n+4) bits.

Decisions:
    A cost model plus writer was no faster than building text to n=18.
"""

import re
from collections.abc import Sequence
from functools import cache

from esolangs.generation.helpers import (
    SubtreeDiagram,
    _validate_truth_table,
    constant_span_test,
    copy_chain,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    SplitLookup,
    WeightedLookup,
    chained_lookups,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    reflected_table,
    signed_lookups,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import TokenWrapper
from esolangs.languages.underload.walk import paired, walked

# A zero duplicates the returned bit, giving both selectors five characters.
_BIT_PAIR = ("!", "*")
#: Drop-list selectors: under a dummy top, ``~!`` drops the entry beneath it
#: and ``~~`` keeps it.
LIST_PAIR = ("(~~)", "(~!)")

#: ``_CODES[v]`` run between these leaves the four bits of ``v`` on the stack,
#: the first on top.
_PREPARE = "(()^(0):~):!:(1)()^a:(0)a"
_UNPACK = "~**:*^"
_CODES = (
    *("::", "**", ":", "!*", "~!~", "*:", "~", "~:*"),
    *("~!", ":*", "*", "", "!", "~:", "!:*", "!:"),
)

#: How many levels below a node a carried subtree may sit; bounds the
#: candidates per node (``repeated_near``) so the build visits O(T) nodes.
_REACH = 4
#: Inert prefix that marks the narrow (``short``) layouts.
_PREFIX = "()!"


_WRAPPER = TokenWrapper(r"\(\)!|\([01]\)|.")


def _terminal_family(table: str, n: int) -> bool:
    """Recognize AND/OR, threshold-2, their duals and output complements."""
    ones = table.count("1")
    minority = min(ones, len(table) - ones)
    if minority == 1:
        return table.find("1" if ones == 1 else "0") in (0, len(table) - 1)
    if minority != n + 1:
        return False
    bit = "1" if ones <= len(table) // 2 else "0"
    positions = [i for i, value in enumerate(table) if value == bit]
    return all(i.bit_count() <= 1 for i in positions) or all(
        i.bit_count() >= n - 1 for i in positions
    )


def _shared(truth_table: str) -> str:
    """Return the tree over the reduced diagram, carrying repeated subtrees.

    Subtrees are named by :class:`~esolangs.generation.helpers.SubtreeDiagram`.  A
    node whose halves agree is ``!`` and the half, a leaf pushes its bit and
    one ``S`` after the tree prints it, and each node carries the one
    subtree within :data:`_REACH` levels with the lowest pre-cleanup price.
    """
    n = _validate_truth_table(truth_table)
    # Bill elided drops while pricing carries, preserving the original tree.
    # The coupled runs bound peak stack growth by one answer byte.
    drop = "\ue000" if _terminal_family(truth_table, n) else "!"
    diagram = SubtreeDiagram(reflected_table(truth_table, n))
    halves, level_of, reaches = diagram.halves, diagram.level, diagram.reaches

    # Candidates are priced before terminal drops are erased. A half is
    # copied into every enclosing node: O(T * n) characters, no slower than
    # a cost model plus writer to n=18.
    @cache
    def tree(level: int, key: int, carry: int | None) -> str:
        if carry is not None and key == carry:
            return "^"
        if carry is not None and not reaches(key, carry):
            return (drop if key < 2 else "!") + tree(level, key, None)
        if key < 2:
            return drop * (n - level) + f"({key})"
        if carry is None:
            return min((node(level, key, None), *carried(level, key)), key=len)
        return node(level, key, carry)

    def node(level: int, key: int, carry: int | None) -> str:
        zero, one = halves[key]
        opening = "" if carry is None else "~"
        if zero == one:
            return opening + (drop if zero < 2 else "!") + tree(level + 1, zero, carry)
        closing = ")~^^"
        zero_text, one_text = tree(level + 1, zero, carry), tree(level + 1, one, carry)
        return opening + "(" + zero_text + ")~(" + one_text + closing

    @cache
    def carried(level: int, key: int) -> list[str]:
        """Return the shortest ``(X)`` push and carry over the ``X`` worth it."""
        candidates = (
            "(" + tree(level_of[name], name, None) + ")" + tree(level, key, name)
            for name in diagram.repeated_near(key, _REACH)
        )
        # Race kept: it saves 47-60% on majority (n=8,10), 41-49% on
        # threshold-3, 11% on random tables.
        return sorted(candidates, key=len)[:1]  # stable: the first shortest

    body = tree(0, diagram.root, None).replace("\ue000", "")
    return "(" + body + ")^S"


#: From a selector, the string that drops an entry where its bit is 0: ``()``
#: joined to the top dummy on 1, ``!!`` on 0, run, and a new dummy pushed.
_DROP_CLEAR = "((!!)())~*(*^())*"


def _drop_list(truth_table: str, n: int, build: WeightedLookup | None = None) -> str:
    """Return the body after the selectors: drop ``r`` entries, print the top.

    Selector ``i`` sits ``n - 1 - i`` strings deep.  Over the essential
    inputs, read at their place ``p`` in the projected index, each is
    swapped up, doubled by ``:*`` per place and appended, so the drop
    string has one ``~!`` per unit of the row index; an ignored selector is
    dropped.  The entries are pushed last-first, a repeat as ``:``, then a
    dummy ``()``; running them with the drops appended leaves entry ``r``
    under the dummy, and ``!S`` prints it.

    Given a ``build`` whose weights a table's interchangeable inputs share,
    each selector is repeated its weight over instead (``copy_chain``) and
    the entries are the outputs by a count a class; on a table symmetric in
    its essential inputs every weight is 1.  A negative weight's selector is
    turned over first (:data:`_DROP_CLEAR`).
    """
    weights, table = build or input_weights(truth_table, n)
    place = {i: weight for i, weight in enumerate(weights) if weight}
    steps, started = [], False
    for i in reversed(range(n)):
        if i not in place:
            steps.append("~!" if started else "!")
        else:
            copies = _weighed(place[i])
            steps.append(f"~{copies}*" if started else copies)
        started |= i in place
    return "".join(steps) + _entries(table, "01") + "~*^!S"


def _weighed(weight: int) -> str:
    """Repeat the selector on top its weight over, turned over if negative."""
    return _DROP_CLEAR * (weight < 0) + copy_chain(abs(weight), "*")


def _entries(table: str, texts: Sequence[str]) -> str:
    """Return the string pushing the entries last-first, then the dummy."""
    entries, previous = [], ""
    for bit in reversed(table):
        entries.append(":" if bit == previous else f"({texts[int(bit)]})")
        previous = bit
    return "(" + "".join(entries) + "())"


def _split_list(splits: Sequence[SplitLookup]) -> str:
    """Drop to an entry by the leading inputs, itself a drop for a second list.

    The later inputs' drops ``D``, on top, become ``!(D)`` and the second
    list's code; each leading selector goes in front, so running the first
    list with that string leaves its entry under ``D``.  With a list between
    the two, its entry goes in front of the string it runs
    (:func:`~esolangs.generation.projection.chained_lookups`).
    """
    leads = [
        max(i for i, weight in enumerate(split.first.weights) if weight) + 1
        for split in splits
    ]
    steps, started = [], False
    for weight in reversed(splits[-1].second.weights[leads[-1] :]):
        if weight:
            steps.append(f"~{_weighed(weight)}*" if started else _weighed(weight))
            started = True
        else:
            steps.append("~!" if started else "!")
    texts, joined, end = ("0", "1"), "*", "~*^!S"
    for split, start, lead in reversed(
        list(zip(splits, [0, *leads], leads, strict=False))
    ):
        entries = _entries(split.second.table, texts)
        found = f"~{_weighed(abs(split.state))}{joined}{entries}{end}"
        steps.append(f"a(!)~*({found})*")
        steps += [
            f"~{_weighed(weight)}~*" if weight else "~!"
            for weight in reversed(split.first.weights[start:lead])
        ]
        # An entry holds a drop where the bit counts.
        texts = ("", "~!") if split.state > 0 else ("~!", "")
        joined, end = "~*", "~*^"
    return "".join(steps) + _entries(splits[0].first.table, texts) + end


def _coded_list(truth_table: str, n: int) -> str:
    """Return :func:`_drop_list` with a code for four rows an entry.

    Needs three essential inputs.  The last two become drops on the four
    answers; the rest become drops on the entries, put in front of the code
    that runs the entry between ``_PREPARE`` and ``_UNPACK``.
    """
    kept = essential_inputs(truth_table, n)
    table = read_at(truth_table, kept, n)
    place = {i: len(kept) - 1 - k for k, i in enumerate(kept)}
    steps = "!" * (n - 1 - kept[-1])
    for i in reversed(range(kept[-1])):
        if i not in place:
            steps += "~!"
        elif place[i] == 1:
            steps += f"~:**(!({_PREPARE})~*^{_UNPACK}())~*"
        else:
            steps += "~" + ":*" * (place[i] - 2) + "~*"
    entries, previous = [], None
    for at in reversed(range(0, len(table), 4)):
        code = _CODES[int(table[at : at + 4], 2)]
        entries.append(":" if code == previous else f"({code})")
        previous = code
    return steps + "(" + "".join(entries) + "())~*^!S"


def _list_tree(truth_table: str, n: int) -> str:
    """Return a decision tree on the list pair, run as ``(tree)^S``.

    A node ``(B)~(!A)~()~^!^`` with the input's ``(~~)``/``(~!)`` on top runs
    ``A`` or ``B`` (notes/uniform-pairs/node_search.py: the shortest node on
    this pair).  A leaf pushes its bit and ends the run, so ``S`` prints it
    over any selectors left beneath: a leaf child skips the drop, and equal
    halves around a leaf skip the node.
    """
    reflected = reflected_table(truth_table, n)
    constant = constant_span_test(reflected)

    def tree(lo: int, hi: int) -> str:
        if constant(lo, hi):
            return f"({reflected[lo]})"
        mid = (lo + hi) // 2
        zero, one = tree(lo, mid), tree(mid, hi)
        leaf = len(zero) == 3
        if zero == one:
            return zero if leaf else "!" + zero
        return f"({one})~({'' if leaf else '!'}{zero})~()~^!^"

    return f"({tree(0, len(reflected))})^S"


def underload(truth_table: str, width: int | None = None) -> str:
    """Return a promise tree; narrow selectors defer execution to their node."""
    return _layout(truth_table, width).source


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    """One selector pair a mode: the lists' at default width, ``!``/``*`` narrow.

    The pair never depends on the table (docs/limitations.md "Parameterized
    generators"), so the promise tree, whose selectors differ, runs only on
    the narrow pair.
    """
    n = _validate_truth_table(truth_table)
    if width is not None and width < 5:
        if (bit := constant_output(truth_table)) is not None:
            # Each fill drops an empty push or merges it into a dummy, which
            # absorbs any line break the wrapper puts inside the empties.
            fills = ("()", InputSlot(1, _BIT_PAIR)) * n
            layout = layout_fragments((_PREFIX, "()", *fills, f"!({bit})S"))
            return _WRAPPER.wrap_template(layout, width)
        # The node runs the chosen selector; neither fill needs padding.
        selectors = ("()(~)", InputSlot(1, _BIT_PAIR), "(!)*") * n
        layout = layout_fragments((_PREFIX, *selectors, _shared(truth_table)))
        return _WRAPPER.wrap_template(layout, width)
    slots = (InputSlot(len(LIST_PAIR[0]), LIST_PAIR),) * n
    if (bit := constant_output(truth_table)) is not None:
        layout = layout_fragments((*slots, "!" * n + f"({bit})S"))
    else:
        # The tree before the coded list: on a size tie it runs fewer steps
        # (n=6 NOR: 126 chars both, 81 against 135 steps).
        bodies = [_drop_list(truth_table, n), _list_tree(truth_table, n)]
        kept = essential_inputs(truth_table, n)
        if len(kept) >= 3:
            bodies.append(_coded_list(truth_table, n))
        if (counted := counted_lookup(input_weights(truth_table, n))) is not None:
            # First: on a size tie it drops at most n entries, not 2^n - 1.
            bodies.insert(0, _drop_list(truth_table, n, counted))
        bodies += [
            _drop_list(truth_table, n, signed)
            for signed in signed_lookups(input_weights(truth_table, n))
        ]
        bodies += [
            _split_list(chain)
            for chain in chained_lookups(
                input_weights(truth_table, n),
                lambda lookup: len(_drop_list(truth_table, n, lookup)),
            )
        ]
        if walk := walked(read_at(truth_table, kept, n), n, kept):
            bodies.append(walk)
        if n % 2 == 0 and (walk := paired(truth_table, n)):
            bodies.append(walk)
        layout = min(
            (layout_fragments((*slots, body)) for body in bodies),
            key=lambda candidate: len(candidate.source),
        )
    return layout if width is None else _WRAPPER.wrap_template(layout, width)


def underload_setters(template: str, n: int) -> tuple[tuple[str, str], ...]:
    """Return the mode's selector pair, the narrow one marked by its prefix."""
    pair = _BIT_PAIR if template.replace("\n", "").startswith(_PREFIX) else LIST_PAIR
    return (pair,) * n


def _underload_layout_tokens(template: str) -> list[str]:
    """Ignore layout LF while retaining whole output literals as atoms."""
    return re.findall(r"\${3,4}|\([01]\)|[^\n]", template)


def _same_layout(template: str, plain: str, _layout: object) -> bool:
    """Compare layout tokens while preserving the output literals."""
    return _underload_layout_tokens(template) == _underload_layout_tokens(plain)


def underload_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table, request.width)


def underload_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Balance the default selector layout at its whole-token fit."""
    return _WRAPPER.fit_template(request.template_source(), minimum=5)
