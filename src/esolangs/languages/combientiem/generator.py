"""Combientièm template: a decision diagram of names, or a stored table.

Every non-constant subtable of the quasi-reduced decision diagram gets a character
c whose Interp entry is ``Mb<one>LDMa<zero>``: interpreting c rebinds the Comp
entries of ``b`` and ``a`` to its two children and leaves Comp mode on, so each input
fires the binding.  ``R``, queued after every fired entry, gets the Comp entry ``0``:
it does nothing and the ``R`` queued after it resumes Comp.  The program defines every
node, then names the root, then lists the inputs, ``a`` for 0 and ``b`` for 1.  A
constant subtable below the root is a leaf binding both inputs to its bit: the pointer
rests on a's entry, printed at exit, and a later input runs the bit, a no-op.  A
constant table is ``R<bit>D`` and the inputs.

A table that few states answer (:mod:`esolangs.generation.machine`) takes a node a
state, which the inputs revisit (:func:`_walked`): divisibility by 5 at n=12 is
94 chars.  Others race a symbol a block of two or four answers, counted past by
the first inputs (:func:`_stored`).  What definitions repeat
gets a name (:func:`_named`).

Size:
    Diagram: 8 chars a node or leaf bit used, plus n + 17.
    Table: T/4 + 19n + 328 at most.
    n=4 parity: 41 chars; n=10 random 1847: 660 chars.
"""

import unicodedata

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.combientiem.descriptor import PAIR

#: Parts that stay on one line, a slot an input.
type Unit = list[str | InputSlot]

_INPUT = InputSlot(1, PAIR)
#: Characters with a meaning of their own here: commands, the inputs, the
#: answer values, the template character and the initial pointer.
_RESERVED = frozenset("NMRDLab01$猫^~")
#: The inputs a stored table's symbol takes: one is shorter to eight inputs or so.
_HELD = (1, 2)
#: Names for what definitions repeat: each adds its text to the one being written.
_PARTS = {"~": "NRLDMb", "^": "LDMa"}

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


def _node(name: str, zero: str, one: str, *, first: str = "", last: str = "") -> Unit:
    """Define ``name`` to run ``first``, bind the inputs, and run ``last``."""
    return [f"N{name}{first}Mb{one}LDMa{zero}{last}D"]


def _named(units: list[Unit]) -> list[Unit]:
    """Return the units with each of :data:`_PARTS` named where that is shorter."""
    for name, text in _PARTS.items():
        # It fires in Interp mode, so ``R`` and ``D`` go around the text, whose
        # ``L`` and ``D`` an ``L`` quotes.
        rule = f"M{name}R{text.replace('LD', 'LLLD')}LDD"
        found = [
            [p.replace(text, name) if isinstance(p, str) else p for p in unit]
            for unit in units
        ]
        units = min(units, [[rule], *found], key=_size)
    return units


def _units(truth_table: str) -> tuple[list[Unit], bool]:
    """Return the shortest program, and whether it holds a stored table."""
    n = len(truth_table).bit_length() - 1
    if (bit := constant_output(truth_table)) is not None:
        # R appends the bit to the initial entry and D stops; in Interp
        # mode the undefined inputs do nothing.
        inputs: list[Unit] = [[_INPUT] for _ in range(n)]
        return [[f"R{bit}D"], *inputs], False
    tables = [_stored(truth_table, n, held) for held in _HELD]
    stored = [_named(units) for units in tables if units is not None]
    walked = _walked(truth_table, n)
    built = [*([] if walked is None else [_named(walked)]), *stored]
    ids = subtree_ids(truth_table)
    nodes = {
        (depth, node): (ids[depth + 1][2 * k], ids[depth + 1][2 * k + 1])
        for depth in range(n)
        for k, node in enumerate(ids[depth])
        if node > 1
    }
    # A diagram that lost may run out of names.
    if not built or 8 * len(nodes) < min(map(_size, built)):
        built.insert(0, _named(_diagram(nodes, ids[0][0], n)))
    best = min(built, key=_size)
    return best, any(best is units for units in stored)


def _diagram(
    nodes: dict[tuple[int, int], tuple[int, int]], root: int, n: int
) -> list[Unit]:
    """Return a definition a node, by its depth and id: the ids 0 and 1 are leaves."""
    children = {root}.union(*nodes.values())
    keys = [*((n, bit) for bit in (0, 1) if bit in children), *nodes]
    name = dict(zip(keys, _names(len(keys)), strict=True))

    def ref(depth: int, node: int) -> str:
        return name[n if node < 2 else depth, node]

    units = [
        _node(name[key], *(ref(key[0] + 1, child) for child in nodes[key]))
        if key in nodes
        else _node(name[key], str(key[1]), str(key[1]))
        for key in keys
    ]
    # The root and the inputs run in Comp mode, where a newline would be
    # appended to a's entry and reach the answer: they share the last line.
    return [*units, ["MR0D"], [ref(0, root), *[_INPUT] * n]]


def _walked(truth_table: str, n: int) -> list[Unit] | None:
    """One node a state of a machine that answers the table, or None.

    A node binds ``b`` and ``a`` to the next states, then points at a third
    entry and writes its answer there, the one printed at exit.  Every
    symmetric table has a machine of a state a count.
    """
    found = machine(truth_table, max(STATES, n + 1))
    if found is None:
        return None
    held, *name = _names(len(found.answers) + 1)
    units = []
    for state, (*moves, answer) in enumerate(
        zip(*found.moves, found.answers, strict=True)
    ):
        # A move no row makes binds any name.
        zero, one = (name[state if to is None else to] for to in moves)
        last = "" if answer is None else f"LDM{held}{int(answer)}"
        units.append(_node(name[state], zero, one, last=last))
    return [*units, ["MR0D"], [name[0], *[_INPUT] * n]]


def _stored(truth_table: str, n: int, held: int) -> list[Unit] | None:
    """Return a table of one symbol a block of ``2**held`` answers, one input or two.

    None if no input comes before those.

    In Comp mode a symbol fires its Comp entry, the counter's lowest digit; in
    Interp mode it binds the last inputs to its halves, as a node does.  The
    program runs the table in Comp mode, so each symbol only ticks, until the count
    runs out and leaves the next one to be read in Interp mode.

    Digit ``j`` of the counter is a character whose entry names its state: ``O``
    (one) rewrites the entry to ``Z`` and stops, ``Z`` (zero) rewrites it to ``O``
    and fires digit ``j + 1``.  The digit past the last gives ``R`` the Interp
    entry ``0``: the ``R`` queued after the tick then does not resume Comp, and the
    next symbol is interpreted.  It empties that entry again, and the counter,
    wrapped to all ones, cannot run out a second time.

    An input ahead of the table sets its digit by ``<input>cO``: ``b`` has the
    Interp entry ``N``, which points at ``c`` and appends ``O``; ``a`` does
    nothing, so ``c`` is still undefined and ``O`` runs, writing ``Z``.
    """
    if n <= held:
        return None
    high = [i for i in essential_inputs(truth_table, n) if i < n - held]
    rows = read_at(truth_table, (*high, *range(n - held, n)), n)
    size = 1 << held
    blocks = [rows[at : at + size] for at in range(0, len(rows), size)]
    zero, one, rise, fall, digit, *spare = _names(5 + 3 * len(high) + 16)
    halves = {"0": zero, "1": one, "00": zero, "11": one, "01": rise, "10": fall}
    units = [_node(zero, "0", "0"), _node(one, "1", "1")]
    if held == 2:
        units += [_node(rise, zero, one), _node(fall, one, zero)]
    symbol = dict(zip(dict.fromkeys(blocks), spare[3 * len(high) :], strict=False))
    units += [
        _node(
            name, halves[block[: size // 2]], halves[block[size // 2 :]], first="NRLD"
        )
        for block, name in symbol.items()
    ]
    units += [[f"M{name}{digit}D"] for name in symbol.values()]
    # A digit's entry runs last in its tick, so it may leave Comp mode on.
    # An ignored input points at 0's empty entry, or does nothing.
    place = dict.fromkeys(range(n - held), "0D")
    for i in reversed(high):
        full, empty, above = (spare.pop(0) for _ in range(3))
        units += [[f"N{full}N{digit}{empty}D"], [f"N{empty}N{digit}{full}LD{above}D"]]
        place[i] = f"{digit}{full}D"
        digit = above
    units += [[f"N{digit}NR0D"], ["NbND"], ["MR0D"]]
    units += [[_INPUT, setting] for setting in place.values()]
    # One tick comes first, so a count of r selects block r.
    units.append(["R" + symbol[blocks[0]]])
    units += [[symbol[block]] for block in blocks]
    return [*units, [_INPUT] * held]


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
