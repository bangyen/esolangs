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

The template races a shared route (shared.py), one line a level holding
4 times the subtable index, taken where strictly shorter.

Size:
    Theta(T): 1 char a row, 2 more a non-default row
    ([ablations.halved_index]); n=4 parity: 89 chars,
    n=10 parity: 563 chars by the shared route (2,155 by the lookup).
    The shared route is poly n on narrow tables (mod3_narrow n=16:
    1,402 chars against the lookup's 174,912).
"""

from math import isqrt

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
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


def _layout(truth_table: str, width: int = 0) -> TemplateLayout:
    """Lay the program out on lines of at most ``width`` chars (0: one line).

    A break ends a line on a fresh label that the next line starts with: no
    block spans one, and every mid-line label names a halt line.  The index
    is built, and the rows counted, in ``a``, so a reading that makes ``a``
    current at each line start answers alike.
    """
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    table = read_at(truth_table, essential, n)
    m = len(essential)
    units: list[str | InputSlot] = ["+"]
    kept = set(essential)
    for i in range(n):
        if i in kept:
            units += [_DOUBLE, _INPUT]
        else:
            units += ["!", _INPUT, "*!"]
    ones = table.count("1")
    default = (
        "1" if 2 * ones > len(table) else "0" if 2 * ones < len(table) else table[-1]
    )
    last = len(table)
    while last and table[last - 1] == default:
        last -= 1
    if last:
        half = 1 << (m - 1)
        doubled = ["+", *[_DOUBLE] * (m - 1)]
        short = half <= sum(map(len, doubled))
        units += [_HALVE, "*", *(["+"] * half if short else doubled)]
    for row, bit in enumerate(table[:last]):
        if bit != default:
            units.append(_NAME[bit])
        if row < last - 1:
            units.append("+")
    lines: list[list[str | InputSlot]] = [["st"]]
    size = 2
    for unit in units:
        label = f"c{len(lines) - 1}"
        end = len(unit) + len(label) + 1
        if width and len(lines[-1]) > 1 and size + end > width:
            lines[-1].append(label)
            lines.append([label])
            size = len(label)
        lines[-1].append(unit)
        size += len(unit)
    lines[-1].append(_NAME[default])
    used = {default, *table[:last]}
    rows: list[list[str | InputSlot]] = [*map(_spaced, lines)]
    rows += [[str(_HALT[bit])] for bit in "10" if bit in used]
    parts: list[str | InputSlot] = []
    for text in rows:
        parts += ["\n", *text] if parts else text
    return layout_fragments(tuple(parts))


def _spaced(parts: list[str | InputSlot]) -> list[str | InputSlot]:
    """Separate adjacent labels; every other token is one character."""
    out: list[str | InputSlot] = []
    for part in parts:
        if not part:
            continue
        prev = out[-1] if out else None
        if (
            isinstance(prev, str)
            and isinstance(part, str)
            and prev[-1].isalnum()
            and part[0].isalnum()
        ):
            out.append(" ")
        out.append(part)
    return out


def emblema_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface.

    The lookup races the shared route (shared.py) and keeps ties.
    """
    lookup = _layout(request.table)
    shared = shared_emblema(request.table, len(lookup.source))
    if shared is not None and len(shared.source) < len(lookup.source):
        return shared
    return lookup


def emblema_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout over line widths from the longest unit up."""
    best = request.template_source()
    for width in range(16, max(16, isqrt(4 * len(best.source)) + 1) + 1):
        layout = _layout(request.table, width)
        if balance_score(layout.source) < balance_score(best.source):
            best = layout
    return best
