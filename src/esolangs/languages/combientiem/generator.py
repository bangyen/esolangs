"""Combientièm template: named nodes that rebind the inputs' Comp entries.

Every non-constant subtable of the quasi-reduced decision diagram gets a
character c whose Interp entry is ``Mb<one>oo<zero>``: interpreting c
rebinds the Comp entries of ``b`` and ``a`` to its two children and leaves
Comp mode on, so each input fires the binding.  The opener o, defined
last as ``MoMaD``, switches from b's entry to a's.  ``R``, queued after
every fired entry, gets the Comp entry ``0``: it does nothing and the
``R`` queued after it resumes Comp.  With more than five definitions, a
macro v spells ``Mb``.  The program defines every node, then names the
root, then lists the inputs, ``a`` for 0 and ``b`` for 1.  A constant
subtable below the root is a leaf binding both inputs to its bit: the
pointer rests on a's entry, printed at exit, and a later input runs the
bit, a no-op.  A constant table is ``R<bit>D`` and the inputs.  Each node
is defined once, so equal subtables share by name.

Size:
    7 chars per internal node and 7 per leaf bit used, plus 5 for the
    macro v, 9 for the opener and R, and n + 1 (8 without the macro);
    n=4 parity: 82 chars; n=10 random 1847: 1,677 chars.
"""

import unicodedata
from math import isqrt

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.combientiem.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: Characters with a meaning of their own here: commands, the inputs, the
#: answer values, the template character and the initial pointer.
_RESERVED = frozenset("NMRDLab01$猫")


#: Node names found so far, in code-point order, and the next code point.
_POOL: list[str] = []
_NEXT = [0x21]


def _names(count: int) -> list[str]:
    """Return the first ``count`` node names: printable, non-space, unreserved."""
    while len(_POOL) < count:
        c = chr(_NEXT[0])
        _NEXT[0] += 1
        if (
            c not in _RESERVED
            and c.isprintable()
            and not c.isspace()
            and not unicodedata.combining(c)
            and unicodedata.category(c) not in {"Cs", "Co", "Cn", "Cf", "Zs"}
        ):
            _POOL.append(c)
    return _POOL[:count]


def _layout(truth_table: str, width: int = 0) -> TemplateLayout:
    """Lay the program out on lines of at most ``width`` chars (0: one line).

    Between definitions the mode is Interp, where an undefined newline does
    nothing, so lines break only there.
    """
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    if ids[0][0] < 2:
        # R appends the bit to the initial entry and D stops; in Interp
        # mode the undefined inputs do nothing.
        return layout_fragments((f"R{ids[0][0]}D", *[_INPUT] * n))
    # Name each distinct (depth, id) node and the leaves actually used.
    nodes: dict[tuple[int, int], tuple[int, int]] = {}
    for depth in range(n):
        below = ids[depth + 1]
        for k, node in enumerate(ids[depth]):
            if node > 1 and (depth, node) not in nodes:
                nodes[depth, node] = (below[2 * k], below[2 * k + 1])
    bits: set[int] = set()
    for children in nodes.values():
        bits.update(c for c in children if c < 2)
    # A macro v for ``Mb`` costs 5 chars and saves 1 a definition.
    macro = len(nodes) + len(bits) > 5
    names = iter(_names(len(nodes) + len(bits) + 1 + macro))
    v = next(names) if macro else "Mb"
    o = next(names)
    leaf = {bit: next(names) for bit in sorted(bits)}
    name = {key: next(names) for key in nodes}

    def ref(depth: int, node: int) -> str:
        return leaf[node] if node < 2 else name[depth, node]

    # Inside a definition v and o are stored unexpanded: o's Comp entry is
    # defined after the nodes.
    defs = [f"N{v}MbD"] if macro else []
    defs += [f"N{leaf[bit]}{v}{bit}{o}{bit}D" for bit in sorted(bits)]
    defs += [
        f"N{name[depth, node]}{v}{ref(depth + 1, one)}{o}{ref(depth + 1, zero)}D"
        for (depth, node), (zero, one) in nodes.items()
    ]
    defs += [f"M{o}MaD", "MR0D"]
    # The root and the inputs run in Comp mode, where a newline would be
    # appended to a's entry and reach the answer: they share the last line.
    units: list[list[str | InputSlot]] = [[d] for d in defs]
    units.append([ref(0, ids[0][0]), *[_INPUT] * n])
    parts: list[str | InputSlot] = []
    line = 0
    for unit in units:
        size = sum(len(u) if isinstance(u, str) else 1 for u in unit)
        if width and line and line + size > width:
            parts.append("\n")
            line = 0
        parts.extend(unit)
        line += size
    return layout_fragments(tuple(parts))


def combientiem_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def combientiem_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout over line widths from the longest definition up."""
    best = request.template_source()
    for width in range(16, max(16, isqrt(4 * len(best.source)) + 1) + 1):
        layout = _layout(request.table, width)
        if balance_score(layout.source) < balance_score(best.source):
            best = layout
    return best
