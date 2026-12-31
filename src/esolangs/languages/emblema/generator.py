"""Emblema template: an index in both registers, then counted equality jumps.

An input is one command, ``!`` (0) or ``+`` (1), read while ``a = b``: its
line names the next line mid-line and ends there, ``$ c0 !+ c0``.  A ``!``
swaps equal registers, so the jump is taken; a ``+`` puts the current one
ahead, and ``!+`` raises the other to it.  Either way ``a = b`` again, one
higher for a 1, and the other register is current, so the current register
at the halt is the same on every row.  ``+!++`` before the second label adds 2
instead, and ``+++!++++`` adds 4.

The index is built in both registers: the first one to three essential inputs
weigh 4, 2 and 1 by those bodies; then ``+!+`` keeps the index above 0 and
``{+!+!}`` doubles both registers before each further input, so with m
essential inputs, g of them weighed, the index is ``2^(m-g) (row_g + 1) +
row_rest``, which is ``2^(m-g) + row``.  An ignored input's line has ``!``
alone after its label: both answers leave the other register current, holding
the index, and the register it left is set back by ``!*!{!+!}``, or by
``!*!{!++!+}`` that also doubles, or by ``!*!`` while the index is 0.  The
current register is then zeroed, raised to the offset, and each row tests: a
row that answers 1 names that halt line, taken when the registers are equal,
and ``+`` moves the count to the next row.  An index that no jump catches ends
on the halt line of 0.  A halt line zeroes both registers and sets the current
one to its bit, ``on*!*+on`` or ``zr*!*zr``, so only the answer differs between
rows; a program that would halt with ``b`` current swaps once more there,
``*!*!``, so every table halts with ``a`` current (:func:`_on_a`).

The last one to three inputs can be held back until after the count, so that
a test names 2, 4 or 8 answers ([ablations.held_inputs]).  Each distinct cell
of answers has a line that zeroes the current register and raises it to its
place in a de Bruijn sequence, plus 1, directly or through a chain of lines
in place order; one shared line zeroes the other, copies the place to it,
reads the held inputs weighing 4, 2, 1 and counts along the sequence.

The template races a shared route (shared.py), one line a level, taken where
strictly shorter.  It may test two numbers' bits in step.

Whatever ships folds a halt line into the one line ending at it, which
zeroes both registers, sets the current one to the bit and names its own
label, so it halts (:func:`_self_halted`).

A table symmetric in its essential inputs needs no index: the inputs
themselves leave their count in both registers, and the count climbs by
``+`` past a test a count (:func:`_counted`).

Size:
    Theta(T): 3 chars a test, of 4 rows with two inputs held or 8 with three;
    n=4 parity: 66 chars, n=10 parity: 138 chars by the count.  The shared
    route is poly n on narrow tables.
"""

import re
import string
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import product
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import de_bruijn, symmetric_outputs
from esolangs.generation.projection import read_at, readings
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.emblema.descriptor import PAIR
from esolangs.languages.emblema.shared import number, shared_emblema

_INPUT = InputSlot(1, PAIR)
#: Double both registers, which are equal and above 0.
_DOUBLE = "{+!+!}"
#: Set the register an ignored input left back to the index: zero it, copy.
_COPY = "!*!{!+!}"
#: The same, doubling both on the way.
_COPY_DOUBLE = "!*!{!++!+}"
#: The same while the index is 0.
_ZERO = "!*!"
#: Keep the index above 0, in both registers.
_RAISE = "+!+"
_NAME = {"0": "zr", "1": "on"}
_HALT = {"0": "zr*!*zr", "1": "on*!*+on"}
#: The inputs a held lookup reads after its count.
_HELD = 1
#: The most held back: four would need labels for 65,536 cells.
_WIDE = 3
#: The most leading inputs weighed by their own lines, not by doubling.
_WEIGHED = 3
_TOKEN = re.compile(r"[A-Za-z0-9]+|\S")
#: Line labels the template names itself; a frame's label is never one.
_FIXED = frozenset({"st", "zz", *_NAME.values()})


@dataclass(frozen=True)
class _Frame:
    """An input read while ``a = b``; ``body`` runs only after a 1."""

    body: str


def _weighed(weight: int) -> _Frame:
    """Read an input that adds ``weight`` to both registers for a 1."""
    return _Frame("+" * (weight - 1) + "!" + "+" * weight)


#: An ignored input: a 1 leaves the register it was read on one ahead.
_IGNORED = _Frame("!")

type _Unit = str | _Frame
type _Line = list[_Unit]


def _count(names: list[str], default: str) -> list[str]:
    """Count one a name, with a jump at each but ``default``, up to the last."""
    last = len(names)
    while last and names[last - 1] == default:
        last -= 1
    units: list[str] = []
    for i, name in enumerate(names[:last]):
        if name != default:
            units.append(name)
        if i < last - 1:
            units.append("+")
    return units


class _Lookup(NamedTuple):
    """A lookup before its first line breaks."""

    units: _Line
    default: str
    more: list[_Line]


class _Index(NamedTuple):
    """The units leaving an index in both registers, and how to count it."""

    units: _Line
    #: The least index.
    offset: int
    #: Whether an ignored input left the register it was read on ahead.
    ahead: bool


def _indexed(essential: list[int], inputs: int) -> _Index:
    """Return the index ``2^(m-g) + row`` over ``essential``, or ``row``.

    The first run of up to three essential inputs, from the first, weighs
    4, 2, 1; doubling follows, after ``+!+`` keeps the index above 0.
    """
    kept = set(essential)
    first = min(essential, default=inputs)
    weighed = []
    for i in range(first, min(first + _WEIGHED, inputs)):
        if i not in kept:
            break
        weighed.append(i)
    rest = range(first + len(weighed), inputs)
    raised = any(i in kept for i in rest) or len(rest) > 1
    units: _Line = []
    ahead = False
    for i in range(inputs):
        if i in weighed:
            if ahead:
                units.append(_ZERO)
            ahead = False
            units.append(_weighed(1 << (weighed[-1] - i)))
            continue
        if i == rest.start and raised:
            units.append(_RAISE)
        if i in kept:
            units += [_COPY_DOUBLE if ahead else _DOUBLE, _weighed(1)]
            ahead = False
            continue
        if ahead:
            units.append(_COPY if i > first else _ZERO)
        units.append(_IGNORED)
        ahead = True
    later = sum(i in kept for i in rest)
    return _Index(units, (1 << later) if raised else 0, ahead)


def _number(value: int) -> list[str]:
    """``number`` split at its blocks, which a line may break between."""
    return re.findall(r"\{\++\}|\+", number(value))


def _tested(index: _Index, names: list[str], default: str) -> _Line:
    """Zero a register and count it up to the index, a name a row."""
    if not (tests := _count(names, default)):
        return index.units
    zero = "!*" if index.ahead else "*"
    return [*index.units, zero, *_number(index.offset), *tests]


def _lookup(truth_table: str, essential: list[int], n: int) -> _Lookup:
    """Return the lookup with a test a row."""
    table = read_at(truth_table, essential, n)
    index = _indexed(essential, n)
    if not essential:
        # The halt line sets both registers, whatever the inputs left.
        return _Lookup(index.units, _NAME[table], [[_HALT[table]]])
    units = _tested(index, [_NAME[bit] for bit in table], _NAME["0"])
    return _Lookup(units, _NAME["0"], [[_HALT["1"]], [_HALT["0"]]])


type _Lines = Callable[[dict[str, str], str, int], list[_Line]]


def _held_lookup(
    truth_table: str,
    used: list[int],
    n: int,
    held: int,
    lines: _Lines | None = None,
) -> _Lookup | None:
    """Return the lookup that reads its last ``held`` inputs after the count.

    None if no input before those is ``used``.  The commonest cell is the
    default, which no test names.  ``lines`` writes the cells' lines,
    :func:`_held_lines` by default.
    """
    lead = n - held
    size = 1 << held
    texts = [truth_table[at : at + size] for at in range(0, 1 << n, size)]
    # A cell is a character, so a row of cells is a table of ``lead`` inputs.
    codes = {text: chr(i) for i, text in enumerate(dict.fromkeys(texts))}
    coded = "".join(map(codes.__getitem__, texts))
    essential = [i for i in used if i < lead]
    if not essential:
        return None
    tails = string.ascii_letters + string.digits
    labels = map("".join, product(string.ascii_uppercase, tails))
    names = dict(zip(codes.values(), labels, strict=False))
    order = [names[code] for code in read_at(coded, essential, lead)]
    default = max(names.values(), key=order.count)
    units = _tested(_indexed(essential, lead), order, default)
    cells = {names[code]: text for text, code in codes.items()}
    return _Lookup(units, default, (lines or _held_lines)(cells, default, held))


def _cell_lines(places: dict[str, int]) -> list[_Line]:
    """Return lines leaving ``a`` at each cell's place, ``b`` at 0, then ``zz``.

    Met where ``a = b``, a cell's line zeroes the current register and raises
    it by ``number``; or, where shorter, it zeroes it and enters a chain of
    lines in place order, each adding the rise from the place before.
    """
    order = sorted(places, key=places.__getitem__)
    direct: list[_Line] = [[name, "*", *_number(places[name]), "zz"] for name in order]
    tails = string.ascii_letters + string.digits
    links = ["zz", *map("".join, product(string.ascii_uppercase[::-1], tails))]
    chained: list[_Line] = []
    below = 0
    for k, name in enumerate(order):
        rise = "+" * (places[name] - below)
        below = places[name]
        if k == len(order) - 1:
            chained.append([name, "*", rise, links[k]])
        else:
            chained += [[name, "*", links[k + 1]], [links[k + 1], rise, links[k]]]

    def size(lines: list[_Line]) -> int:
        return sum(len(str(unit)) + 1 for line in lines for unit in line if unit)

    return min(direct, chained, key=size)


def _held_lines(cells: dict[str, str], default: str, held: int) -> list[_Line]:
    """Return each cell's line, the shared one and the halt lines.

    A cell's line is met where ``a = b`` (the default's past every test); it
    leaves the current register at the cell's place in a de Bruijn sequence,
    plus 1 (:func:`_cell_lines`).  The shared line zeroes the other, copies
    the place to it, reads the held inputs weighing 4, 2, 1, and counts along
    the sequence from 1.
    """
    del default
    word = 1 << held
    cycle = de_bruijn(word)[: 1 << word]
    sequence = cycle + cycle[: word - 1]
    places = {name: sequence.index(cell) for name, cell in cells.items()}
    lines = _cell_lines({name: place + 1 for name, place in places.items()})
    answers = sequence[: max(places.values()) + word]
    end = _NAME[answers[-1]]
    tests = _count([_NAME[bit] for bit in answers], end)
    shared: _Line = ["zz", _COPY]
    shared += [_weighed(1 << (held - 1 - k)) for k in range(held)]
    shared += ["*", "+", *tests] if tests else []
    lines.append([*shared, end])
    return lines + [[_HALT[bit]] for bit in "10" if bit in answers]


def _labels() -> Iterator[str]:
    """Yield the labels frames and breaks take, two characters first."""
    tails = string.ascii_letters + string.digits
    size = 2
    while True:
        for first in string.ascii_lowercase:
            for rest in product(tails, repeat=size - 1):
                if (label := first + "".join(rest)) not in _FIXED:
                    yield label
        size += 1


def _gap(before: str | InputSlot, after: str | InputSlot) -> bool:
    """Whether a space parts two tokens: only labels need one."""
    return (
        isinstance(before, str)
        and isinstance(after, str)
        and before[-1].isalnum()
        and after[0].isalnum()
    )


def _spaced(parts: list[str | InputSlot]) -> list[str | InputSlot]:
    """Separate adjacent labels; every other token is one character."""
    out: list[str | InputSlot] = []
    for part in parts:
        if not part:
            continue
        if out and _gap(out[-1], part):
            out.append(" ")
        out.append(part)
    return out


def _added(before: str | InputSlot, piece: list[str | InputSlot]) -> int:
    """The characters ``piece`` adds after ``before``, spaces included."""
    size = 0
    for part in piece:
        size += len(part) + _gap(before, part)
        before = part
    return size


def _laid(
    line: _Line, fresh: Iterator[str], width: int = 0
) -> list[list[str | InputSlot]]:
    """Return ``line`` as physical lines: each frame ends one at its label.

    With ``width``, a unit past it also breaks the line, on a fresh label
    the next line starts with; a line's first unit never breaks.
    """
    head, *units = line
    assert isinstance(head, str)
    out: list[list[str | InputSlot]] = []
    current: list[str | InputSlot] = [head]
    filled = len(head)
    for at, unit in enumerate(units):
        if isinstance(unit, _Frame):
            label = next(fresh)
            piece: list[str | InputSlot] = [_INPUT, label, unit.body, label]
        else:
            piece = [unit]
        if width and at < len(units) - 1 and len(current) > 1:
            # A break label is two characters, and a label needs a space.
            room = _added(current[-1], piece) + 3
            if filled + room > width:
                label = next(fresh)
                out.append([*current, label])
                current, filled = [label], len(label)
        filled += _added(current[-1], piece)
        current += piece
        if isinstance(unit, _Frame):
            out.append(current)
            current = [piece[-1]]
            filled = len(piece[-1])
    out.append(current)
    return out


def _joined(lines: list[_Line], width: int = 0) -> TemplateLayout:
    fresh = _labels()
    parts: list[str | InputSlot] = []
    for k, line in enumerate(lines):
        for laid in _laid(line, fresh, width if k == 0 else 0):
            text = _spaced(laid)
            parts += ["\n", *text] if parts else text
    return layout_fragments(tuple(parts))


def _broken(lookup: _Lookup, width: int = 0) -> TemplateLayout:
    """Lay ``lookup`` out, its first line broken at ``width`` chars (0: never).

    It breaks on a fresh label that the next line starts with; no block spans
    one, and the current register carries over.
    """
    units, default, more = lookup
    return _joined([["st", *units, default], *more], width)


def _counted(truth_table: str, essential: list[int], n: int) -> list[TemplateLayout]:
    """Return the program testing a count of the ``essential`` inputs, if any.

    An input adds 1 to both registers, so they end at the count with no
    doubling; an ignored one is set back as in :func:`_indexed`, from 1 if
    it may come between others (``+!+`` first).
    """
    table = read_at(truth_table, essential, n)
    counts = symmetric_outputs(table, len(essential))
    if not essential or counts is None:
        return []
    kept = set(essential)
    first = min(essential)
    raised = any(i not in kept and first < i < n - 1 for i in range(n))
    units: _Line = [_RAISE] if raised else []
    ahead = False
    for i in range(n):
        if ahead:
            units.append(_COPY if raised else _ZERO)
        ahead = i not in kept
        units.append(_IGNORED if ahead else _weighed(1))
    tests = _count([_NAME[bit] for bit in counts], _NAME["0"])
    if tests:
        units += ["!*" if ahead else "*", *_number(int(raised)), *tests]
    line: _Line = ["st", *units, _NAME["0"]]
    return [_joined([line, [_HALT["1"]], [_HALT["0"]]])]


def _self_halted(layout: TemplateLayout) -> TemplateLayout:
    """Return ``layout`` with its halt line folded into the one line naming it.

    A line ending at a halt label nothing else names ends instead by zeroing
    both registers, setting the current one to the bit and naming its own
    label, which halts it.
    """
    lines = layout.source.split("\n")
    for bit, body in (("zr", "*!*"), ("on", "*!*+")):
        own = [i for i, line in enumerate(lines) if _TOKEN.findall(line)[:1] == [bit]]
        if not own:
            continue
        uses = [
            (i, line)
            for i, line in enumerate(lines)
            if i != own[0]
            for token in _TOKEN.findall(line)[1:]
            if token == bit
        ]
        if len(uses) != 1:
            continue
        i, line = uses[0]
        tokens = _TOKEN.findall(line)
        if tokens[-1] != bit or line.count(bit) != 1 or not line.endswith(bit):
            continue
        lines[i] = line[: -len(bit)].rstrip(" ") + body + tokens[0]
        del lines[own[0]]
        break
    source = "\n".join(lines)
    spans = tuple(match.span() for match in re.finditer(r"\$", source))
    return TemplateLayout(source, spans, layout.setters)


def _ends_on_b(layout: TemplateLayout) -> bool:
    """Whether ``layout`` halts with ``b`` current.

    Every row of a program halts with the same register current, so the
    all-zero row decides it.
    """
    from esolangs.languages.emblema.interpreter import _advance, _parse, _State

    lines = _parse(layout.source.replace("$", PAIR[0]))
    state: _State = (0, 0, (0, 0), 0, 0)
    while not (state[1] == len(lines[state[0]][0]) and lines[state[0]][2] == state[0]):
        state = _advance(state, lines)
    return state[3] == 1


def _on_a(layout: TemplateLayout, *, swap: bool | None = None) -> TemplateLayout:
    """Return ``layout`` ending with ``a`` current, so every table dumps alike.

    A program ending on ``b`` (``swap``, else :func:`_ends_on_b`) swaps once
    more in each halt line, before its bit: ``*!*`` becomes ``*!*!``.
    """
    if not (_ends_on_b(layout) if swap is None else swap):
        return layout
    out = []
    for line in layout.source.split("\n"):
        tokens = _TOKEN.findall(line)
        swapped = line
        if tokens[0] == tokens[-1]:
            head = line[: -len(tokens[0])]
            for body in ("*!*+", "*!*"):
                if head.endswith(body):
                    swapped = head[: -len(body)] + "*!*!" + body[3:] + tokens[0]
                    break
            else:
                raise AssertionError(f"Emblema halt line without a halt body: {line}")
        out.append(swapped)
    source = "\n".join(out)
    spans = tuple(match.span() for match in re.finditer(r"\$", source))
    return TemplateLayout(source, spans, layout.setters)


def _lookups(truth_table: str) -> list[_Lookup]:
    """Return the lookup, and those holding two and three inputs back."""
    n = _validate_truth_table(truth_table)
    lookups: list[_Lookup | None] = []
    for used in readings(truth_table, n):
        lookups.append(_lookup(truth_table, used, n))
        lookups += [
            _held_lookup(truth_table, used, n, k)
            for k in range(_HELD, _WIDE + 1)
            if n > k
        ]
    return [lookup for lookup in lookups if lookup is not None]


def emblema_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface.

    The lookups race the shared route (shared.py), which loses ties.
    """
    layouts = [*map(_broken, _lookups(request.table))]
    n = _validate_truth_table(request.table)
    both = readings(request.table, n)
    for used in both:
        layouts += _counted(request.table, used, n)
    lookup = min(layouts, key=lambda layout: len(layout.source))
    for used, halves in product(both, (False, True)):
        shared = shared_emblema(request.table, used, len(lookup.source), halves=halves)
        if shared is not None and len(shared.source) < len(lookup.source):
            lookup = shared
    return _on_a(_self_halted(lookup))


def emblema_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout over line widths."""
    default = request.template_source()
    best, chosen = balance_score(default.source), None
    lookups = _lookups(request.table)
    # Line breaks move no command, so a lookup ends on one register at every width.
    swaps = [_ends_on_b(_broken(lookup)) for lookup in lookups]
    width = 1
    # A line past the best side cannot shorten it.
    while width <= best[0]:
        for lookup, swap in zip(lookups, swaps, strict=True):
            layout = _on_a(_broken(lookup, width), swap=swap)
            if (score := balance_score(layout.source)) < best:
                best, chosen = score, layout
        width += 1
    return default if chosen is None else chosen
