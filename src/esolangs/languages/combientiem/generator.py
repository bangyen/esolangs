"""Combientièm template: named nodes that rebind the input characters.

Every non-constant subtable of the quasi-reduced decision diagram gets a
character c whose Interp entry is ``Nb<one>DNa<zero>D``: interpreting c
rebinds ``a`` and ``b`` to its two children.  With more than five
definitions, macros u and v spell ``Na`` and ``Nb``.  The program defines every node
(quoting each inner ``D`` with ``L``), then names the root, then lists the
inputs, ``a`` for 0 and ``b`` for 1.  Each input character expands to the
child the previous node bound to it.  A constant subtable at any depth is a
leaf ``NbDNaDNQ<bit>D``: it empties ``a`` and ``b``, so the remaining inputs
do nothing, and leaves the current definition, printed at exit, ``0`` or
``1``.  Each node is defined once, so equal subtables share by name.

Size:
    11 chars per internal node and 14 per leaf bit used, plus 10 for the
    macros and n + 1 (13 and 16 without macros);
    n=4 parity: 120 chars; n=10 random 1847: 2,623 chars.
"""

import unicodedata

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.combientiem.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: Characters with a meaning of their own here: commands, the inputs, the
#: answer entry and its values, the template character and the initial pointer.
_RESERVED = frozenset("NMRDLabQ01$猫")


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


def combientiem(truth_table: str) -> str:
    """Return a template whose final current definition answers ``truth_table``."""
    return _layout(truth_table).source


def _layout(truth_table: str, width: int = 0) -> TemplateLayout:
    """Lay the program out on lines of at most ``width`` chars (0: one line).

    Between definitions the mode is Interp, where an undefined newline does
    nothing, so lines break only there and between the inputs.
    """
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    # Name each distinct (depth, id) node and the leaves actually used.
    nodes: dict[tuple[int, int], tuple[int, int]] = {}
    for depth in range(n):
        below = ids[depth + 1]
        for k, node in enumerate(ids[depth]):
            if node > 1 and (depth, node) not in nodes:
                nodes[depth, node] = (below[2 * k], below[2 * k + 1])
    # A leaf above the last level must also empty ``a`` and ``b`` so the
    # inputs left after it do nothing; each bit gets one such leaf.
    bits = {ids[0][0]} if ids[0][0] < 2 else set()
    for children in nodes.values():
        bits.update(c for c in children if c < 2)
    # Macros u, v for ``Na``, ``Nb`` cost 10 chars and save 2 per definition.
    macros = len(nodes) + len(bits) > 5
    names = iter(_names(len(nodes) + len(bits) + 2 * macros))
    u, v = (next(names), next(names)) if macros else ("Na", "Nb")
    leaf = {bit: next(names) for bit in sorted(bits)}
    name = {key: next(names) for key in nodes}

    def ref(depth: int, node: int) -> str:
        return leaf[node] if node < 2 else name[depth, node]

    # Inside a definition a macro is stored unexpanded and expands when the
    # definition is interpreted.
    defs = [f"N{u}NaD", f"N{v}NbD"] if macros else []
    defs += [f"N{leaf[bit]}{v}LD{u}LDNQ{bit}LDD" for bit in sorted(bits)]
    defs += [
        f"N{name[depth, node]}{v}{ref(depth + 1, one)}LD{u}{ref(depth + 1, zero)}LDD"
        for (depth, node), (zero, one) in nodes.items()
    ]
    units: list[str | InputSlot] = [*defs, ref(0, ids[0][0]), *[_INPUT] * n]
    parts: list[str | InputSlot] = []
    line = 0
    for unit in units:
        size = len(unit) if isinstance(unit, str) else 1
        if width and line and line + size > width:
            parts.append("\n")
            line = 0
        parts.append(unit)
        line += size
    return layout_fragments(tuple(parts))


def combientiem_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def combientiem_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout over line widths from the longest definition up."""
    best = request.template_source()
    length = len(best.source)
    for width in range(16, length):
        layout = _layout(request.table, width)
        if balance_score(layout.source) < balance_score(best.source):
            best = layout
        if width * width > 4 * length:
            break
    return best
