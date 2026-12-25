"""A Line program's nodes, and the kink that draws each instruction."""

from __future__ import annotations

from dataclasses import dataclass

# Headings as (dy, dx).  A diagonal jog is one step forward *and* one
# sideways at once -- the true 45-degree kink measured from the wiki (the
# `+` opcode's middle run was `(-1, 1)` per step), not two orthogonal legs.
_FORWARD = (1, 0)


def _turn_right(d: tuple[int, int]) -> tuple[int, int]:
    dy, dx = d
    return dx, -dy


def _turn_left(d: tuple[int, int]) -> tuple[int, int]:
    dy, dx = d
    return -dx, dy


def _diag_right(d: tuple[int, int]) -> tuple[int, int]:
    """Forward-and-right diagonal: one step in ``d``, one step turned right."""
    dy, dx = d
    ry, rx = _turn_right(d)
    return dy + ry, dx + rx


def _diag_left(d: tuple[int, int]) -> tuple[int, int]:
    """Forward-and-left diagonal: one step in ``d``, one step turned left."""
    dy, dx = d
    ly, lx = _turn_left(d)
    return dy + ly, dx + lx


def _rotate(d: tuple[int, int], heading: tuple[int, int]) -> tuple[int, int]:
    """Rotate a direction defined relative to "forward" onto ``heading``."""
    dy, dx = d
    hy, hx = heading
    # Forward (1, 0) maps to heading; right/left rotate along with it.
    ly, lx = _turn_left(heading)
    return hy * dy + ly * dx, hx * dy + lx * dx


# Each opcode as (relative_direction, run_length) segments relative to the
# cursor heading, measured pixel-by-pixel from Lineanim4/5/6/7/8/10/11.png
# at _UNIT steps.  Two kink families:
# * `+`/`-` (Lineanim4/5): `vertical(2) -> diagonal(1) -> vertical(2)`, no
#   sideways connector.  The diagonal's length is the run's opcode count:
#   Lineanim6 draws three `+` as one 3-unit diagonal (measured at exactly
#   three times), so these are templates over `count`, built by :func:`_op_segments`
#   and fed by :func:`_Cursor.emit_op`.
# * `>`/`<`/`i`/`o` (Lineanim7/8/10/11): a pure sideways connector
#   (`_turn_right`/`_turn_left`) bridging the diagonal legs; `i`/`o` have
#   one more diagonal leg (Lineanim10 is one unit-diagonal taller than
#   Lineanim7).  Repeats never merge: no wiki example shows it.
_OPS: dict[str, list[tuple[tuple[int, int], int]]] = {
    ">": [
        (_FORWARD, 2),
        (_diag_right(_FORWARD), 1),
        (_turn_left(_FORWARD), 1),
        (_FORWARD, 2),
    ],
    "<": [
        (_FORWARD, 2),
        (_diag_left(_FORWARD), 1),
        (_turn_right(_FORWARD), 1),
        (_FORWARD, 2),
    ],
    "i": [
        (_FORWARD, 2),
        (_diag_right(_FORWARD), 1),
        (_turn_left(_FORWARD), 2),
        (_diag_right(_FORWARD), 1),
        (_FORWARD, 2),
    ],
    "o": [
        (_FORWARD, 2),
        (_turn_left(_FORWARD), 1),
        (_diag_right(_FORWARD), 2),
        (_turn_left(_FORWARD), 1),
        (_FORWARD, 2),
    ],
}


def _op_segments(
    op: str, count: int, *, short_runs: bool = False
) -> list[tuple[tuple[int, int], int]]:
    """Look up one kink, preserving its non-straight legs."""
    if op == "+":
        segments = [(_FORWARD, 2), (_diag_right(_FORWARD), count), (_FORWARD, 2)]
    elif op == "-":
        segments = [(_FORWARD, 2), (_diag_left(_FORWARD), count), (_FORWARD, 2)]
    else:
        segments = _OPS[op]
    if short_runs:
        # One unit clears the extractor's three-quarter-unit probe. Reads
        # keep their lead-in so the start arrow stays clear of the first kink.
        return [(_FORWARD, 2 if op == "i" else 1), *segments[1:-1], (_FORWARD, 1)]
    return segments


@dataclass
class Node:
    """One step of a Line program: an opcode, or a conditional branch.

    ``op`` is one of ``+ - < > i o``, or ``?`` with ``zero``/``nonzero``
    children.  ``goto`` (with ``next`` ``None``) is a drawn loop-back: the
    drawing returns to a point strictly inside the stem of the target ``?`` --
    the fork's own vertex, approached with its arrival heading, would retrace
    the stem.  This is the shape :mod:`simulate`'s ``find_merge`` handles
    (``addition.png`` reconnects mid-stem) and how a brainfuck ``[...]``
    translates: a ``?`` whose ``nonzero`` arm ends in a ``goto`` back to it.
    """

    op: str
    next: Node | None = None
    zero: Node | None = None
    nonzero: Node | None = None
    goto: Node | None = None


def chain(*ops: str) -> Node:
    """Build a straight-through Node chain from opcodes, e.g. ``chain(*"+++")``."""
    if not ops:
        raise ValueError("chain() requires at least one opcode")
    node = Node(ops[-1])
    for op in reversed(ops[:-1]):
        node = Node(op, next=node)
    return node


def last(node: Node) -> Node:
    """Return the end of a straight chain."""
    while node.next is not None:
        node = node.next
    return node


def follow(ops: str, rest: Node) -> Node:
    """Run ``ops``, then ``rest``."""
    head = chain(*ops)
    last(head).next = rest
    return head
