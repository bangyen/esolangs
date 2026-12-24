"""Combientièm template: a decision diagram of names, or a stored table.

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

A table that few states answer (:mod:`esolangs.generation.machine`) takes a
node a state, which the inputs revisit (:func:`_walked`): divisibility by 5 at
n=12 377 -> 77 chars.  Entries that hold the first half's inputs bring two
numbers' bits in step: a < b 653 -> 103 chars.

These race the stored table of lookup.py, which balanced tables ship from six
inputs.

Size:
    Diagram: 7 chars per internal node and 7 per leaf bit used, plus 5 for
    the macro v, 9 for the opener and R, and n + 1 (8 without the macro).
    Table: T/4 + 19n + 203 at most, T/8 + 19n + 2,923 from n=15.
    n=4 parity: 39 chars; n=10 random 1847: 649 chars.
"""

import unicodedata

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import named_orders, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.combientiem.descriptor import PAIR
from esolangs.languages.combientiem.lookup import BLOCK_INPUTS, Unit, lookup

_INPUT = InputSlot(1, PAIR)
#: Characters with a meaning of their own here: commands, the inputs, the
#: answer values, the template character and the initial pointer.
_RESERVED = frozenset("NMRDLab01$猫")


#: Names a stored table can need: 256 symbols, 18 nodes, three a counting input.
_TABLE_NAMES = 400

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


def _size(units: list[Unit]) -> int:
    return sum(len(part) if isinstance(part, str) else 1 for u in units for part in u)


def _units(truth_table: str) -> tuple[list[Unit], bool]:
    """Return the shortest program, and whether it holds a stored table."""
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    if ids[0][0] < 2:
        # R appends the bit to the initial entry and D stops; in Interp
        # mode the undefined inputs do nothing.
        constant: list[Unit] = [[f"R{ids[0][0]}D"]]
        constant += [[_INPUT] for _ in range(n)]
        return constant, False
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
    tables = [
        lookup(truth_table, k, _INPUT, iter(_names(_TABLE_NAMES)))
        for k in BLOCK_INPUTS
        if k < n
    ]
    stored = min(tables, key=_size, default=None)
    walks = [_walked(truth_table, n)]
    if n % 2 == 0:
        _, step, *_ = named_orders(range(n))
        walks.append(_walked(read_at(truth_table, step, n), n, halves=True))
    walked = min(filter(None, walks), key=_size, default=None)
    if stored is not None and 7 * len(nodes) > _size(stored):
        # The diagram is longer whatever its names, and may run out of them.
        if walked is not None and _size(walked) < _size(stored):
            return walked, False
        return stored, True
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
    diagram: list[Unit] = [[d] for d in defs]
    diagram.append([ref(0, ids[0][0]), *[_INPUT] * n])
    if walked is not None and _size(walked) < _size(diagram):
        diagram = walked
    if stored is not None and _size(stored) < _size(diagram):
        return stored, True
    return diagram, False


def _walked(truth_table: str, n: int, *, halves: bool = False) -> list[Unit] | None:
    """One node a state of a machine that answers the table, or None.

    A node binds ``b`` and ``a`` to the next states, then points at a third
    entry and writes its answer there, the one printed at exit.  Every
    symmetric table has a machine of a state a count.  With ``halves``, the
    machine takes the inputs' halves in step: the first is kept under a name an
    input, called between the second's.
    """
    found = machine(truth_table, max(STATES, n + 1))
    if found is None:
        return None
    states = range(len(found.answers))
    held = n // 2 if halves else 0
    o, p, at, macro, *name = _names(len(states) + 4 + held)
    kept = name[len(states) :]
    v = macro if len(states) > 5 else "Mb"
    defs = [f"N{v}MbD"] if v == macro else []
    for state, (*moves, answer) in enumerate(
        zip(*found.moves, found.answers, strict=True)
    ):
        # A move no row makes binds any name.
        zero, one = (name[state if to is None else to] for to in moves)
        write = "" if answer is None else f"{p}{int(answer)}"
        defs.append(f"N{name[state]}{v}{one}{o}{zero}{write}D")
    defs += [f"M{o}MaD", f"M{p}M{at}D", "MR0D"]
    units: list[Unit] = [["M" + key + "R", _INPUT, "D"] for key in kept]
    units += [[d] for d in defs]
    calls = [part for key in kept for part in (key, _INPUT)]
    units.append([name[0], *(calls or [_INPUT] * n)])
    return units


def _layout(units: list[Unit], *, table: bool, width: int = 0) -> TemplateLayout:
    """Lay the program out on lines of at most ``width`` chars (0: one line).

    Lines break between units, where the mode is Interp and an undefined
    newline does nothing.  A stored table breaks in Comp mode too, so there
    the newline first gets a harmless Comp entry, as ``R`` does.
    """
    parts: list[str | InputSlot] = ["M\n0D"] if table and width else []
    line = 2 * len(parts)
    for unit in units:
        size = _size([unit])
        if width and line and line + size > width:
            parts.append("\n")
            line = 0
        parts.extend(unit)
        line += size
    return layout_fragments(tuple(parts))


def combientiem_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    units, table = _units(request.table)
    return _layout(units, table=table)


def combientiem_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout over line widths."""
    best = request.template_source()
    units, table = _units(request.table)
    width = 1
    # A line past the best side cannot shorten it.
    while width <= balance_score(best.source)[0]:
        layout = _layout(units, table=table, width=width)
        if balance_score(layout.source) < balance_score(best.source):
            best = layout
        width += 1
    return best
