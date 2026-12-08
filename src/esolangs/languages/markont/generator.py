"""Markont template: one block per decision node, crossed in by sweeps.

Input i is ``BUY<x>Xi LIMIT9``: a resting BUY at 9 when the bit is 1.  The
init block sets every Xi to 5, then activates the root.  A node's block
deactivates its own symbol, leaves a SELL at 9 on its one-child and a BUY at
7 on its zero-child, and probes its input: ``SELL1Xi LIMIT1`` takes the
highest BUY (9 if the bit is 1), else rests and ``BUY1Xi LIMIT1`` trades at 1.
Level i's hi block (Xi > 8) BUYs at 9 on the one-child symbols,
crossing only the pending SELL; its lo block (Xi < 2) SELLs then BUYs at 1,
crossing only the pending BUY (7) and otherwise trading with itself (1).
Each sweep visits only symbols reserved by its side. Both reset Xi to 5.
A node runs once its symbol trades above 6. The lo blocks are active
at the start too, where their self-crossing pairs leave
the book empty.  A constant-1 child at level j is a leaf symbol whose
block sets O to 1; a constant-0 child gets no pending order.  A node with
equal children activates the child without reading its input.  Each node
is one block, so equal subtables share by name.

Size:
    n=4 parity: 1,357 chars; n=10 random 1847: 27,690 chars.
"""

import re
from collections.abc import Iterator
from itertools import count, product

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.markont.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
_LETTERS = "ABCDEFGHIJKLMNPQRSTUVWXYZ"  # O is the answer


def _names() -> Iterator[str]:
    for size in count(1):
        for letters in product(_LETTERS, repeat=size):
            yield "".join(letters)


def _order(side: str, symbol: str, price: int) -> str:
    return f"{side}1{symbol} LIMIT{price}"


def _trade(symbol: str, price: int) -> str:
    """Two crossing orders: ``symbol`` trades at ``price``."""
    return _order("BUY", symbol, price) + _order("SELL", symbol, price)


def markont(truth_table: str) -> str:
    """Return a template whose final price of O answers ``truth_table``."""
    return _layout(truth_table).source


def _layout(truth_table: str, width: int = 0) -> TemplateLayout:
    """Lay the program out on lines of at most ``width`` chars (0: one line)."""
    return _wrap(_parts(truth_table), width)


def _wrap(parts: list[str | InputSlot], width: int) -> TemplateLayout:
    """Break lines only before ``when``, ``BUY``, ``SELL`` and ``}``.

    Each of those starts a token after one ends, so a newline there splits
    no token.
    """
    if not width:
        return layout_fragments(tuple(parts))
    atoms = [
        atom
        for part in parts
        for atom in (
            re.split(r"(?=when|BUY|SELL|\})", part) if isinstance(part, str) else [part]
        )
        if atom
    ]
    out: list[str | InputSlot] = []
    line = 0
    for atom in atoms:
        size = len(atom) if isinstance(atom, str) else 1
        if line and line + size > width:
            out.append("\n")
            line = 0
        out.append(atom)
        line += size
    return layout_fragments(tuple(out))


def _parts(truth_table: str) -> list[str | InputSlot]:
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    nodes: list[dict[int, tuple[int, int]]] = []
    for depth in range(n):
        below = ids[depth + 1]
        level: dict[int, tuple[int, int]] = {}
        for k, node in enumerate(ids[depth]):
            if node > 1:
                level.setdefault(node, (below[2 * k], below[2 * k + 1]))
        nodes.append(level)
    names = _names()
    inputs = [next(names) for _ in range(n)]
    init = next(names)
    symbol = {(d, node): next(names) for d in range(n) for node in nodes[d]}
    leaf: dict[int, str] = {}

    def ref(depth: int, node: int) -> str:
        if node > 1:
            return symbol[depth, node]
        if depth not in leaf:
            leaf[depth] = next(names)
        return leaf[depth]

    def activate(depth: int, node: int) -> str:
        if node == 0:
            return ""
        return (
            _trade("O", 1) if node == 1 and depth == 0 else _trade(ref(depth, node), 9)
        )

    head = _trade(init, 1)
    parts: list[str | InputSlot] = [f"when({init}<1){{{head}"]
    for x in inputs:
        parts += [f"{_trade(x, 5)}BUY", _INPUT, f"{x} LIMIT9"]
    root = ids[0][0]
    parts.append((activate(0, root) or "BUY0O LIMIT0") + "}")
    for depth in range(n):
        x = inputs[depth]
        one_children: dict[str, None] = {}
        zero_children: dict[str, None] = {}
        for node, (zero, one) in nodes[depth].items():
            me = symbol[depth, node]
            body = _trade(me, 0)
            if zero == one:
                body += activate(depth + 1, zero)
            else:
                for side, child, price, children in (
                    ("SELL", one, 9, one_children),
                    ("BUY", zero, 7, zero_children),
                ):
                    if child:
                        name = ref(depth + 1, child)
                        body += _order(side, name, price)
                        children[name] = None
                body += _order("SELL", x, 1) + _order("BUY", x, 1)
            parts.append(f"when({me}>6){{{body}}}")
        if one_children or zero_children:
            hi = "".join(_order("BUY", c, 9) for c in one_children)
            lo = "".join(
                _order("SELL", c, 1) + _order("BUY", c, 1) for c in zero_children
            )
            parts.append(f"when({x}>8){{{_trade(x, 5)}{hi}}}")
            parts.append(f"when({x}<2){{{_trade(x, 5)}{lo}}}")
    for e in leaf.values():
        parts.append(f"when({e}>6){{{_trade('O', 1)}{_trade(e, 0)}}}")
    return parts


def markont_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def markont_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout over line widths."""
    best = request.template_source()
    parts = _parts(request.table)
    length = len(best.source)
    for width in range(16, length):
        layout = _wrap(parts, width)
        if balance_score(layout.source) < balance_score(best.source):
            best = layout
        if width * width > 4 * length:
            break
    return best
