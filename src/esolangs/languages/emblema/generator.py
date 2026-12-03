"""Emblema template: an index built by doubling, then counted equality jumps.

The first line builds an index in one register from the essential inputs,
each ``!!`` (0) or ``++`` (1): the first adds before a leading ``+``, every
later one follows the doubling block ``{!++!}*!``, which moves twice the
current register into the other and makes it current.  With m essential
inputs the index is 2^(m-1) + 2 row (2 + 2 row for m = 1), never 0 at a
block.  An ignored input is added to the other register and zeroed,
``!$*!``.  One ``!`` then makes the other register, 0, current; it counts up
by two past the 2^(m-1) - 2 offset, and after each ``++`` a row whose bit is
not the line's default jumps, when the registers are equal, to the halt line
of its bit.  Rows after the last such row are dropped, and an index that no
jump catches is a default row: the line ends on the default bit's halt line,
the majority bit.  A halt line leaves both registers at its bit,
``on*+!*+on`` or ``zr*!*zr``, so the answer does not depend on which
register ``!`` makes current.

Size:
    At most 2^(m-1) + 4 * 2^m chars after the inputs; n=4 parity: 109 chars,
    n=10 parity: 3,697 chars.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.emblema.descriptor import PAIR

_INPUT = InputSlot(2, PAIR)
#: Twice the current register into the other, which becomes current.
_DOUBLE = "{!++!}*!"
_NAME = {"0": "zr", "1": "on"}
_HALT = {"0": "zr*!*zr", "1": "on*+!*+on"}


def emblema(truth_table: str) -> str:
    """Return a template whose halt leaves both registers at the answer."""
    return _layout(truth_table).source


def _layout(truth_table: str, width: int = 0) -> TemplateLayout:
    """Lay the program out on lines of at most ``width`` chars (0: one line).

    A break ends a line on a fresh label that the next line starts with: no
    block spans one, and every mid-line label names a halt line.
    """
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    table = read_at(truth_table, essential, n)
    m = len(essential)
    units: list[str | InputSlot] = []
    first = essential[0] if m >= 2 else None
    if first is None:
        units.append("+")
    kept = set(essential)
    for i in range(n):
        if i == first:
            units += [_INPUT, "+"]
        elif i in kept:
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
        # The other register, 0, becomes current and counts toward the index.
        units += ["!", *["+"] * ((1 << (m - 1) if m >= 2 else 2) - 2)]
    units += ["++" if bit == default else "++" + _NAME[bit] for bit in table[:last]]
    lines: list[list[str | InputSlot]] = [["st"]]
    size = 2
    for unit in units:
        label = f"c{len(lines) - 1}"
        if width and len(lines[-1]) > 1 and size + len(unit) + len(label) + 1 > width:
            lines[-1].append(label)
            lines.append([label])
            size = len(label)
        lines[-1].append(unit)
        size += len(unit)
    lines[-1].append(_NAME[default])
    used = {default, *table[:last]}
    rows: list[list[str | InputSlot]] = [*map(_spaced, lines)]
    rows += [[_HALT[bit]] for bit in "10" if bit in used]
    parts: list[str | InputSlot] = []
    for row in rows:
        parts += ["\n", *row] if parts else row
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
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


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
