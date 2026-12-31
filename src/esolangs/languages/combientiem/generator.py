"""Combientièm template: a decision diagram of names, or a stored table.

Every non-constant subtable of the quasi-reduced decision diagram gets a character
c whose Interp entry is ``Mb<one>LDMa<zero>``: interpreting c rebinds the Comp
entries of ``b`` and ``a`` to its two children and leaves Comp mode on, so each input
fires the binding.  ``R``, queued after every fired entry, gets the Comp entry ``0``:
it does nothing and the ``R`` queued after it resumes Comp.  The program defines every
node, then names the root, then lists the inputs, ``a`` for 0 and ``b`` for 1.  A
constant subtable below the root is a leaf binding a to its bit and b to ``0``: the
pointer rests on a's entry, and a later input runs a digit, a no-op.  A constant table
is the inputs, no-ops in Interp mode, and ``Ma<bit>``.

A table that few states answer (:mod:`esolangs.generation.machine`) takes a node a
state, which the inputs revisit (:func:`_walked`): divisibility by 5 at n=12 is
117 chars.  Others race a symbol a block of two or four answers, counted past by
the first inputs (:func:`_stored`).  What definitions repeat
gets a name (:func:`_named`).

Every route ends on a's entry, its bit, under the pointer: the last thing
run is a leaf (:func:`_leaves`).  A tail then empties every other entry and
rewrites a's from its bit (:func:`_tail`), so every table ends on one
dictionary an answer; a constant table writes ``Ma<bit>`` after its inputs.
The machine's states write a leaf's name, not the bit, and a held entry fires
it after the inputs, so whatever they bound is rebound.

Size:
    Diagram: 8 chars a node or leaf bit used, plus n + 17, then the tail:
    2 or 3 an entry it empties, plus 40.
    Table: T/4 + 15n + 178 at most, then the tail.
    n=4 parity: 128 chars; n=10 random 1847: 738 chars.
"""

import re
import unicodedata
from collections.abc import Callable, Iterator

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
#: The stored table's pieces (:func:`_stored`): a symbol one Comp entry that
#: binds, then ticks; a digit's state in its own Comp entry, one helper a digit;
_ONE_ENTRY = True
_DIGIT_HELPERS = True
#: The tail empties Interp entries by an R chain where that is shorter (:func:`_tail`).
_CHAIN = True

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
        # In Interp mode the undefined inputs do nothing; then a's entry
        # takes the bit under the pointer, as every route ends.
        inputs: list[Unit] = [[_INPUT] for _ in range(n)]
        return [*inputs, [f"Ma{bit}"]], False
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
    best = min(built, key=lambda units: _size(_cleared(units)))
    return best, any(best is units for units in stored)


def _targets(units: list[Unit]) -> list[str]:
    """Return ``N`` or ``M`` and the character after it, each pair once, in order.

    Every entry a program can set follows one of them in its text, in a unit
    or a definition; ``L`` and ``D`` there are quoted or commands, never an
    entry, and a's Comp entry keeps the answer.
    """
    text = "".join(p if isinstance(p, str) else "$" for unit in units for p in unit)
    found = dict.fromkeys(re.findall(r"[NM][^LD]", text, flags=re.DOTALL))
    found.pop("Ma", None)
    return list(found)


#: Digit d's Interp entry, once written: it empties both digits' entries and
#: writes d in a's, under the pointer, then ends in Interp.  ``L`` quotes the
#: ``D`` it holds and the ``a``, whose Comp entry would fire.
_DIGITS: list[Unit] = [[f"N{d}N0LDN1LDMLa{d}LDD"] for d in "01"]


def _tail(units: list[Unit], *, chain: bool) -> list[Unit]:
    """Return what empties every entry but a's after ``units``, and keeps its bit.

    Every route ends in Comp mode with the pointer on a's entry, its bit; the
    other entries left are the row's.  ``NxD`` or ``MxD`` empties an entry
    from Interp mode.  ``chain``: ``NRND`` gives R the Interp entry ``N``, so
    ``Ry`` empties y's (R's Comp entry, ``0`` in every route, fires the
    queued ``R`` in Interp), and a last ``RR`` empties R's: 2 chars an Interp
    entry, all on one line, where a newline would come in Comp mode.  Then
    the digits' entries, and ``Ra`` fires a's bit, whose digit rewrites a's
    entry; the queued ``R`` ends in Comp.  Every table then ends on
    ``[("a", Comp) = "<bit>"]`` alone (2026-12-30).  None to empty: none.
    """
    targets = _targets(units)
    if not targets:
        return []
    if not chain:
        clears: list[Unit] = [[f"{t}D"] for t in targets]
        return [*clears, *_DIGITS, ["Ra"]]
    interp = [t[1] for t in targets if t[0] == "N" and t != "NR"]
    comp: list[Unit] = [[f"{t}D"] for t in targets if t[0] == "M" and t != "MR"]
    return [
        *comp,
        ["NRND" + "".join(f"R{y}" for y in interp) + "RRD"],
        ["MRD"],
        *_DIGITS,
        ["Ra"],
    ]


def _cleared(units: list[Unit], *, width: int = 0) -> list[Unit]:
    """Return ``units`` and the shortest :func:`_tail`, one that wraps if ``width``."""
    tails = [_tail(units, chain=False)]
    if _CHAIN and not width:
        tails.append(_tail(units, chain=True))
    tail = min(tails, key=_size)
    if not tail:
        return units
    # D: Interp mode, before the tail.
    return [*units[:-1], [*units[-1], "D"], *tail]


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
        else _node(name[key], str(key[1]), "0")
        for key in keys
    ]
    # The root and the inputs run in Comp mode, where a newline would be
    # appended to a's entry and reach the answer: they share the last line.
    return [*units, ["MR0D"], [ref(0, root), *[_INPUT] * n]]


def _walked(truth_table: str, n: int) -> list[Unit] | None:
    """One node a state of a machine that answers the table, or None.

    A node binds ``b`` and ``a`` to the next states, then points at a third
    entry, ``held``, and writes its answer's leaf there.  After the inputs,
    ``held`` fires in Comp mode and runs that leaf, which empties held's and
    b's entries and writes the answer in a's, the pointer's, so the last
    state's bindings go.
    Every symmetric table has a machine of a state a count.
    """
    found = machine(truth_table, max(STATES, n + 1))
    if found is None:
        return None
    held, *name = _names(len(found.answers) + 3)
    used = "".join(sorted({str(int(a)) for a in found.answers if a is not None}))
    leaves, leaf = _leaves(name[len(found.answers) :], used, held)
    units = []
    for state, (*moves, answer) in enumerate(
        zip(*found.moves, found.answers, strict=True)
    ):
        # A move no row makes binds any name.
        zero, one = (name[state if to is None else to] for to in moves)
        last = "" if answer is None else f"LDM{held}{leaf[str(int(answer))]}"
        units.append(_node(name[state], zero, one, last=last))
    # The held leaf runs last, so a's entry is the answer, under the pointer.
    return [*leaves, *units, ["MR0D"], [name[0], *[_INPUT] * n, held]]


def _leaves(
    names: list[str], bits: str, held: str
) -> tuple[list[Unit], dict[str, str]]:
    """Return a leaf a bit, which empties held's and b's entries.

    It writes the bit in a's, the pointer's, so only the answer differs between
    rows.
    """
    leaf = dict(zip(bits, names, strict=False))
    first = f"M{held}LD"
    return [_node(name, bit, "", first=first) for bit, name in leaf.items()], leaf


def _stored(truth_table: str, n: int, held: int) -> list[Unit] | None:
    """Return a table of one symbol a block of ``2**held`` answers, one input or two.

    None if no input the table reads comes before those.

    The program runs the table in Comp mode, each symbol ticking a counter the
    first inputs set, until the count runs out and leaves the next symbol to bind
    the last inputs.  Two pieces, each a switch (``tests/plain.py``):

    :data:`_ONE_ENTRY`: a symbol has one Comp entry, "bind, then tick".  The
    digit past the last gives ``R`` the Interp entry ``0``, the overflow flag:
    the ``R`` queued after each fired entry then leaves Interp mode on, where a
    symbol, with no Interp entry, does nothing.  ``NR`` empties the flag before
    the last inputs.  Off: an Interp entry binds and a Comp entry ticks, one tick
    comes first, and the next symbol is interpreted.

    :data:`_DIGIT_HELPERS`: digit ``X`` holds its state in its own Comp entry,
    ``h`` (it carries) or ``MXh``, and one helper ``h`` a digit has the Interp
    entry ``MXMLXhY``: it points at X's Comp entry, writes ``MX`` (``L`` quotes
    the second X, which would fire X at once), then ``h`` and the next digit
    ``Y``, which fires, a carry in Comp mode.  An input sets its digit, highest
    first, by ``<input>XhD``: ``b``'s Interp entry ``M`` points at X's Comp entry
    and writes ``h``; ``a`` and X do nothing, so ``h`` runs and carries, an
    ``a``'s weight twice a ``b``'s.  Off: digit ``j`` is a character whose Interp
    entry names its state, one (rewrites it to zero) or zero (to one, then fires
    digit ``j + 1``), set by ``<input>cO``.

    The last inputs bind to leaves, as the diagram's do, so the last one fired
    binds a to its answer, under the pointer, and b to ``0``.  Writing their
    answer at 0's Comp entry (``M0x``, by two helpers) saved 2 characters at
    n=10 but left the last bindings, a row's, in a's and b's entries; it went
    with the two final dumps (2026-12-29).

    Page rules these lean on, verbatim: "if the dictionary entry for (x, Interp)
    is a non-empty string, then x's interpretation semantics consist of
    prepending the string to the continuation"; "If the dictionary entry for (x,
    Comp) is a non-empty string, then x's compilation semantics consist of
    setting the mode flag to Interp, prepending R to the continuation, and then
    prepending the string to the continuation"; N: "remove the first character
    from the continuation (call it x), set the current definition pointer to (x,
    Interp), set the current definition to the empty string, and set the mode
    flag to Comp"; M: "the same as above, except that the current definition
    pointer is set to (x, Comp)"; R: "set the mode flag to Comp"; D: "set the
    mode flag to Interp"; L: "remove the first character from the continuation
    and append it to the current definition"; otherwise "the interpretation
    semantics of x consist of doing nothing" and "the compilation semantics
    consist of appending x to the current definition".  The answer is the
    definition at exit, the interpreter's stated Decision.
    """
    if n <= held:
        return None
    high = [i for i in essential_inputs(truth_table, n) if i < n - held]
    if not high:
        return None
    k = len(high)
    rows = read_at(truth_table, (*high, *range(n - held, n)), n)
    size = 1 << held
    blocks = [rows[at : at + size] for at in range(0, len(rows), size)]
    names = iter(_names(8 + 3 * k + 16 + 4 + 16))
    units, bind = _binding(held, names)
    pre, digits, place, tick, count = _counter(high, n - held, names)
    symbol = {block: next(names) for block in dict.fromkeys(blocks)}
    if _ONE_ENTRY:
        # Comp mode reads the tick as a digit firing, Interp mode as a character.
        tail = tick if _DIGIT_HELPERS else f"LD{tick}"
        units += [[f"M{s}{bind(block)}{tail}D"] for block, s in symbol.items()]
    else:
        units += [[f"N{s}NRLD{bind(block)}D"] for block, s in symbol.items()]
        ticks = f"R{tick}" if _DIGIT_HELPERS else tick
        units += [[f"M{s}{ticks}D"] for s in symbol.values()]
    units = [*pre, *units, *digits]
    units += [["MR0D"], ["NbMD"]] if _DIGIT_HELPERS else [["NbND"], ["MR0D"]]
    units += [[_INPUT, setting] for setting in place]
    # Tick t (from 1) runs the count out when count + t is 2**k.
    whole = 1 << k
    table = [""] * whole
    for row, block in enumerate(blocks):
        table[(-count(row) - 1) % whole] = block
    start = "NR" if _DIGIT_HELPERS else "R"
    if not _ONE_ENTRY:
        start += symbol[table[0]]
    units.append([start])
    units += [[symbol[block]] for block in table]
    if _ONE_ENTRY:
        units.append(["NR"])
    return [*units, [_INPUT] * held]


def _binding(
    held: int, names: Iterator[str]
) -> tuple[list[Unit], Callable[[str], str]]:
    """Return the leaves' definitions and what a symbol runs to bind the last inputs."""
    zero, one, rise, fall = (next(names) for _ in range(4))
    leaf = {"0": zero, "1": one, "00": zero, "11": one, "01": rise, "10": fall}
    units = [_node(zero, "0", "0"), _node(one, "1", "0")]
    if held == 2:
        units += [_node(rise, zero, one), _node(fall, one, zero)]
    half = 1 << held - 1
    return units, lambda b: f"Mb{leaf[b[half:]]}LDMa{leaf[b[:half]]}"


def _counter(
    high: list[int], first: int, names: Iterator[str]
) -> tuple[list[Unit], list[Unit], list[str], str, Callable[[int], int]]:
    """Return the counter: its definitions, settings, tick and row counts.

    The definitions come before or after the symbols; a setting for each of
    the ``first`` inputs; the count a row of the inputs read sets.
    """
    k = len(high)
    place = dict.fromkeys(range(first), "0D")
    if _DIGIT_HELPERS:
        digit = [next(names) for _ in range(k + 1)]  # the last one past the count
        helper = [next(names) for _ in range(k)]
        pre: list[Unit] = [
            [f"N{h}M{x}MLL{x}{h}{y}D"]
            for x, h, y in zip(digit, helper, digit[1:], strict=False)
        ]
        pre.append([f"M{digit[k]}NR0D"])
        # Input high[at] sets digit k-1-at: a b weighs 2**j, an a twice that.
        for at, i in enumerate(high):
            place[i] = f"{digit[k - 1 - at]}{helper[k - 1 - at]}D"

        def count(row: int) -> int:
            return sum(1 << j << (row >> j & 1 ^ 1) for j in range(k))

        return pre, [], list(place.values()), digit[0], count
    tick = name = next(names)
    digits: list[Unit] = []
    for i in reversed(high):
        full, empty, above = (next(names) for _ in range(3))
        digits += [[f"N{full}N{name}{empty}D"], [f"N{empty}N{name}{full}LD{above}D"]]
        place[i] = f"{name}{full}D"
        name = above
    digits.append([f"N{name}NR0D"])
    return [], digits, list(place.values()), tick, lambda row: ~row & (1 << k) - 1


def _layout(units: list[Unit], *, table: bool, width: int = 0) -> TemplateLayout:
    """Lay the program out on lines of at most ``width`` chars (0: one line).

    Lines break between units, where the mode is Interp and an undefined
    newline does nothing.  A stored table breaks in Comp mode too, so there
    the newline first gets a harmless Comp entry, as ``R`` does.
    """
    units = _cleared(units, width=width)
    if table and width:
        # The newline's entry is emptied with the others, before the digits'.
        units = [*units[:-3], ["M\nD"], *units[-3:]]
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
