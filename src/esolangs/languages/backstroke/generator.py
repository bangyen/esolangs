"""Backstroke template: each input picks a router that halves the table.

The source is ``x_i A_i B_i`` per input, then the table's 2^n entries, 0 as
``[(0) 1]`` and 1 as ``[(0) 1 2]``: identities, so running one is inert.
Input i is ``[(0) 1 2]`` for 0 and ``[(0) 2 1]`` for 1, which swaps A_i and
B_i, so A_i runs next on 0 and B_i on 1.  The router running sees [self,
other router, the 3(n-1-i) deeper instructions, the table's remaining low
and high halves].  A keeps the low half: it only moves the other router
behind itself.  B keeps the high half: it also moves the low half behind
itself.  Either way the pointer, following the router, lands on x_(i+1)
with the kept half at the same offset, so one program serves every row.
After the last router, the first entry is the answer and every later one
is data.  An input the table ignores is followed by two nops, so it reads
nothing, and the table is projected onto the inputs it reads; a constant
table is one entry.

Size:
    3 instructions per input and one entry per row read; B_i lists
    2^(k-1) + 3(n-1-i) + 2 entries, k the inputs read from i on.
    n=4 parity: 361 chars; n=10 random 1847: 13,893 chars.
"""

from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.backstroke.descriptor import ONE, PAIR, ZERO

_INPUT = InputSlot(3, PAIR)


def _instruction(mapping: list[int]) -> str:
    """Write ``mapping`` (initial index per final slot) with 0, its own, marked."""
    return "[" + " ".join(f"({a})" if a == 0 else str(a) for a in mapping) + "]"


def backstroke(truth_table: str) -> str:
    """Return a template whose first entry after the last router is the answer."""
    return _layout(truth_table).source


def _units(truth_table: str) -> list[tuple[str | InputSlot, ...]]:
    n = len(truth_table).bit_length() - 1
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n) if used else truth_table[0]
    units: list[tuple[str | InputSlot, ...]] = []
    left = len(used)
    for i in range(n):
        if i not in used:
            # A 1 swaps two nops: the input is read nowhere.
            units += [("[(0) ", _INPUT, "]"), ("[(0)]",), ("[(0)]",)]
            continue
        left -= 1
        deeper = list(range(2, 2 + 3 * (n - 1 - i)))
        low = list(range(2 + len(deeper), 2 + len(deeper) + (1 << left)))
        units += [
            ("[(0) ", _INPUT, "]"),
            (_instruction([1, 0, *deeper]),),
            (_instruction([1, *low, 0, *deeper]),),
        ]
    units += [(ONE if bit == "1" else ZERO,) for bit in table]
    return units


def _layout(truth_table: str, width: int = 0) -> TemplateLayout:
    """Space-separate the instructions; with ``width``, wrap lines between them."""
    parts: list[str | InputSlot] = []
    line = 0
    for unit in _units(truth_table):
        size = sum(len(u) for u in unit)
        if line:
            gap = "\n" if width and line + 1 + size > width else " "
            parts.append(gap)
            line = 0 if gap == "\n" else line + 1
        parts += unit
        line += size
    return layout_fragments(tuple(parts))


def backstroke_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def backstroke_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout over line widths."""
    best = request.template_source()
    length = len(best.source)
    for width in range(16, length):
        layout = _layout(request.table, width)
        if balance_score(layout.source) < balance_score(best.source):
            best = layout
        if width * width > 4 * length:
            break
    return best
