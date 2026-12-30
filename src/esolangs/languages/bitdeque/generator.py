"""Bitdeque Boolean template generator: a deque load, then a pop-and-GOTO tree.

An input's setter is one character, the last digit of a ``GOTO`` operand
(:mod:`.frame`): with the register 1 the jump lands on an ``INVERT`` for 0 or on
the ``INJECT`` after it for 1, which stores the input at the head as itself, and a
``POP`` and ``PUSH`` of a 1 kept at the tail set the register back to 1.  The
places a jump lands on end in one digit, so a load takes ten commands, five of
them never run; the trees of the banks and the strip take their root's input
from its setter, a jump to either subtree (:meth:`.bank._Code.root`).  A constant
table leaves every setter's jump untaken.  Each node pops one bit from the tail
and ``GOTO``s its one-subtree; a repeated subtree is reached by ``GOTO``, and one
leaf an answer drains the deque and pushes it.  Split order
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
("thus causing the program to end"); no ``GOTO`` taken names a place past it,
whose meaning the page leaves open (a constant's untaken setters name 0 or 1,
past the end below five inputs).  A jump to the end comes with a 1 in the register,
so it lands on a last ``INVERT``, and the ``GOTO`` after it is not taken.
Every route then clears the register, which holds the answer, so only the deque
differs between rows: ``GOTO k INVERT INVERT``, 21 to 24 chars.

Size:
    O(n) for parity and and, O(T) for dense tables;
    n=8 zero: 82 chars; n=10 parity: 672 chars,
    n=10 and: 665 chars, n=10 random 1847: 3,470 chars.
"""

from collections.abc import Iterable, Sequence
from math import isqrt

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
)
from esolangs.generation.token_balance import CELL_ASPECT, rendered_side
from esolangs.generation.wrap import balance_score
from esolangs.languages.bitdeque.bank import bank
from esolangs.languages.bitdeque.divided import divided
from esolangs.languages.bitdeque.frame import PAIR, Jump, jump, loaded
from esolangs.languages.bitdeque.strip import strip
from esolangs.languages.bitdeque.walk import walk

__all__ = ["BITDEQUE_PAIR", "bitdeque"]


BITDEQUE_PAIR = PAIR

#: Inputs that a word of the bank holds: two are shorter to nine inputs.
_WORDS = 2, 3


def bitdeque(truth_table: str, width: int | None = None) -> str:
    """Build a Bitdeque template for ``truth_table`` (length ``2**n``, MSB first).

    ``width`` wraps the program on a grid.
    """
    return _layout(truth_table, width).source


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    # Raced unwrapped, so padding never changes the tokens.
    best = _raced(truth_table)
    return _line(best) if width is None else _wrapped(best, width)


def _raced(truth_table: str) -> list[TemplateToken]:
    """Return the shortest route's commands."""
    return min(_routes(truth_table), key=_width)


def _width(tokens: Sequence[TemplateToken]) -> int:
    """Return the length of the commands on one line."""
    return sum(map(len, tokens)) + len(tokens) - 1


def _routes(truth_table: str) -> list[list[TemplateToken]]:
    """Return each route's commands, without a walk sure to be longer."""
    n = len(truth_table).bit_length() - 1
    routes = [_tree(truth_table)]
    if (reading := _ends(n)) is not None:
        routes.append(_tree(truth_table, reading=reading))
    routes += [
        banked
        for kept in readings(truth_table, n)
        for word in _WORDS
        if (banked := bank(truth_table, kept, word)) is not None
    ]
    routes += [
        banked
        for kept in readings(truth_table, n)
        if (banked := divided(truth_table, kept)) is not None
    ]
    # A lane is an EJECT, an INVERT and a GOTO, 20 characters.
    states = min(STATES, _width(routes[0]) // 20)
    if (found := machine(truth_table, states)) is not None:
        routes.append(walk(found, n))
    # Last, so that a tie keeps the route before it.
    routes += [
        stripped
        for kept in readings(truth_table, n)
        if (stripped := strip(truth_table, kept)) is not None
    ]
    return [_cleared(route) for route in routes]


def _cleared(tokens: list[TemplateToken]) -> list[TemplateToken]:
    """Clear the register, which holds the answer: everything else ends the same.

    A 1 jumps to the last ``INVERT``, a 0 runs both.
    """
    return [*tokens, f"GOTO {len(tokens) + 3}", "INVERT", "INVERT"]


def _load(n: int) -> list[TemplateToken]:
    """Load the inputs at the head, the register set to 1 first.

    A 1 kept at the tail sets the register back to 1 after each input; the last
    input needs none, since the tree opens with a pop, and takes the 1.
    """
    tokens: list[TemplateToken] = ["INVERT", "PUSH"]
    for position in range(n):
        tokens += loaded(1 + len(tokens), restore=position < n - 1, kept=True)
    return [*tokens, "POP"]


def _constant(n: int, answer: int) -> list[TemplateToken]:
    """Read every input into nothing, then push ``answer``.

    The register starts at 0, so no setter's jump is taken.
    """
    return [*[jump()] * n, *(["INVERT", "PUSH"] if answer else ["PUSH"])]


#: A tree's reading: each level's input and the command that takes it.
type _Reading = tuple[list[int], list[str]]


def _front(n: int) -> _Reading:
    """Pop the inputs in order: the first loaded is at the tail."""
    return list(range(n)), ["POP"] * n


def _ends(n: int) -> _Reading | None:
    """Take the inputs from both ends, first, last, second, ...

    A comparison or a palindrome is narrow read this way and wide in order.
    """
    order = [n - 1 - level // 2 if level % 2 else level // 2 for level in range(n)]
    return order, ["EJECT" if level % 2 else "POP" for level in range(n)]


def _pushed(table: str, order: Sequence[int]) -> str:
    """Return ``table`` indexed by the bits the tree reads, level by level."""
    n = _validate_truth_table(table)
    return "".join(
        table[
            sum(
                (index >> n - 1 - level & 1) << n - 1 - k
                for level, k in enumerate(order)
            )
        ]
        for index in range(1 << n)
    )


def _agree(zero: int, one: int) -> bool:
    """Whether a node's subtrees are one, so that it only drops its input."""
    return zero == one


def _tree(truth_table: str, *, reading: _Reading | None = None) -> list[TemplateToken]:
    """Emit the load and the tree, each distinct subtree once.

    Level ``i`` takes the reading's input ``i`` (in order by default), and
    jumps if it is one.
    """
    n = _validate_truth_table(truth_table)
    order, takes = reading or _front(n)
    diagram = decision_layers(_pushed(truth_table, order))
    if diagram.root < 2:
        return _constant(n, diagram.root)
    load = _load(n)
    # Commands count from 1.
    start = 1 + len(load)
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
            out.extend(["POP"] * n)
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


def _line(tokens: Iterable[TemplateToken]) -> TemplateLayout:
    """Lay the commands out on one line, a blank between each two."""
    parts: list[TemplateToken] = []
    for token in tokens:
        if parts:
            parts.append(" ")
        parts += _parts(token)
    return layout_fragments(parts)


def _parts(token: TemplateToken) -> list[TemplateToken]:
    """Return a command's text, a setter's digit as its slot."""
    if isinstance(token, Jump):
        return [f"GOTO {token.stem}", InputSlot(token.width, token.pair)]
    return [token]


def _bitdeque(program: str, width: int) -> str:
    """Wrap Bitdeque on a grid, keeping each ``GOTO`` with its target operand."""
    return _wrapped(_bitdeque_tokens(program.split()), width).source


def _cell(tokens: Sequence[TemplateToken]) -> int:
    """Return the longest command's width."""
    return max(len(token) for token in tokens)


def _wrapped(tokens: Sequence[TemplateToken], width: int) -> TemplateLayout:
    """Lay out as many command columns as ``width`` holds."""
    return _full_grid(tokens, max(1, (width + 1) // (_cell(tokens) + 1)))


def _full_grid(tokens: Sequence[TemplateToken], columns: int) -> TemplateLayout:
    """Lay out ``columns`` commands on every row but the last.

    ``GOTO N`` is then row ``(N - 1) // columns``, column ``(N - 1) %
    columns``.
    """
    cell = _cell(tokens)
    parts: list[TemplateToken] = []
    for at, token in enumerate(tokens):
        if at:
            gap = cell + 1 - len(tokens[at - 1])
            parts.append(" " * gap if at % columns else "\n")
        parts += _parts(token)
    return layout_fragments(parts)


def _commands(layout: TemplateLayout) -> list[TemplateToken]:
    """Return a layout's commands, a slot the last digit of the ``GOTO`` before it."""
    tokens: list[TemplateToken] = []
    for fragment in layout.fragments():
        if isinstance(fragment, InputSlot):
            stem = ""
            if isinstance(tokens[-1], str) and tokens[-1].isdigit():
                stem = tokens.pop()  # type: ignore[assignment]
            assert tokens.pop() == "GOTO"
            tokens.append(Jump(fragment.width, fragment.pair or PAIR, stem))
        else:
            tokens += fragment.split()
    return _bitdeque_tokens(tokens)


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
    routes = [_commands(request.template_source()), *_routes(request.table)]
    return min(map(_squarest, routes), key=lambda grid: balance_score(grid.source))


def _squarest(tokens: Sequence[TemplateToken]) -> TemplateLayout:
    stride = _cell(tokens) + 1
    size = len(tokens)
    root = isqrt(CELL_ASPECT * size // stride)

    def rank(columns: int) -> tuple[int, int]:
        rows = -(-size // columns)
        return rendered_side(columns * stride - 1, rows), columns

    # Width grows and height falls with the columns; they cross at the root.
    return _full_grid(tokens, min(range(max(1, root - 1), root + 3), key=rank))
