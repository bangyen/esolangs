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
    n=4 parity: 1,357 chars; n=10 random 1847: 8,610 chars,
    n=12 random 1847: 23,954 chars.
"""

import re
from collections import Counter
from collections.abc import Iterator
from itertools import count, product
from math import isqrt

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import essential_inputs, read_at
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
    return _wrap(_best_parts(truth_table), width)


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
        if line and line + size > width and isinstance(atom, str):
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


def _best_parts(truth_table: str) -> list[str | InputSlot]:
    """Race the decision-diagram template against k-split interval runs from n=7."""
    best = _parts(truth_table)
    n = len(truth_table).bit_length() - 1
    if n < 7:
        return best
    used = essential_inputs(truth_table, n)
    if len(used) < 4:
        return best

    def _length(parts: list[str | InputSlot]) -> int:
        return sum(len(part) if isinstance(part, str) else 1 for part in parts)

    # Race split price-interval dispatch against the DAG from n=7
    # ([ablations.interval_parts]).
    best_len = _length(best)
    # (k, k) is one chunk symbol per run; (k, q < k) splits the chunk into
    # 2^q-row slots ([ablations.slot_runs]).
    splits = [(k, k) for k in range(1, 6)]
    splits += [(k, q) for q in (1, 2, 3) for k in range(q + 1, q + 6)]
    for k, q in splits:
        if k < len(used):
            candidate = _interval_parts(truth_table, n, used, k, q)
            if (cand_len := _length(candidate)) < best_len:
                best, best_len = candidate, cand_len
    return best


def _interval_parts(
    truth_table: str, total: int, used: list[int], k: int, q: int | None = None
) -> list[str | InputSlot]:
    """Pack top essential inputs into one price, dispatching to ``k``-bit tails.

    With ``q < k`` a run block activates one symbol per nonzero ``2^q``-row
    slot of its chunk, so the run's threshold is paid once per ``2^k`` rows
    while the patterns stay ``2^(2^q) - 1`` per slot.  Slot symbols are named
    most-used first, after the top span alone.
    """
    q = k if q is None else q
    first_u, last_u = used[0], used[-1]
    used_set = set(used)
    # Split into A-span [a_lo..a_hi] and B-span [b_lo..b_hi], skipping any
    # ignored inputs before A, between A and B, or after B.
    b_lo = last_u - k + 1
    a_hi = b_lo - 1
    while a_hi >= first_u and a_hi not in used_set:
        a_hi -= 1
    span_a = list(range(first_u, a_hi + 1))
    span_b = list(range(b_lo, last_u + 1))
    active_inputs = span_a + span_b
    indexed = read_at(truth_table, active_inputs, total)
    top = len(span_a)
    chunk_len, slot_len = 1 << len(span_b), 1 << q
    zero_chunk, one_chunk = "0" * chunk_len, "1" * chunk_len
    runs: list[tuple[int, str]] = []
    for idx in range(1 << top):
        ch = indexed[idx * chunk_len : (idx + 1) * chunk_len]
        if not runs or runs[-1][1] != ch:
            runs.append((idx, ch))

    def slots(chunk: str) -> list[str]:
        """The chunk's nonzero slots, each keyed by its offset and pattern."""
        return [
            f"{i}:{chunk[i : i + slot_len]}"
            for i in range(0, chunk_len, slot_len)
            if "1" in chunk[i : i + slot_len]
        ]

    names = _names()
    if q == k:
        init, sym_a, sym_b = next(names), next(names), next(names)
        r_syms = [next(names) for _ in range(chunk_len)]
        nonconst = list(dict.fromkeys(ch for _, ch in runs if ch != zero_chunk))
        s_syms = {f"0:{ch}": next(names) for ch in nonconst}
    else:
        sym_a = next(names)
        uses = Counter(slot for _, ch in runs for slot in slots(ch))
        s_syms = {slot: next(names) for slot, _ in uses.most_common()}
        init, sym_b = next(names), next(names)
        r_syms = [next(names) for _ in range(chunk_len)]

    parts: list[str | InputSlot] = [
        f"when({init}<1){{{_trade(init, 1)}{_order('BUY', 'O', 1)}"
        f"{_order('BUY', sym_a, 0)}"
    ]
    for _ in range(first_u):
        parts += ["BUY", _INPUT, f"{init} LIMIT0"]
    parts += [f"BUY1{sym_a} LIMIT1", *([_INPUT] * top), _order("SELL", sym_a, 1)]
    for _ in range(b_lo - 1 - a_hi):
        parts += ["BUY", _INPUT, f"{init} LIMIT0"]
    parts += [
        f"{_order('BUY', sym_b, 0)}BUY1{sym_b} LIMIT1",
        *([_INPUT] * len(span_b)),
        _order("SELL", sym_b, 1),
    ]
    for _ in range(total - 1 - last_u):
        parts += ["BUY", _INPUT, f"{init} LIMIT0"]
    parts += [
        *(_order("BUY", s, 0) + _order("SELL", s, 1) for s in s_syms.values()),
        *(_order("BUY", r_sym, 0) for r_sym in r_syms),
        "}",
    ]
    # Chunk blocks precede the run blocks: the first active block runs, so the
    # chunk block resets the top-span price before another run block fires,
    # and a run block is one order ([ablations.one_order_runs]).
    for slot, s in s_syms.items():
        offset, pattern = slot.split(":")
        if pattern == one_chunk:
            body = _order("SELL", "O", 1)
        else:
            body = "".join(
                _order("BUY", r_syms[int(offset) + r], 1)
                for r, bit in enumerate(pattern)
                if bit == "1"
            )
        parts.append(
            f"when({s}>0){{{body}{_order('SELL', s, 0)}{_order('SELL', sym_a, 0)}}}"
        )
    for j in range(len(runs) - 1, -1, -1):
        start_idx, ch = runs[j]
        if j == 0 and ch == zero_chunk:
            continue
        thresh = 0 if j == 0 else int("1" + f"{start_idx:0{top}b}") - 1
        if ch == zero_chunk:
            body = _order("SELL", sym_a, 0)
        else:
            body = "".join(_order("BUY", s_syms[slot], 1) for slot in slots(ch))
        parts.append(f"when({sym_a}>{thresh}){{{body}}}")
    for r in range(chunk_len - 1, -1, -1):
        thresh = 0 if r == 0 else int("1" + f"{r:0{k}b}") - 1
        parts.append(
            f"when({sym_b}>{thresh}){{{_order('SELL', r_syms[r], 1)}"
            f"{_order('SELL', sym_b, 0)}}}"
        )
    parts.extend(
        f"when({r_sym}>0){{{_order('SELL', 'O', 1)}{_order('SELL', r_sym, 0)}}}"
        for r_sym in r_syms
    )
    return parts


def markont_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def markont_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout over line widths."""
    best = request.template_source()
    parts = _best_parts(request.table)
    for width in range(16, max(16, isqrt(4 * len(best.source)) + 1) + 1):
        layout = _wrap(parts, width)
        if balance_score(layout.source) < balance_score(best.source):
            best = layout
    return best
