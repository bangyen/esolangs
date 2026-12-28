"""Emblema template: an index built by doubling, then counted equality jumps.

The first line builds an index in one register from the essential inputs,
each ``!!`` (0) or ``++`` (1) after ``{+}``, a block that increments the
register it counts and so doubles it.  A ``+`` after the first essential
input keeps the register above 0 at every block: with m >= 2 essential inputs
the index is 2^(m-1) + 2 row (one leads with ``+``: 2 + 2 row).
An ignored input is added to the other register and zeroed, ``!$*!``.
``{!+!r}`` then leaves half the index, 2^(m-2) + row, in the other
register: ``r`` counts each pass twice.  The index register is zeroed and
raised to that offset (1 for one input) by ``+`` runs or by doubling
``+{+}...{+}``, whichever is shorter.  Each row then tests: a row that
answers 1 names that halt line, taken when the registers are equal, and ``+``
moves the count to the next row.  An index that no jump catches ends on the
halt line of 0.  A halt line leaves both registers at its bit, ``on*+!*+on``
or ``zr*!*zr``, so the answer does not depend on which register ``!`` makes
current.

The last two or three inputs can be held back until after the count, so that a
test names 4 or 8 answers ([ablations.held_inputs]).  Each distinct cell of
answers has a line that puts ``a`` ahead of ``b`` by its place in a de Bruijn
sequence, one step and then the line of the place before.  One shared line adds
the held inputs' row and counts ``b`` up along the sequence.  With three held,
a raced route reads the cycle's two halves interleaved, entering each cell's
chain by a line that doubles ``b`` and adds 0 to 3 (:func:`_interleaved_lines`).

The template races a shared route (shared.py), one line a level, taken where
strictly shorter.  It may test two numbers' bits in step.

Whatever ships folds a halt line into the one line ending at it, which
zeroes or sets both registers and names its own label, so it halts
(:func:`_self_halted`).

A table symmetric in its essential inputs needs no index: the inputs
themselves leave twice their count in ``a``, and ``b`` climbs by ``++``
past a test a count (:func:`_counted`).

Size:
    Theta(T): 3 chars a test, of 4 rows with two inputs held or 8 with three;
    n=4 parity: 36 chars, n=10 parity: 66 chars by the count.  The shared route
    is poly n on narrow tables.
"""

import re
import string
from bisect import bisect_right
from collections.abc import Callable
from itertools import accumulate, pairwise, product
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import de_bruijn, symmetric_outputs
from esolangs.generation.projection import read_at, readings
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.token_balance import rendered_side
from esolangs.generation.wrap import balance_score
from esolangs.languages.emblema.descriptor import PAIR
from esolangs.languages.emblema.shared import number, shared_emblema

_INPUT = InputSlot(2, PAIR)
#: A block over the current register that increments it: twice it, in place.
_DOUBLE = "{+}"
#: Put half the current register, which is even, in the other.
_HALVE = "{!+!r}"
_NAME = {"0": "zr", "1": "on"}
_HALT = {"0": "zr*!*zr", "1": "on*+!*+on"}
#: The inputs a held lookup reads after its count.
_HELD = 2
#: The most held back: four would need labels for 65,536 cells.
_WIDE = 3
_TOKEN = re.compile(r"[A-Za-z0-9]+|\S")

type _Line = list[str | InputSlot]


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


def _indexed(essential: list[int], inputs: int) -> _Line:
    """Return the units leaving the index ``2^(m-1) + 2 row`` in ``a``.

    From two inputs on, the first is read before the ``+``, so it is doubled
    once fewer; with one input the ``+`` leads and the index is ``2 + 2 row``.
    """
    first = min(essential) if len(essential) >= 2 else None
    units: _Line = [] if first is not None else ["+"]
    kept = set(essential)
    for i in range(inputs):
        if i == first:
            units += [_INPUT, "+"]
        else:
            units += [_DOUBLE, _INPUT] if i in kept else ["!", _INPUT, "*!"]
    return units


def _tested(units: _Line, names: list[str], default: str) -> _Line:
    """Halve the index into ``b`` and count ``a`` up to it, a name a row."""
    if not (tests := _count(names, default)):
        return units
    # The index's offset, as _indexed leaves it: a quarter of the rows from
    # two inputs on, else half.
    offset = re.findall(
        r"\{\+\}|\+", number(len(names) // (4 if len(names) >= 4 else 2))
    )
    return [*units, _HALVE, "*", *offset, *tests]


def _lookup(truth_table: str, essential: list[int], n: int) -> _Lookup:
    """Return the lookup with a test a row."""
    table = read_at(truth_table, essential, n)
    if not essential:
        # The halt line sets both registers, whatever the inputs left.
        return _Lookup([_INPUT] * n, _NAME[table], [[_HALT[table]]])
    units = _indexed(essential, n)
    units = _tested(units, [_NAME[bit] for bit in table], _NAME["0"])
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


def _joined(lines: list[_Line]) -> TemplateLayout:
    parts: _Line = []
    for text in map(_spaced, lines):
        parts += ["\n", *text] if parts else text
    return layout_fragments(tuple(parts))


def _broken(lookup: _Lookup, width: int = 0) -> TemplateLayout:
    """Lay ``lookup`` out, its first line broken at ``width`` chars (0: never).

    It breaks on a fresh label that the next line starts with; no block spans
    one.  A break inside an ignored input's ``!$*!`` starts a line with ``b``
    current, which is right because the current register carries over.
    """
    units, default, more = lookup
    lines: list[_Line] = [["st"]]
    filled = 2
    for unit in units:
        label = f"c{len(lines) - 1}"
        end = len(unit) + len(label) + 1
        if width and len(lines[-1]) > 1 and filled + end > width:
            lines[-1].append(label)
            lines.append([label])
            filled = len(label)
        lines[-1].append(unit)
        filled += len(unit)
    lines[-1].append(default)
    lines += more
    return _joined(lines)


def _gap(before: str | InputSlot, after: str | InputSlot) -> bool:
    """Whether a space parts two tokens: only labels need one."""
    return (
        isinstance(before, str)
        and isinstance(after, str)
        and before[-1].isalnum()
        and after[0].isalnum()
    )


class _Ruler:
    """Scores :func:`_broken` at any width from running totals, building nothing."""

    def __init__(self, lookup: _Lookup) -> None:
        self.units, self.default, more = lookup
        self.ends = [0, *accumulate(map(len, self.units))]
        gaps = accumulate(_gap(*pair) for pair in pairwise(self.units))
        #: Characters and spaces before each unit's own.
        self.spaced = [
            end + gap for end, gap in zip(self.ends, [0, 0, *gaps], strict=False)
        ]
        self.more = [sum(map(len, _spaced(line))) for line in more]

    def score(self, width: int) -> tuple[int, int, int]:
        """Return the balance score at ``width``."""
        units, ends, count = self.units, self.ends, len(self.units)
        widths: list[int] = []
        at, start = 0, "st"
        while True:
            label = f"c{len(widths)}"
            # The first unit past the width breaks, but never a line's first.
            room = width - len(start) - len(label) - 1 + ends[at]
            stop = max(at + 1, bisect_right(ends, room) - 1)
            finish = label if stop < count else self.default
            stop = min(stop, count)
            size = self.spaced[stop] - self.spaced[at] - self._joint(at)
            size += len(start) + _gap(start, units[at])
            widths.append(size + _gap(units[stop - 1], finish) + len(finish))
            if stop == count:
                break
            at, start = stop, label
        widths += self.more
        widest = max(widths)
        length = sum(widths) + len(widths) - 1
        return rendered_side(widest, len(widths)), length, widest

    def _joint(self, at: int) -> bool:
        """Whether a space came before unit ``at`` when nothing broke there."""
        return at > 0 and _gap(self.units[at - 1], self.units[at])


def _counted(truth_table: str, essential: list[int], n: int) -> list[TemplateLayout]:
    """Return the program testing twice a count of the ``essential`` inputs, if any.

    An input is ``!!`` or ``++``, so ``a`` ends at twice the count with no
    doubling; an ignored one lands in ``b`` and is zeroed.  ``!`` then makes
    ``b`` current (middle band at n=12: 1,965 -> 74 chars,
    2026-12-26).
    """
    table = read_at(truth_table, essential, n)
    counts = symmetric_outputs(table, len(essential))
    if not essential or counts is None:
        return []
    line: _Line = ["st"]
    for i in range(n):
        line += [_INPUT] if i in essential else ["!", _INPUT, "*!"]
    line.append("!")
    for unit in _count([_NAME[bit] for bit in counts], _NAME["0"]):
        line.append("++" if unit == "+" else unit)
    return [_joined([[*line, _NAME["0"]], [_HALT["1"]], [_HALT["0"]]])]


def _held_lines(cells: dict[str, str], default: str, held: int) -> list[_Line]:
    """Return each cell's line, the shared one and the halt lines.

    A cell is met where ``a = b``, and its line puts ``a`` ahead by the cell's
    place in a sequence of answers: it adds the steps down to the next cell met
    and goes on there.  The default is met anywhere, so its line first sets both
    registers to 1.  The shared line doubles both as it adds the held inputs to
    ``a``, so ``b`` then meets it after two steps an answer.
    """
    word = 1 << held
    # With three inputs held a place is two answers, and the second copy, an
    # odd number of answers on, puts each word at an even one.
    cycle = de_bruijn(word)[: 1 << word]
    step = 1 << (held - _HELD)
    sequence = cycle * 2 if step == 1 else cycle + "0" + cycle * 2
    starts = range(0, len(sequence), step)
    found = {sequence[at : at + word]: at // step for at in reversed(starts)}
    places = {name: found[cell] for name, cell in cells.items()}
    lines: list[_Line] = []
    below, floor = "zz", 0
    for name in sorted(places, key=places.__getitem__):
        rise = "+" * (places[name] - floor)
        if name == default:
            lines.append([name, "*+!*+!" + rise, below])
        else:
            lines.append([name, rise, below])
            below, floor = name, places[name]
    answers = sequence[: max(places.values()) * step + word]
    end = _NAME[answers[-1]]
    tests = _count([_NAME[bit] for bit in answers], end)
    shared: _Line = ["zz", _INPUT]
    for _ in range(held - 1):
        shared += [_DOUBLE, _INPUT]
    shared += ["!", _DOUBLE * (held - 1)]
    lines.append([*shared, *("++" if unit == "+" else unit for unit in tests), end])
    return lines + [[_HALT[bit]] for bit in "10" if bit in answers]


def _interleaved_lines(cells: dict[str, str], default: str, held: int) -> list[_Line]:
    """Return three held inputs' lines over two halves of the cycle, interleaved.

    A word is read at stride 2, so place ``s`` holds the word at ``s // 2`` of
    the order-8 de Bruijn cycle's half ``s % 2`` (270 places).  Each cell's
    chain ends in one of four entry lines that double ``b`` and add ``c`` =
    0..3, so a chain of places ``4P - c`` leaves ``a`` ahead by ``s + 2 row``
    for any place ``s``, and the shared line counts ``b`` by one a place.
    """
    word = 1 << held
    cycle = de_bruijn(word)[: 1 << word]
    wrapped = cycle + cycle[: word - 1]
    half = 1 << (word - 1)
    places: dict[str, int] = {}
    for name, cell in cells.items():
        at = wrapped.index(cell)
        places[name] = 2 * (at % half) + at // half
    answers = ["0"] * (max(places.values()) + 2 * word - 1)
    for name, at in places.items():
        answers[at : at + 2 * word : 2] = cells[name]
    lines: list[_Line] = []
    for add in range(4):
        chain = sorted(
            (name for name, at in places.items() if -at % 4 == add),
            key=places.__getitem__,
        )
        if not chain:
            continue
        below, floor = f"x{add}", 0
        for name in chain:
            level = (places[name] + add) // 4
            rise = "+" * (level - floor)
            if name == default:
                lines.append([name, "*+!*+!" + rise, below])
            else:
                lines.append([name, rise, below])
                below, floor = name, level
        lines.append([f"x{add}", "!" + _DOUBLE * 2 + "+" * add + "!", "zz"])
    end = _NAME[answers[-1]]
    tests = _count([_NAME[bit] for bit in answers], end)
    shared: _Line = ["zz", _INPUT, _DOUBLE, _INPUT, _DOUBLE, _INPUT, "!"]
    lines.append([*shared, *tests, end])
    return lines + [[_HALT[bit]] for bit in "10" if bit in answers]


def _interleaved(truth_table: str) -> list[_Lookup]:
    """Return the three-held lookups entering by doubling lines, one a reading.

    Raced after the rest, they win only where strictly shorter: ~960 chars a
    program at n=14 and nothing below ([ablations.interleaved_halves_20261227]).
    """
    n = _validate_truth_table(truth_table)
    if _WIDE < 3 or n <= 3:
        return []
    found = (
        _held_lookup(truth_table, used, n, 3, _interleaved_lines)
        for used in readings(truth_table, n)
    )
    return [lookup for lookup in found if lookup is not None]


def _self_halted(layout: TemplateLayout) -> TemplateLayout:
    """Return ``layout`` with its halt line folded into the one line naming it.

    A line ending at a halt label nothing else names ends instead by setting
    both registers to the bit and naming its own label, which halts it.
    """
    lines = layout.source.split("\n")
    for bit, body in (("zr", "*!*"), ("on", "*+!*+")):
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
    spans = tuple(match.span() for match in re.finditer(r"\$\$", source))
    return TemplateLayout(source, spans, layout.setters)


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
    for layout in map(_broken, _interleaved(request.table)):
        if len(layout.source) < len(lookup.source):
            lookup = layout
    return _self_halted(lookup)


def emblema_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout over line widths."""
    default = request.template_source()
    best, chosen = balance_score(default.source), None
    rulers = [(_Ruler(lookup), lookup) for lookup in _lookups(request.table)]
    width = 1
    # A line past the best side cannot shorten it.
    while width <= best[0]:
        for ruler, lookup in rulers:
            if (score := ruler.score(width)) < best:
                best, chosen = score, (lookup, width)
        width += 1
    return default if chosen is None else _broken(*chosen)
