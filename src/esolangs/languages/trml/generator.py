"""Trml templates: a term tree, a digit fold or row rules, followed by the bits.

The object text is a prefix tree of ``P(zero)(one)`` with the bits behind
it.  The root is leftmost, so it meets each bit first:
``P(a)(b)0:(a)`` and ``P(a)(b)1:(b)`` keep one child, and a constant
subtable is its digit, which eats a bit by ``0(b):0``.  ``Q``, ``R`` and
``S`` are nodes over the next two to four bits: a bit leaves the node over one
less.  A repeated subtree
may be named by one character, ``E;E:X;``, expanded once it is the root.
An ignored bit follows a ``D`` and goes by ``(a)D(b):(a)``, in a fold by
``D0:;D1:;``.

A table that folds the bits left to right through one two-bit operation
needs only that operation's rows, ``00:0;01:1;10:1;11:0;$`` for parity;
constants are such a fold behind their digit.  Through five inputs a rule
per minority-answer row races both.  Where two inputs interchange, the
answers by class count stand behind the bits and each set bit deletes its
weight of them (:func:`_counted`): majority at n=12 284 -> 68 chars.
A state machine walks the bits by one rule a move (:func:`_walk`): n=12
contains 01011 228 -> 90 chars.  Two numbers' bits come in step from two halves
that trade places: a < b 460 -> 111 chars.

Size:
    The tree has at most 2T-1 characters, and at most T/2-1 once every
    distinct four-row subtable is named: O(T).  n=4 parity: 25 chars,
    n=10 random 1847: 576 chars, n=10 majority: 64 chars.
"""

from collections.abc import Iterator
from itertools import chain
from string import ascii_lowercase
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.trml.descriptor import PAIR

_SLOT = InputSlot(1, PAIR)
#: Nodes over the next one to four bits, with 2 to 16 children.
_KINDS = "PQRS"
_SKIP = "(a)D(b):(a);"
#: A fold's ignored bit: no fold rule spans ``D``, so it goes by itself.
_DROP = "D0:;D1:;"
#: Characters that may name a subtree, all assigned in every supported
#: Python's Unicode tables.
_NAMES = [
    chr(code)
    for code in chain(
        range(0x21, 0x7F),
        range(0xAE, 0x250),
        range(0x4E00, 0x9FD0),
        range(0xAC00, 0xD7A4),
        range(0x20000, 0x2A6D7),
    )
    if chr(code) not in f"01D();:$@{_KINDS}"
]


def _bits(arity: int, kept: list[int]) -> list[TemplateToken]:
    """Return the slots, a ``D`` in front of each ignored one."""
    inside = set(kept)
    tokens: list[TemplateToken] = []
    for slot in range(arity):
        tokens += [_SLOT] if slot in inside else ["D", _SLOT]
    return tokens


def _fold(table: str, *, bare: bool) -> str | None:
    """Return the rules and start digit of the shortest left fold, if any.

    ``bare`` allows a fold that starts from the first bit itself.
    """
    # The last bit meets at most two states.
    if len({table[at : at + 2] for at in range(0, len(table), 2)}) not in (1, 2):
        return None
    arity = len(table).bit_length() - 1
    found = []
    for start in ["", "0", "1"] if bare else ["0", "1"]:
        for code in range(16):
            operation = f"{code:04b}"
            used = set()
            states = start or "01"
            for _ in range(arity if start else arity - 1):
                pairs = [state + bit for state in states for bit in "01"]
                used.update(pairs)
                states = "".join(operation[int(pair, 2)] for pair in pairs)
            if states == table:
                rules = (f"{pair}:{operation[int(pair, 2)]};" for pair in sorted(used))
                found.append(("".join(rules) or "0;") + "$" + start)
    return min(found, key=len) if found else None


def _counted(counted: SignedSum) -> TemplateLayout | None:
    """Delete one answer for each set bit of a class, or None.

    The object is the bits, ``M``, the answers by weighted sum and ``E``.
    A step takes the leftmost match, so the bit beside ``M`` goes first: a 0
    alone, a 1 with its weight in answers, a class above weight 1 behind its
    own letter.  Only then does ``M`` drop the answer after its first, and
    ``M(a)E`` leaves that one.  An ignored bit follows a ``D``, and a
    negative weight's answers go on its 0.
    """
    heavy = sorted(set(counted.weights) - {0, 1})
    marks = dict(zip(heavy, "FGHIJKLNOTUVWXYZ", strict=False))
    # A rule names each answer it drops with a letter.
    if len(marks) < len(heavy) or any(abs(w) > len(ascii_lowercase) for w in heavy):
        return None
    marks[1] = ""
    rules = "0;1;"
    for weight, mark in sorted(marks.items()):
        if weight in counted.weights:
            taken = "".join(f"({name})" for name in ascii_lowercase[: abs(weight)])
            keep, take = "01" if weight > 0 else "10"
            rules += f"{mark}{keep}M:M;{mark}{take}M{taken}:M;"
    if 0 in counted.weights:
        rules = "D(a):;" + rules
    tokens: list[TemplateToken] = [rules + "M(a)(b):M(a);M(a)E:(a);$"]
    for weight in counted.weights:
        tokens += ["D" if weight == 0 else marks[weight], _SLOT]
    return layout_fragments((*tokens, f"M{counted.outputs}E"), char="@")


type _Nodes = list[tuple[int, int]]


def _reduce(table: str) -> tuple[_Nodes, int, str]:
    """Return the distinct subtables, the root and the rules constants need.

    Nodes 0 and 1 are the digits.  A node is its pair of children at any
    depth, since a digit stands for a constant of every size.
    """
    nodes: _Nodes = [(0, 0), (1, 1)]
    ids = {pair: key for key, pair in enumerate(nodes)}
    folded = set()
    row = [int(bit) for bit in table]
    while len(row) > 1:
        above = []
        for pair in zip(row[::2], row[1::2], strict=True):
            if pair not in ids:
                ids[pair] = len(nodes)
                nodes.append(pair)
            above.append(ids[pair])
            if ids[pair] < 2:
                folded.add(ids[pair])
        row = above
    return nodes, row[0], "".join(f"{bit}(b):{bit};" for bit in sorted(folded))


def _kind_rules(top: int) -> str:
    """Declare the nodes over ``top`` bits down to one; a bit keeps a half.

    The half kept is a node over one bit less.
    """
    text = ""
    for bits in range(top, 0, -1):
        children = [f"({chr(ord('a') + i)})" for i in range(1 << bits)]
        node = _KINDS[bits - 1] + "".join(children)
        half = len(children) // 2
        below = _KINDS[bits - 2] if bits > 1 else ""
        text += node + ";"
        for bit, kept in enumerate((children[:half], children[half:])):
            text += f"{node}{bit}:{below}{''.join(kept)};"
    return text


def _below(nodes: _Nodes, key: int, bits: int) -> list[int]:
    """Return the ``2**bits`` subtrees left after ``bits`` bits."""
    row = [key]
    for _ in range(bits):
        row = [child for above in row for child in nodes[above]]
    return row


class _Layout(NamedTuple):
    """Each node's length and bits, given the named subtrees."""

    length: list[int]
    bits: list[int]


def _lay_out(nodes: _Nodes, named: set[int], top: int) -> _Layout:
    """Give each node the bits, at most ``top``, that write it shortest."""
    length, kinds = [1, 1], [0, 0]
    for key in range(2, len(nodes)):
        best, bits = min(
            (
                1 + sum(1 if at in named else length[at] for at in row),
                bits,
            )
            for bits in range(1, top + 1)
            for row in [_below(nodes, key, bits)]
        )
        length.append(best)
        kinds.append(bits)
    return _Layout(length, kinds)


def _uses(
    nodes: _Nodes, root: int, layout: _Layout, named: set[int] | None
) -> tuple[list[int], set[int]]:
    """Count each node's occurrences and return the subtrees worth naming.

    A subtree is worth a name when its references save more than its two
    statements; ``named`` fixes the names instead.
    """
    uses = [0] * len(nodes)
    uses[root] = 1
    chosen = set()
    for key in range(len(nodes) - 1, 1, -1):
        if not uses[key]:
            continue
        length = layout.length[key]
        if uses[key] * (length - 1) > length + 5 if named is None else key in named:
            chosen.add(key)
        for child in _below(nodes, key, layout.bits[key]):
            uses[child] += 1 if key in chosen else uses[key]
    return uses, chosen


def _name_repeats(nodes: _Nodes, root: int, top: int) -> set[int]:
    """Name each subtree whose references save more than its two statements.

    Lengths need the names below and counts the names above, so the passes
    repeat from all named; the caller races the result.
    """
    named = set(range(2, len(nodes)))
    for _ in range(4):
        _, chosen = _uses(nodes, root, _lay_out(nodes, named, top), None)
        if chosen == named:
            break
        named = chosen
    return set(sorted(named)[: len(_NAMES)])


def _tree(table: str) -> str:
    """Return the tree's statements and object text, shortest naming first.

    Naming every distinct four-row subtable and nothing above bounds the
    size at T/2 plus a constant; naming none wins the smallest tables.  Wider
    nodes drop most of the node characters for rules of a fixed length.
    """
    nodes, root, constants = _reduce(table)
    low: set[int] = set()
    for _ in range(2):
        low |= {
            key
            for key, pair in enumerate(nodes)
            if key > 1
            and key != root
            and all(child < 2 or child in low for child in pair)
        }
    best = None
    for top in range(1, len(_KINDS) + 1):
        for choice in (set[int](), low, _name_repeats(nodes, root, top)):
            layout = _lay_out(nodes, choice, top)
            uses, named = _uses(nodes, root, layout, choice)
            widest = max(
                bits for bits, use in zip(layout.bits, uses, strict=True) if use
            )
            length = layout.length
            size = length[root] + sum(length[key] + 5 for key in named)
            size += len(_kind_rules(widest))
            if best is None or size < best[0]:
                best = size, widest, layout, uses, named
    assert best is not None
    _, widest, layout, uses, named = best
    names = dict(zip(sorted(named), _NAMES, strict=False))
    text = ["0", "1"]
    statements = []
    for key in range(2, len(nodes)):
        if not uses[key]:
            text.append("")
            continue
        bits = layout.bits[key]
        row = _below(nodes, key, bits)
        node = "".join(names.get(child) or text[child] for child in row)
        text.append(_KINDS[bits - 1] + node)
        if key in names:
            statements.append(f"{names[key]};{names[key]}:{text[key]};")
    rules = _kind_rules(widest) + constants
    return f"0;1;{rules}{''.join(statements)}${text[root]}"


#: Through this many inputs, rules for the minority answer's rows race the
#: tree: they win every table through n = 4 and lose five-input parity.
_ROW_RULES_TO = 5


def _row_rules(table: str, arity: int) -> Iterator[TemplateToken]:
    """``row:answer`` rules for the minority answer, then a default.

    Rules list the essential bits; an ignored slot is a metavariable, so the
    rule count follows the projected table.  Every rule spans all n slots,
    so the one-digit answer matches none; the leftmost tie falls to
    declaration order, which puts the default last.
    """
    used = essential_inputs(table, arity)
    projected = read_at(table, used, arity)
    minority = "1" if 2 * projected.count("1") <= len(projected) else "0"
    default = "10"[minority == "1"]
    variables = [f"({chr(ord('a') + slot)})" for slot in range(arity)]

    def pattern(row: int) -> str:
        bits = dict(zip(used, f"{row:0{len(used)}b}", strict=True))
        return "".join(bits.get(slot, variables[slot]) for slot in range(arity))

    rules = "".join(
        f"{pattern(row)}:{minority};"
        for row, bit in enumerate(projected)
        if bit == minority
    )
    yield f"0;1;{rules}{''.join(variables)}:{default};$"
    for _ in range(arity):
        yield InputSlot(1, PAIR)


def _walk(
    table: str, arity: int, *, back: bool = False, halves: bool = False
) -> TemplateLayout | None:
    """One ``state bit:next`` rule a move and one answer rule a state, or None.

    The state stands before the bits, or after them for the machine that reads
    the last first.  One 0 state and one 1 state are named their answer and
    need no rule for it, ahead of the bits.
    Longest-run parity, n=12: 464 -> 286 chars.

    With ``halves``, the bits stand as two halves, an ``x`` behind each, and a move
    leaves a ``/`` that trades them.  The answers wait for an ``x``.
    """
    order = list(range(arity))[::-1] if back else list(range(arity))
    if halves:
        _, order, *_ = named_orders(order)
    if (found := machine(read_at(table, order, arity))) is None:
        return None
    states = range(len(found.answers))
    names: dict[int, str] = {}
    # Behind the bits, a digit state would match two bits.
    for digit in "" if back else "01":
        state = next((s for s in states if found.answers[s] == (digit == "1")), None)
        if state is not None:
            names[state] = digit
    spare = (name for name in _NAMES if not halves or name not in "/x")
    for state in states:
        names[state] = names.get(state) or next(spare)
    rules = ""
    for state in states:
        for bit, half in enumerate(found.moves):
            if (to := half[state]) is not None:
                pair = f"{bit}{names[state]}" if back else f"{names[state]}{bit}"
                rules += f"{pair}:{names[to]}{'/' * halves};"
        answer = found.answers[state]
        if names[state] not in "01" and answer is not None:
            rules += f"{names[state]}{'x' * halves}:{int(answer)};"
    slots: list[TemplateToken] = [_SLOT] * arity
    if halves:
        rules += "x;0(a);1(a);/(a)(b):(b)(a);x:;"
        slots = [*[_SLOT] * (arity // 2), "x"] * 2
    start = names[found.start]
    parts: list[TemplateToken] = (
        [rules + "$", *slots, start] if back else [rules + "$" + start, *slots]
    )
    return layout_fragments(parts, char="@")


def trml(truth_table: str) -> TemplateLayout:
    """Return the shortest of the fold, the tree, the row rules and the walks."""
    arity = _validate_truth_table(truth_table)
    kept = list(essential_inputs(truth_table, arity)) or list(range(arity))
    table = read_at(truth_table, kept, arity)
    layouts = []
    skip = _SKIP if len(kept) < arity else ""
    # Leftmost first, a fold meets ``D`` only beside its state, so a bare
    # deletion drops each ignored bit, leading ones before the first fold.
    if (fold := _fold(table, bare=True)) is not None:
        head = (_DROP if skip else "") + fold
        layouts.append(layout_fragments((head, *_bits(arity, kept)), char="@"))
    if len(set(table)) == 2:
        walks = (_walk(truth_table, arity, back=back) for back in (False, True))
        layouts += filter(None, walks)
        if arity % 2 == 0:
            layouts += filter(None, [_walk(truth_table, arity, halves=True)])
    summed = signed_sums(WeightedLookup(*input_weights(truth_table, arity)))
    layouts += filter(None, map(_counted, summed))
    if len(set(table)) == 2:
        head = skip + _tree(table)
        layouts.append(layout_fragments((head, *_bits(arity, kept)), char="@"))
        if 2 <= arity <= _ROW_RULES_TO:
            layouts.append(layout_fragments(_row_rules(truth_table, arity), char="@"))
    return min(layouts, key=lambda layout: len(layout.source))


def trml_request(request: GenerationRequest) -> TemplateLayout:
    """Render the requested Boolean table."""
    return trml(request.table)
