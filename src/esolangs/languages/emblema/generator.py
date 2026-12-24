"""Emblema template: an index built by doubling, then counted equality jumps.

The first line builds an index in one register from the essential inputs,
each ``!!`` (0) or ``++`` (1) after ``{+}``, a block that increments the
register it counts and so doubles it.  A leading ``+`` keeps the register
above 0 at every block: with m essential inputs the index is 2^m + 2 row.
An ignored input is added to the other register and zeroed, ``!$*!``.
``{!+!r}`` then leaves half the index, 2^(m-1) + row, in the other
register: ``r`` counts each pass twice.  The index register is zeroed and
raised to the 2^(m-1) offset by ``+`` runs or by doubling ``+{+}...{+}``,
whichever is shorter.  Each row then tests:
a row whose bit is not the line's default names its bit's halt line, taken
when the registers are equal, and ``+`` moves the count to the next row.
Rows after the last such row are dropped, and an index that no jump catches
is a default row: the line ends on the default bit's halt line, the
majority bit.  A halt line leaves both registers at its bit, ``on*+!*+on``
or ``zr*!*zr``, so the answer does not depend on which register ``!`` makes
current.

The last 1 to 3 inputs can be held back until after the count, so that a
test names 2, 4 or 8 answers ([ablations.held_inputs]).  Each distinct cell
of answers has a line that puts its place in a de Bruijn sequence in ``a``.
One shared line adds the held inputs' row to it in the same way and counts
along the sequence.

Reversed ([ablations.reversed_count]).  The index register is instead
raised to the last row's index, 2^(m-1) + 2^m - 1, and ``!`` makes the row
register current, so the count climbs from the row: test k catches row
T-1-k.  AND, whose one 1 is the last row, needs one test, not 2^m.

The template races a shared route (shared.py), one line a level holding
4 times the subtable index, taken where strictly shorter.

Where the leading inputs leave only two tables, the first line counts to
which and jumps to a line that sets the index as if that bit were the next
line's first input (:func:`_split`): n=12 random xor halves 538 chars against
2,533.

A table symmetric in its essential inputs needs no index: the inputs
themselves leave twice their count in ``a``, and ``b`` climbs by ``++``
past a test a count (:func:`_counted`).  Inputs that interchange only
within classes count by a weight a class, into one register or, for two
classes, one each.

Size:
    Theta(T): 3 chars a test, of 2^h rows with h inputs held; n=4 parity:
    42 chars, n=10 parity: 72 chars by the count (563 by the shared route).
    The shared route is poly n on narrow tables (narrow_automaton(16, 4, 1):
    1,579 chars against the lookup's 15,844).
"""

import re
import string
from bisect import bisect_right
from collections import Counter
from itertools import accumulate, pairwise
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import de_bruijn, symmetric_outputs
from esolangs.generation.projection import (
    counted_lookups,
    essential_inputs,
    input_weights,
    read_at,
    signed_sum,
    split_tables,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.token_balance import rendered_side
from esolangs.generation.wrap import balance_score
from esolangs.languages.emblema.descriptor import PAIR
from esolangs.languages.emblema.shared import shared_emblema

_INPUT = InputSlot(2, PAIR)
#: A block over the current register that increments it: twice it, in place.
_DOUBLE = "{+}"
#: Put half the current register, which is even, in the other.
_HALVE = "{!+!r}"
_NAME = {"0": "zr", "1": "on"}
_HALT = {"0": "zr*!*zr", "1": "on*+!*+on"}


#: Labels for cells; the other lines' are lower case.
_CELLS = [a + b for a in "ABCDE" for b in string.ascii_letters]

type _Line = list[str | InputSlot]


def _number(value: int) -> str:
    """Raise the current register from 0, by ``+`` or by doubling."""
    if not value:
        return ""
    doubled = "+" + "".join(_DOUBLE + "+" * int(bit) for bit in f"{value:b}"[1:])
    return min("+" * value, doubled, key=len)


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


def _lookup(
    truth_table: str, held: int = 0, *, reverse: bool = False
) -> _Lookup | None:
    """Return the lookup, its last ``held`` inputs read after the count.

    ``reverse`` raises ``a`` to the last row's index and counts the row
    register, ``b``, up to it, so test k catches row T-1-k.

    None if no input before those is essential.
    """
    n = _validate_truth_table(truth_table)
    lead = n - held
    size = 1 << held
    texts = [truth_table[at : at + size] for at in range(0, 1 << n, size)]
    # A cell is a character, so a row of cells is a table of ``lead`` inputs.
    codes = {text: chr(i) for i, text in enumerate(dict.fromkeys(texts))}
    coded = "".join(map(codes.__getitem__, texts))
    essential = essential_inputs(coded, lead)
    table = read_at(coded, essential, lead)
    m = len(essential)
    if held and not m:
        return None
    order = table[::-1] if reverse else table
    uses = Counter(order)
    default = max(uses, key=lambda code: (uses[code], code == order[-1]))
    cells = {code: text for text, code in codes.items()}
    names = {
        code: _CELLS[ord(code)] if held else _NAME[text] for code, text in cells.items()
    }
    units: _Line = ["+"]
    kept = set(essential)
    for i in range(lead):
        units += [_DOUBLE, _INPUT] if i in kept else ["!", _INPUT, "*!"]
    if tests := _count([names[code] for code in order], names[default]):
        target = (1 << (m - 1)) + (len(table) - 1 if reverse else 0)
        offset = re.findall(r"\{\+\}|\+", _number(target))
        # Every later line compares a = b or acts on the current register,
        # so counting b instead of a needs only the one swap.
        units += [_HALVE, "*", *offset, *["!"] * reverse, *tests]
    more: list[_Line] = []
    answers = set(cells.values())
    if held:
        more, answers = _held_lines({names[c]: cells[c] for c in cells}, held)
    more += [[_HALT[bit]] for bit in "10" if bit in answers]
    return _Lookup(units, names[default], more)


def _broken(lookup: _Lookup, width: int = 0) -> TemplateLayout:
    """Lay ``lookup`` out, its first line broken at ``width`` chars (0: never).

    It breaks on a fresh label that the next line starts with; no block spans
    one.  Every line starts with ``a`` current, so a reading that makes it so
    at each line start answers alike.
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
    parts: _Line = []
    for text in map(_spaced, lines):
        parts += ["\n", *text] if parts else text
    return layout_fragments(tuple(parts))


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


def _indexed(
    units: _Line, table: str, names: dict[str, str], *, reverse: bool
) -> _Line:
    """Finish a line that reads ``table``'s index with a test an entry.

    ``units`` leaves ``2^m + 2 row`` in ``a``, ``m`` inputs in ``table``.
    """
    order = table[::-1] if reverse else table
    default = max("01", key=lambda bit: (order.count(bit), bit == order[-1]))
    target = len(table) // 2 + (len(table) - 1 if reverse else 0)
    offset = re.findall(r"\{\+\}|\+", _number(target))
    tests = _count([names[bit] for bit in order], names[default])
    swap = ["!"] * reverse
    return [*units, _HALVE, "*", *offset, *swap, *tests, names[default]]


def _reading(table: str, inputs: int) -> tuple[_Line, str]:
    """Return the reads of ``inputs`` inputs, and ``table`` over those it reads."""
    essential = essential_inputs(table, inputs)
    units: _Line = []
    for i in range(inputs):
        units += [_DOUBLE, _INPUT] if i in essential else ["!", _INPUT, "*!"]
    return units, read_at(table, essential, inputs)


def _split(truth_table: str, n: int) -> list[TemplateLayout]:
    """Return the two-count programs: a bit's table, then the rest's with it.

    The first line's jumps go to ``bz`` or ``bo``, which zero both registers
    and leave ``a`` at 2 or 4, the index of a first input of 0 or 1.
    """
    layouts = []
    for m, bits, joined in split_tables(truth_table, n):
        units, table = _reading(bits, m)
        first: _Line = ["st", "+", *units]
        first = _indexed(first, table, {"0": "bz", "1": "bo"}, reverse=False)
        essential = essential_inputs(joined, n - m + 1)
        table = read_at(joined, essential, n - m + 1)
        units = []
        for i in range(1, n - m + 1):
            units += [_DOUBLE, _INPUT] if i in essential else ["!", _INPUT, "*!"]
        for reverse in (False, True):
            lines: list[_Line] = [first]
            lines += [["bz", "*!*!", "++", "tt"], ["bo", "*!*!", "++++", "tt"]]
            lines.append(_indexed(["tt", *units], table, _NAME, reverse=reverse))
            lines += [[_HALT["1"]], [_HALT["0"]]]
            parts: _Line = []
            for text in map(_spaced, lines):
                parts += ["\n", *text] if parts else text
            layouts.append(layout_fragments(tuple(parts)))
    return layouts


def _counted(truth_table: str) -> list[TemplateLayout]:
    """Return the programs testing twice a count of the essential inputs.

    Symmetric: an input is ``!!`` or ``++``, so ``a`` ends at twice the count
    with no doubling; an ignored one lands in ``b`` and is zeroed.  ``!``
    then makes ``b`` current (middle band at n=12: 1,965 -> 74 chars).

    Symmetric within classes (:func:`counted_lookups`): the index has a
    weight a class.  An input of weight w > 1 is read into ``b`` over a
    ``+``, and ``{!`` w ``+`` ``!}`` adds w(1 + 2 bit) to ``a``; ``b`` then
    starts at those w's.  Two classes with none ignored also race one
    register each: ``+{!`` w ``+`` ``!}`` on the heavy class in ``a`` leaves
    twice the index plus w in ``b``, and ``a`` restarts at w (two equal
    classes at n=12: 1,757 -> 205 chars).
    """
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    if not essential:
        return []
    counts = symmetric_outputs(read_at(truth_table, essential, n), len(essential))
    if counts is not None:
        kept = set(essential)
        line: _Line = ["st"]
        for i in range(n):
            line += [_INPUT] if i in kept else ["!", _INPUT, "*!"]
        return [_tested([*line, "!"], counts)]
    layouts = []
    lookup = input_weights(truth_table, n, essential=essential)
    signed = signed_sum(read_at(truth_table, essential, n), len(essential))
    if signed is not None and signed.low and len(essential) == n:
        signs, low, answers = signed
        if max(map(abs, signs)) == 1:
            # ``b`` counts the inputs of weight -1, and ``a`` leads by them all.
            line, on_a = ["st", "+" * (-2 * low)], True
            for weight in signs:
                if (weight > 0) != on_a:
                    line.append("!")
                    on_a = not on_a
                line.append(_INPUT)
            layouts.append(_tested([*line, "!" * on_a], answers))
    for weights, answers in counted_lookups(lookup):
        line = ["st"]
        for weight in weights:
            if weight > 1:
                line += ["!+", _INPUT, "{!", "+" * weight, "!}", "*!"]
            else:
                line += [_INPUT] if weight else ["!", _INPUT, "*!"]
        start = sum(weight for weight in weights if weight > 1)
        layouts.append(_tested([*line, "!", "+" * start], answers))
        if 0 not in weights and len(set(weights)) == 2:
            heavy = max(weights)
            line, on_a = ["st"], True
            for weight in weights:
                if (weight == heavy) != on_a:
                    line.append("!")
                    on_a = not on_a
                line.append(_INPUT)
            line += ["!"] * (not on_a)
            line += ["+", "{!", "+" * heavy, "!}", "*", "+" * heavy]
            layouts.append(_tested(line, answers))
    return layouts


def _tested(line: _Line, answers: str) -> TemplateLayout:
    """Finish ``line`` with a test an answer, two apart, and the halt lines."""
    default = max("01", key=lambda bit: (answers.count(bit), bit == answers[-1]))
    for unit in _count([_NAME[bit] for bit in answers], _NAME[default]):
        line.append("++" if unit == "+" else unit)
    line.append(_NAME[default])
    lines: list[_Line] = [line, [_HALT["1"]], [_HALT["0"]]]
    parts: _Line = []
    for text in map(_spaced, lines):
        parts += ["\n", *text] if parts else text
    return layout_fragments(tuple(parts))


def _held_lines(cells: dict[str, str], held: int) -> tuple[list[_Line], set[str]]:
    """Return each cell's line and the shared one, and the answers they name.

    A cell's line zeroes ``a``, which the count left at the index, and raises
    it to the cell's place in a de Bruijn sequence.  The shared line adds the
    held inputs' row and counts ``b`` along the sequence.  With 256 cells, the
    16 lines of a place's low four bits are shared too.
    """
    sequence = de_bruijn(1 << held)
    places = {name: sequence.index(cell) for name, cell in cells.items()}
    start = max(1, (1 << held) // 4)
    lines: list[_Line] = []
    if held < 3:
        lines += [[name, "*", _number(at), "zz"] for name, at in places.items()]
    else:
        # A block needs its register above 0, so the high part is one more.
        start += 16
        lines += [
            [name, "*", _number(at // 16 + 1), f"d{at % 16:x}"]
            for name, at in places.items()
        ]
        lines += [
            [f"d{low:x}", _DOUBLE * 4, "+" * low, "zz"]
            for low in sorted({at % 16 for at in places.values()})
        ]
    # The index is even before it is halved: one held input needs a ``+``.
    shared: _Line = ["zz", "!*+", "+" * (held == 1), _INPUT]
    shared += [_DOUBLE, _INPUT] * (held - 1)
    answers = sequence[: max(places.values()) + (1 << held)]
    end = _NAME[answers[-1]]
    tests = _count([_NAME[bit] for bit in answers], end)
    lines.append([*shared, _HALVE, "*", _number(start), *tests, end])
    return lines, set(answers)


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
    """The lookup holding 0 to 3 inputs back, counting rows either way."""
    n = _validate_truth_table(truth_table)
    lookups = [
        _lookup(truth_table, held, reverse=reverse)
        for reverse in (False, True)
        for held in range(min(n, 4))
    ]
    return [lookup for lookup in lookups if lookup is not None]


def emblema_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface.

    The lookups race the shared route (shared.py), which loses ties.
    """
    layouts = [*map(_broken, _lookups(request.table))]
    layouts += _counted(request.table)
    layouts += _split(request.table, _validate_truth_table(request.table))
    lookup = min(layouts, key=lambda layout: len(layout.source))
    shared = shared_emblema(request.table, len(lookup.source))
    if shared is not None and len(shared.source) < len(lookup.source):
        return shared
    return lookup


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
