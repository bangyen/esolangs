"""Trml templates: row rules, a term tree or a state walk, followed by the bits.

The row rules name each row that answers 1, and a default the rest.

The tree's object text is a prefix tree of ``P(zero)(one)`` with the bits behind
it.  The root is leftmost, so it meets each bit first: ``P(a)(b)0:(a)`` and
``P(a)(b)1:(b)`` keep one child, and a constant subtable is its digit, which
eats a bit by ``0(b):0``.  A repeated subtree is named by one character,
``E;E:X;``, expanded once it is the root.  An ignored bit follows a ``D`` and
goes by ``(a)D(b):(a)``.  Nodes over two or three bits above as many levels of
``P`` race those: ``Q(a)(b)(c)(d)0:P(a)(b)`` keeps a half, and the subtables of
four or eight rows have names (n=14 random 1847: 5,748 -> 4,596 chars for the
third bit).

A state machine walks the bits by one rule a move (:func:`_walk`): n=12
contains 01011 254 -> 98 chars (2026-12-26).

A first rule may reorder the bits once (:func:`_reordered`): ``Z`` stands
leftmost in the object, so ``Z(t)(a)(b)...:(t)(b)(a)...`` fires before the
tree and hands it the bits in one of a fixed list of orders (:func:`_orders`),
each raced against the program in the given order.  n=12 greater: 504 -> 152
chars, read a/b interleaved (2026-12-27).

Size:
    O(T): the tree names every repeated subtable.  n=4 parity: 34 chars,
    n=10 random 1847: 576 chars, n=10 majority: 96 chars.
"""

from collections import Counter
from itertools import batched, chain
from string import ascii_lowercase

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import read_at, readings
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.trml.descriptor import PAIR

_SLOT = InputSlot(1, PAIR)
#: Nodes over one bit and more.
_KINDS = "PQR"
#: Characters that may name a subtree or a state, all assigned in every
#: supported Python's Unicode tables.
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


def _rows(table: str, used: list[int], n: int) -> TemplateLayout:
    """``row:1`` rules, then a default 0.

    An ignored slot is a metavariable, so the rules are the projected table's.
    Every rule spans all n slots, so the one-digit answer matches none, a lone
    slot behind a dot; the leftmost tie falls to declaration order, which puts
    the default last.
    """
    lead = "." * (n == 1)
    variables = [f"({name})" for name in ascii_lowercase[:n]]
    rules = ""
    for row, answer in enumerate(read_at(table, used, n)):
        if answer == "1":
            bits = dict(zip(used, f"{row:0{len(used)}b}", strict=False))
            rules += lead + "".join(bits.get(i, variables[i]) for i in range(n)) + ":1;"
    rules = f"0;1;{rules}{lead}{''.join(variables)}:0;${lead}"
    return layout_fragments((rules, *[_SLOT] * n), char="@")


type _Nodes = list[tuple[int, ...]]


def _reduce(table: str, bits: int) -> tuple[_Nodes, int]:
    """Return the distinct subtables as their children, and the root.

    The last ``bits`` levels take a bit each and the others ``bits``.

    Nodes 0 and 1 are the digits, a constant of every size.  Only a constant
    skips a level: any other node is met by a bit, though its children agree.
    """
    nodes: _Nodes = [(0,), (1,)]
    ids = {(bit,) * (2 << more): bit for bit in range(2) for more in range(bits)}
    level = 0
    row = [int(bit) for bit in table]
    while len(row) > 1:
        # The root takes the inputs that remain.
        size = min(1 << bits if level >= bits else 2, len(row))
        level += 1
        above = []
        for children in batched(row, size):
            if children not in ids:
                ids[children] = len(nodes)
                nodes.append(children)
            above.append(ids[children])
        row = above
    return nodes, row[0]


def _repeated(nodes: _Nodes) -> list[int]:
    """Return the nodes with more than one parent, in order."""
    uses = Counter(child for children in nodes[2:] for child in children)
    return [key for key in range(2, len(nodes)) if uses[key] > 1]


def _tree(table: str, used: list[int], n: int, bits: int) -> TemplateLayout:
    """The tree's statements and object text, each repeated subtree named."""
    table = read_at(table, used, n)
    nodes, root = _reduce(table, bits)
    names = dict(zip(_repeated(nodes), _NAMES, strict=False))
    text = ["0", "1"]
    rules = "(a)D(b):(a);" if len(used) < n else ""
    rules += "0;1;0(b):0;1(b):1;"
    below = ""
    for over, kind in enumerate(_KINDS[:bits], 1):
        children = [f"({name})" for name in ascii_lowercase[: 1 << over]]
        node, half = kind + "".join(children), len(children) // 2
        zero, one = "".join(children[:half]), "".join(children[half:])
        rules += f"{node};{node}0:{below}{zero};{node}1:{below}{one};"
        below = kind
    for key in range(2, len(nodes)):
        inside = "".join(names.get(child, text[child]) for child in nodes[key])
        text.append(_KINDS[len(nodes[key]).bit_length() - 2] + inside)
        if key in names:
            rules += f"{names[key]};{names[key]}:{text[key]};"
    tokens: list[TemplateToken] = [f"{rules}${text[root]}"]
    for i in range(n):
        tokens += [_SLOT] if i in used else ["D", _SLOT]
    return layout_fragments(tokens, char="@")


def _walk(table: str, n: int) -> TemplateLayout | None:
    """One ``state bit:next`` rule a move and one answer rule a state, or None.

    The state stands before the bits.
    """
    if (found := machine(table)) is None:
        return None
    rules = ""
    for state, answer in enumerate(found.answers):
        for bit, half in enumerate(found.moves):
            if (to := half[state]) is not None:
                rules += f"{_NAMES[state]}{bit}:{_NAMES[to]};"
        if answer is not None:
            rules += f"{_NAMES[state]}:{int(answer)};"
    return layout_fragments((f"{rules}${_NAMES[found.start]}", *[_SLOT] * n), char="@")


def _orders(n: int) -> list[list[int]]:
    """The fixed orders the bits may be read in: new position k reads input p[k].

    Reversed, a/b interleaved (the halves alternate), that reversed, and
    outside-in (first, last, second, ...).
    """
    half = n // 2
    mixed = [i + j for i in range(half) for j in (0, half)] + [n - 1] * (n % 2)
    ends = [x for i in range((n + 1) // 2) for x in dict.fromkeys((i, n - 1 - i))]
    return [list(range(n))[::-1], mixed, mixed[::-1], ends]


def _permuted(table: str, n: int, order: list[int]) -> str:
    """The table of the bits read in ``order``."""
    out = []
    for row in range(1 << n):
        bits = f"{row:0{n}b}"
        given = [""] * n
        for k, source in enumerate(order):
            given[source] = bits[k]
        out.append(table[int("".join(given), 2)])
    return "".join(out)


#: The prepass rule's variables; ``t`` binds the tree.
_BITS = ascii_lowercase.replace("t", "")


def _reordered(table: str, n: int, order: list[int]) -> TemplateLayout | None:
    """The program for the bits read in ``order``, behind one reordering rule.

    ``Z(t)(a)(b)...:(t)(order)`` binds the tree, a declared term, or copies a
    walk's start state, and each bit up to the last one moved, which must be
    declared terms (``0;1;``).  None where the reordered program skips an
    input or its object is neither a tree nor one character.
    """
    inner = _shipped(_permuted(table, n, order)).source
    rules, text = inner.split("$")
    text = text.rstrip("@")
    if "D" in text or "(a)D(b)" in rules:
        return None
    if text and text[0] in _KINDS:
        if "P(a)(b);" not in rules:
            return None
        head = "(t)"
    elif len(text) <= 1:
        head = text
    else:
        return None
    mark = next(name for name in _NAMES if name not in inner)
    moved = max(k for k in range(n) if order[k] != k) + 1
    left = "".join(f"({_BITS[i]})" for i in range(moved))
    right = "".join(f"({_BITS[order[k]]})" for k in range(moved))
    declare = "" if rules.startswith("0;1;") else "0;1;"
    source = f"{declare}{mark}{head}{left}:{head}{right};{rules}${mark}{text}"
    return layout_fragments((source, *[_SLOT] * n), char="@")


def trml(truth_table: str) -> TemplateLayout:
    """Return the shipped program or a shorter one behind a reordering rule."""
    n = _validate_truth_table(truth_table)
    layouts = [_shipped(truth_table)]
    if n >= 2 and constant_output(truth_table) is None:
        found = (
            _reordered(truth_table, n, order)
            for order in _orders(n)
            if order != list(range(n))
        )
        layouts += [layout for layout in found if layout is not None]
    return min(layouts, key=lambda layout: len(layout.source))


def _shipped(truth_table: str) -> TemplateLayout:
    """Return the shortest of the row rules, the tree and the walk."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # The answer takes the bits in one by one.
        rules = f"{bit}0:{bit};{bit}1:{bit};"
        return layout_fragments((f"{rules}${bit}", *[_SLOT] * n), char="@")
    # Equal subtrees can be shorter than the way past an input (n=8, a random table
    # of the first seven: 219 -> 206 chars).
    layouts = [
        layout
        for used in readings(truth_table, n)
        for layout in (
            _rows(truth_table, used, n),
            *(_tree(truth_table, used, n, bits) for bits in range(1, len(_KINDS) + 1)),
        )
    ]
    if (walk := _walk(truth_table, n)) is not None:
        layouts.append(walk)
    return min(layouts, key=lambda layout: len(layout.source))


def trml_request(request: GenerationRequest) -> TemplateLayout:
    """Render the requested Boolean table."""
    return trml(request.table)
