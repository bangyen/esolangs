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
table is one entry.  A symmetric table races its n+1 outputs by set count
instead: B moves only the first entry behind itself, so each 1 drops one
and the first left is the count's (:func:`_routed`); it ships from n=2.

Shared subtables race too (:func:`_shared`): instructions move but never
copy, so each subtable of the quasi-reduced diagram keeps one router pair
in its depth's block, and the router running fetches its child's pair
behind the next input instead of carrying a table half.  A router lists
2k + 3 indices for k subtables a depth below, so the diagram wins on
tables with few subtables a level.  All race on characters, the earlier
winning ties. From seven inputs, large positional tables begin with the
two answer identities so their tape IDs stay one and two.

Size:
    3 instructions per input and one entry per row read; A_i is
    ``[1 (0)]`` and B_i lists
    2^(k-1) + 3(n-1-i) + 2 entries, k the inputs read from i on.
    n=4 parity: 193 chars; n=10 random 1847: 13,571 chars.
    Counted: 3(n-1-i) + 3 entries in B_i; n=10 parity, 724 chars.
    Shared: two routers of 2k + 3 indices per subtable above k.
"""

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.token_balance import balanced_token_width
from esolangs.languages.backstroke.descriptor import ONE, PAIR, ZERO

_INPUT = InputSlot(3, PAIR)


def _instruction(mapping: list[int]) -> str:
    """Write ``mapping`` (initial index per final slot) with 0, its own, marked."""
    return "[" + " ".join(f"({a})" if a == 0 else str(a) for a in mapping) + "]"


def backstroke(truth_table: str) -> str:
    """Return a template whose first entry after the last router is the answer."""
    return _layout(truth_table).source


def _units(truth_table: str) -> list[tuple[str | InputSlot, ...]]:
    """Return the instructions, racing a counted profile on symmetric tables."""
    n = len(truth_table).bit_length() - 1
    tree = min(_routed(truth_table, n, None), _shared(truth_table, n), key=_text_length)
    if (outputs := counted_outputs(truth_table, n)) is None:
        return tree
    counted = _routed(truth_table, n, outputs)
    return min(tree, counted, key=_text_length)


def _text_length(units: list[tuple[str | InputSlot, ...]]) -> int:
    """Characters of the one-line layout: the units and a space between each two."""
    return sum(sum(map(len, unit)) for unit in units) + len(units) - 1


def _routed(
    truth_table: str, n: int, outputs: str | None
) -> list[tuple[str | InputSlot, ...]]:
    """Halve the table per input, or with ``outputs`` drop one front entry per 1.

    A counted router B moves only the profile's first entry behind itself,
    so after n inputs the first entry left is ``outputs[set count]``.
    """
    used = essential_inputs(truth_table, n) if outputs is None else list(range(n))
    if outputs is not None:
        table = outputs
    else:
        table = read_at(truth_table, used, n) if used else truth_table[0]
    units: list[tuple[str | InputSlot, ...]] = []
    if outputs is None and n >= 7 and len(table) > n + 1:
        units.extend(((ZERO,), (ONE,)))
    left = len(used)
    for i in range(n):
        if i not in used:
            # A 1 swaps two nops: the input is read nowhere.
            units += [("[(0) ", _INPUT, "]"), ("[(0)]",), ("[(0)]",)]
            continue
        left -= 1
        deeper = list(range(2, 2 + 3 * (n - 1 - i)))
        drop = 1 if outputs is not None else 1 << left
        low = list(range(2 + len(deeper), 2 + len(deeper) + drop))
        units += [
            ("[(0) ", _INPUT, "]"),
            (_instruction([1, 0]),),
            (_instruction([1, *low, 0, *deeper]),),
        ]
    units += [(ONE if bit == "1" else ZERO,) for bit in table]
    return units


def _shared(truth_table: str, n: int) -> list[tuple[str | InputSlot, ...]]:
    """The quasi-reduced diagram: a router pair per subtable, a level a block.

    The tape is x_0, the root's pair, then per depth d from 1 its
    subtables' pairs and x_d, then ``0`` and ``1``.  Reaching x_d, the
    node's pair follows it.
    The pair's router runs on [self, other, the next depth's pairs, x_(d+1)]
    and writes [other, the unused pairs, self, x_(d+1), the child's pair],
    so the pointer, following it, lands on x_(d+1) with everything else
    behind it.  The last routers move the ``0`` behind themselves for 1.
    """
    ids = subtree_ids(truth_table)
    levels: list[dict[int, int]] = []
    for row in ids:
        first: dict[int, int] = {}
        for k, node in enumerate(row):
            first.setdefault(node, k)
        levels.append(first)
    slot: tuple[str | InputSlot, ...] = ("[(0) ", _INPUT, "]")
    units: list[tuple[str | InputSlot, ...]] = [slot]
    for d in range(n):
        below = list(levels[d + 1])
        for chunk in levels[d].values():
            for bit in (0, 1):
                child = ids[d + 1][2 * chunk + bit]
                if d == n - 1:
                    mapping = [1, 2, 0, 3] if child else [1, 0, 2, 3]
                else:
                    c = below.index(child)
                    others = [
                        i
                        for j in range(len(below))
                        if j != c
                        for i in (2 + 2 * j, 3 + 2 * j)
                    ]
                    mapping = [1, *others, 0, 2 * len(below) + 2, 2 + 2 * c, 3 + 2 * c]
                units.append((_instruction(mapping),))
        if d:
            units.append(slot)
    return [*units, (ZERO,), (ONE,)]


def _layout(truth_table: str, width: int = 0) -> TemplateLayout:
    """Space-separate the instructions; with ``width``, wrap lines at spaces.

    A wrapped layout may break inside an instruction: the interpreter
    splits a body on any whitespace, and B_0 alone is about T/2 indices.
    """
    parts: list[str | InputSlot] = []
    line = 0
    for unit in _atoms(truth_table) if width else _units(truth_table):
        size = sum(len(u) for u in unit)
        if line:
            gap = "\n" if width and line + 1 + size > width else " "
            parts.append(gap)
            line = 0 if gap == "\n" else line + 1
        parts += unit
        line += size
    return layout_fragments(tuple(parts))


def _atoms(truth_table: str) -> list[tuple[str | InputSlot, ...]]:
    """The instructions split at their inner spaces; a slot's stays whole."""
    atoms: list[tuple[str | InputSlot, ...]] = []
    for unit in _units(truth_table):
        if len(unit) == 1 and isinstance(unit[0], str):
            atoms += [(word,) for word in unit[0].split(" ")]
        else:
            atoms.append(unit)
    return atoms


def backstroke_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def backstroke_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout: one closed-form line width over the words."""
    request.template_source()  # balancing contract: plain text raises TypeError
    sizes = ["x" * sum(map(len, unit)) for unit in _atoms(request.table)]
    return _layout(request.table, balanced_token_width(sizes, " "))
