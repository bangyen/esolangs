"""Emblema template: an index built by doubling, then counted equality jumps.

The first line builds an index in one register from the essential inputs,
each ``!!`` (0) or ``++`` (1) after ``{+}``, a block that increments the
register it counts and so doubles it.  A leading ``+`` keeps the register
above 0 at every block: with m essential inputs the index is 2^m + 2 row.
An ignored input is added to the other register and zeroed, ``!$*!``.
One ``!`` then makes the other register, 0, current, and it is raised to
the 2^m offset by ``+`` runs or by doubling ``+{+}...{+}``, whichever is
shorter.  Each row then tests:
a row whose bit is not the line's default names its bit's halt line, taken
when the registers are equal, and ``++`` moves the count to the next row.
Rows after the last such row are dropped, and an index that no jump catches
is a default row: the line ends on the default bit's halt line, the
majority bit.  A halt line leaves both registers at its bit, ``on*+!*+on``
or ``zr*!*zr``, so the answer does not depend on which register ``!`` makes
current.

The template races a shared route (shared.py), one line a level holding
4 times the subtable index, taken where strictly shorter.

Size:
    Theta(T): 2 chars a row, 2 more a non-default row; n=4 parity: 102 chars,
    n=10 parity: 563 chars by the shared route (3,174 by the lookup).
    The shared route is poly n on narrow tables (mod3_narrow n=16:
    1,402 chars against the lookup's 174,912).
"""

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
_NAME = {"0": "zr", "1": "on"}
_HALT = {"0": "zr*!*zr", "1": "on*+!*+on"}


def emblema(truth_table: str) -> str:
    """Return a template whose halt leaves both registers at the answer."""
    return _layout(truth_table).source


def _layout(truth_table: str, width: int = 0) -> TemplateLayout:
    """Lay the program out on lines of at most ``width`` chars (0: one line).

    A break ends a line on a fresh label that the next line starts with: no
    block spans one, and every mid-line label names a halt line.  Past the
    counting ``!`` a break also swaps back before it and again after it, so
    a reading that makes ``a`` current at each line start still counts in
    the other register.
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
    counting = len(units) + 1
    if last:
        # The other register, 0, becomes current and counts to the offset.
        units.append("!")
        if 1 << m <= 1 + len(_DOUBLE) * m:
            units += ["+"] * (1 << m)
        else:
            units += ["+", *[_DOUBLE] * m]
    for row, bit in enumerate(table[:last]):
        if bit != default:
            units.append(_NAME[bit])
        if row < last - 1:
            units.append("++")
    lines: list[list[str | InputSlot]] = [["st"]]
    size = 2
    for at, unit in enumerate(units):
        label = f"c{len(lines) - 1}"
        swap = "!" if last and at >= counting else ""
        end = len(unit) + len(swap) + len(label) + 1
        if width and len(lines[-1]) > 1 and size + end > width:
            lines[-1] += [swap, label]
            lines.append([label, swap])
            size = len(label) + len(swap)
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
    shared = shared_emblema(request.table)
    if shared is not None and len(shared.source) < len(lookup.source):
        return shared
    return lookup


def emblema_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout over line widths from the longest unit up."""
    best = request.template_source()
    length = len(best.source)
    for width in range(16, length):
        layout = _layout(request.table, width)
        if balance_score(layout.source) < balance_score(best.source):
            best = layout
        if width * width > 4 * length:
            break
    return best
