"""Bitdeque Boolean template generator: a deque load, then a pop-and-GOTO tree.

The load pushes each bit as the fixed pair ``PUSH INVERT`` / ``INVERT PUSH``
(``2n`` commands); narrow short loads use 15n commands with jumps.  Each node
ejects one bit and ``GOTO``s its one-subtree; a repeated subtree is reached by
``GOTO``, and one leaf an answer drains the deque and pushes it.  Split order
is input order, or races a reading from both ends of the deque, first, last,
second (:func:`_ends`): n=12 palindrome 4,975 -> 677 chars (2026-12-26).
A table few states answer races a loop over the inputs (:mod:`.walk`): two
adjacent ones at n=12 761 -> 432 chars (2026-12-26).
From five inputs a tree over some of them, into a run of jumps that land in the run
and so count out a word of rows, races both (:mod:`.bank`): n=12 random 17,810 ->
7,878 chars (2026-12-26).  From ten inputs words of ten rows race them, seven inputs
counted and divided by ten (:mod:`.divided`): n=14 random 28,120 -> 24,800 chars
(2026-12-26).  From five inputs the run's jumps may land in a strip of 19 places, a
de Bruijn sequence holding each four-row word once, which the pops left count into
(:mod:`.strip`): n=8 random 1,566 -> 1,278 chars (2026-12-28).

Every route halts by running off its last command, the halt the page states
("thus causing the program to end"); no ``GOTO`` names a place past it, whose
meaning the page leaves open.  A jump to the end comes with a 1 in the register,
so it lands on a last ``INVERT``, and the ``GOTO`` after it is not taken.

Size:
    O(n) for parity and and, O(T) for dense tables;
    n=8 zero: 136 chars; n=10 parity: 336 chars,
    n=10 and: 343 chars, n=10 random 1847: 3,155 chars.
"""

import re
from collections.abc import Iterable, Sequence
from math import isqrt

from esolangs._bindings import TEMPLATE_CHAR, runs
from esolangs.generation.decision import decision_layers
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import readings
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
    layout_tokens,
)
from esolangs.generation.token_balance import CELL_ASPECT, rendered_side
from esolangs.generation.wrap import balance_score
from esolangs.languages.bitdeque.bank import bank
from esolangs.languages.bitdeque.divided import divided
from esolangs.languages.bitdeque.strip import strip
from esolangs.languages.bitdeque.walk import walk

__all__ = ["BITDEQUE_PAIR", "bitdeque", "bitdeque_setters"]


BITDEQUE_PAIR = ("PUSH INVERT", "INVERT PUSH")

_BITDEQUE_SHORT_PAIR = ("POP  ", "EJECT")
#: One setter run: a token of template text, two commands once filled.
_SETTER = InputSlot(len(BITDEQUE_PAIR[0]), BITDEQUE_PAIR)
_SHORT_SETTER = InputSlot(5, _BITDEQUE_SHORT_PAIR)
_SHORT_BLOCK = 15
#: Inputs that a word of the bank holds: two are shorter to nine inputs.
_WORDS = 2, 3
#: ``INVERT``, a newline and ``PUSH`` padded to ``INVERT``'s six.
_SPLIT_PAIR = 13


def bitdeque(truth_table: str, width: int | None = None) -> str:
    """Build a Bitdeque template for ``truth_table`` (length ``2**n``, MSB first).

    ``width`` wraps the program on a grid; below 11 with n <= 4 it uses the
    short load.
    """
    return _layout(truth_table, width).source


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    small = len(truth_table) <= 16
    short = small and width is not None and width < len(BITDEQUE_PAIR[0])
    # Raced unwrapped, so padding never changes the tokens.
    best = _raced(truth_table, short=short)
    return best if width is None else _wrapped(_bitdeque_tokens(best.tokens()), width)


def _source_length(layout: TemplateLayout) -> int:
    return len(layout.source)


def _raced(truth_table: str, *, short: bool) -> TemplateLayout:
    """Return the shortest route's one-line layout."""
    return min(_routes(truth_table, short=short), key=_source_length)


def _routes(truth_table: str, *, short: bool) -> list[TemplateLayout]:
    """Return the one-line layouts, without a walk sure to be longer."""
    routes = [layout_tokens(_tree(truth_table, short=short))]
    n = len(truth_table).bit_length() - 1
    if not short and (reading := _ends(n)) is not None:
        routes.append(layout_tokens(_tree(truth_table, reading=reading)))
    routes += [
        layout_tokens(banked)
        for kept in readings(truth_table, n)
        for word in _WORDS
        if (banked := bank(truth_table, kept, word, _SETTER)) is not None
    ]
    routes += [
        layout_tokens(banked)
        for kept in readings(truth_table, n)
        if (banked := divided(truth_table, kept, _SETTER)) is not None
    ]
    # A lane is an EJECT, an INVERT and a GOTO, 20 characters.
    states = min(STATES, _source_length(routes[0]) // 20)
    if not short and (found := machine(truth_table, states)) is not None:
        routes.append(layout_tokens(walk(found, n, _SETTER)))
    # Last, so that a tie keeps the route before it.
    routes += [
        layout_tokens(stripped)
        for kept in readings(truth_table, n)
        if (stripped := strip(truth_table, kept, _SETTER)) is not None
    ]
    return routes


def _bitdeque_short_load(n: int) -> list[TemplateToken]:
    """Bracket stored inputs with head one/tail zero before each setter.

    Loads each input via POP/EJECT on fresh zero/one endpoints, 15 commands each.
    """
    tokens: list[TemplateToken] = []
    for i in range(n):
        # The block's first command, counted from 1 as ``GOTO`` counts.
        at = 1 + _SHORT_BLOCK * i
        # POP/EJECT selects zero/one. Both branches remove the other
        # sentinel, append the selected bit, and restore register zero.
        tokens.extend(
            [
                "INVERT",
                "INJECT",
                "INVERT",
                "PUSH",
                _SHORT_SETTER,
                f"GOTO {at + 11}",
                "EJECT",
                "INVERT",
                "PUSH",
                "INVERT",
                f"GOTO {at + 14}",
                "POP",
                "INVERT",
                "PUSH",
                "INVERT",
            ]
        )
    return tokens


def _cell_pair(size: int) -> tuple[str, str]:
    """Return the balanced grid's pair of ``size`` characters.

    Thirteen spells a pair split over a row end; the grid's cells are at
    least seven wide, so a pair inside a row takes fourteen or more.
    """
    gap = "\n" if size == _SPLIT_PAIR else " " * (size - 12)
    return f"PUSH  {gap}INVERT", f"INVERT{gap}PUSH  "


def bitdeque_setters(template: str, n: int) -> tuple[tuple[str, str], ...]:
    """Resolve each run's pair by its length, or the short load by its prefix."""
    sizes = [len(run) for run in re.findall(re.escape(TEMPLATE_CHAR) + "+", template)]
    if len(sizes) == n and all(size >= _SPLIT_PAIR for size in sizes):
        return tuple(map(_cell_pair, sizes))
    normalized = " ".join(template.split())
    short_count = template.count(TEMPLATE_CHAR) // 5
    short_load = layout_tokens(_bitdeque_short_load(short_count)).source
    short = normalized.startswith(short_load + " ")
    pair = _BITDEQUE_SHORT_PAIR if short else BITDEQUE_PAIR
    setters = (pair,) * n
    if template.count(TEMPLATE_CHAR) == 5 * n:
        # Called only to raise if the runs do not match the setters.
        runs(template, TEMPLATE_CHAR, setters)
    return setters


#: A tree's reading: each level's input and the command that takes it.
type _Reading = tuple[list[int], list[str]]


def _front(n: int) -> _Reading:
    """Eject the inputs in order."""
    return list(range(n)), ["EJECT"] * n


def _ends(n: int) -> _Reading | None:
    """Take the inputs from both ends, first, last, second, ...

    A comparison or a palindrome is narrow read this way and wide in order.
    """
    order = [n - 1 - level // 2 if level % 2 else level // 2 for level in range(n)]
    return order, ["POP" if level % 2 else "EJECT" for level in range(n)]


def _pushed(table: str, order: Sequence[int]) -> str:
    """Return ``table`` indexed by the bits the tree reads, level by level.

    The register flips after every load block, so odd load positions push
    complemented.
    """
    n = _validate_truth_table(table)
    return "".join(
        table[
            sum(
                ((index >> n - 1 - level & 1) ^ k % 2) << n - 1 - k
                for level, k in enumerate(order)
            )
        ]
        for index in range(1 << n)
    )


def _agree(zero: int, one: int) -> bool:
    """Whether a node's subtrees are one, so that it only drops its input."""
    return zero == one


def _tree(
    truth_table: str, *, short: bool = False, reading: _Reading | None = None
) -> list[TemplateToken]:
    """Emit the load and the tree, each distinct subtree once.

    Level ``i`` takes the reading's input ``i`` (in order by default), and
    jumps if it is one.
    """
    n = _validate_truth_table(truth_table)
    order, takes = reading or _front(n)
    diagram = decision_layers(truth_table if short else _pushed(truth_table, order))
    load = _bitdeque_short_load(n) if short else [_SETTER] * n
    # Commands count from 1.
    start = 1 + (_SHORT_BLOCK if short else 2) * n
    placed: dict[int, int] = {}
    out: list[str] = []

    def draw(level: int, key: int) -> None:
        """Place a subtree, or jump to it from a node that ejected a zero."""
        if key in placed:
            out.extend(["INVERT", f"GOTO {placed[key]}"])
            return
        placed[key] = start + len(out)
        if key < 2:
            # At most n - 1 bits are left below a node, so the last pop finds
            # the deque empty and clears the register.
            out.extend(["POP"] * (n + (diagram.root < 2)))
            out.extend(["INVERT", "PUSH"] if key else ["PUSH", "INVERT"])
            out.append("")
            return
        zero, one = diagram.children[level][key]
        out.append(takes[level])
        if _agree(zero, one) and zero not in placed:
            draw(level + 1, zero)
            return
        jump = len(out)
        out.append("")
        draw(level + 1, zero)
        out[jump] = f"GOTO {placed.get(one, start + len(out))}"
        if one not in placed:
            draw(level + 1, one)

    draw(0, diagram.root)
    if not out[-1]:
        # The last leaf runs off the end, whatever the register holds.
        del out[-2 if out[-2] == "INVERT" else -1 :]
    if "" in out:
        # A leaf's jump comes with a 1, so it lands on a last INVERT, and the
        # program runs off its end: the halt the page states.
        out.append("INVERT")
    end = f"GOTO {start + len(out) - 1}"
    return [*load, *(command or end for command in out)]


def _bitdeque(program: str, width: int) -> str:
    """Wrap Bitdeque on a grid, keeping each ``GOTO`` with its target operand."""
    return _wrapped(_bitdeque_tokens(program.split()), width).source


def _is_pair(token: TemplateToken) -> bool:
    """Whether ``token`` is an unfilled load pair: two commands in one run."""
    return len(token) == len(BITDEQUE_PAIR[0]) and (
        isinstance(token, InputSlot) or token == TEMPLATE_CHAR * len(token)
    )


def _cell(tokens: Sequence[TemplateToken]) -> int:
    """Return the longest command's width, at least seven for :func:`_cell_pair`."""
    return max([7, *(len(token) for token in tokens if not _is_pair(token))])


def _wrapped(tokens: Sequence[TemplateToken], width: int) -> TemplateLayout:
    """Lay out as many command columns as ``width`` holds.

    A pair takes two cells but keeps the default single-spaced fill, so one
    that meets the row end moves down whole and leaves its row short.
    """
    cell = _cell(tokens)
    per_row = max(1, (width + 1) // (cell + 1))
    parts: list[TemplateToken] = []
    used = pad = 0
    for token in tokens:
        span = 2 if _is_pair(token) else 1
        if used and used + span > per_row:
            parts.append("\n")
            used = 0
        elif used:
            parts.append(" " * pad)
        parts.append(token)
        used += span
        pad = span * (cell + 1) - len(token)
    return layout_fragments(parts)


def _full_grid(tokens: Sequence[TemplateToken], columns: int) -> TemplateLayout:
    """Lay out ``columns`` commands on every row but the last.

    ``GOTO N`` is then row ``(N - 1) // columns``, column ``(N - 1) %
    columns``.  A pair at the row end carries the newline in its fill.
    """
    cell = _cell(tokens)
    parts: list[TemplateToken] = []
    at = pad = 0
    for token in tokens:
        if at:
            parts.append(" " * pad if at % columns else "\n")
        if _is_pair(token):
            split = at % columns == columns - 1
            size = _SPLIT_PAIR if split else cell + 7
            parts.append(InputSlot(size, _cell_pair(size)))
            at += 2
            pad = cell - 5
        else:
            parts.append(token)
            at += 1
            pad = cell + 1 - len(token)
    return layout_fragments(parts)


def _bitdeque_tokens(program: Iterable[TemplateToken]) -> list[TemplateToken]:
    """Return Bitdeque commands with their attached branch operands."""
    tokens: list[TemplateToken] = []
    for token in program:
        if tokens and tokens[-1] == "GOTO" and isinstance(token, str):
            tokens[-1] = f"GOTO {token}"
        else:
            tokens.append(token)
    return tokens


def bitdeque_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table, request.width)


def bitdeque_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Return the squarest grid of any route, its rows holding equal commands."""
    # The shortest may have the most commands: side 120 of 327 characters,
    # where another route's is 31.
    routes = [request.template_source(), *_routes(request.table, short=False)]
    return min(map(_squarest, routes), key=lambda grid: balance_score(grid.source))


def _squarest(layout: TemplateLayout) -> TemplateLayout:
    tokens = _bitdeque_tokens(layout.tokens())
    stride = _cell(tokens) + 1
    size = len(tokens) + sum(map(_is_pair, tokens))
    root = isqrt(CELL_ASPECT * size // stride)

    def rank(columns: int) -> tuple[int, int]:
        rows = -(-size // columns)
        return rendered_side(columns * stride - 1, rows), columns

    # Width grows and height falls with the columns; they cross at the root.
    return _full_grid(tokens, min(range(max(1, root - 1), root + 3), key=rank))
