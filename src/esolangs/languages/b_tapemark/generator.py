r"""B-tapemark Boolean program generator: a decision tree, a lookup or a walk.

The tree has a halt a leaf.  The lookup leaves the table in the program and
moves the program grid's marker over it from a program the stages write on the
second grid (:mod:`.in_place`); in the default dialect a cell may hold four rows,
as a letter.  Under ``swap_marker='old'`` the tree serves one
and two inputs, where it is smaller, and the lookup the rest.  The default
dialect takes the least area of the lookup from two inputs and a walk, else the
tree: a table few states answer loops over a block of cells a state
(:mod:`.walk`): n=12 two adjacent ones 368 cells against 3,836 (2026-12-26).
Raced with them, the pipe loop (:mod:`.pipe_loop`) leaves the climb's pipes to
one loop: random tables 0.886 by area at n=8 (2026-12-27).
Constants read every input and print a literal.

Size:
    The default dialect (swap_marker='new'), in cells unless noted:
    O(T) for the lookup and the pipe loop, O(n) for a fixed machine's walk,
    O(T log T) for the tree.
    Constants: 2n + 2 cells in one row.
    n=8 and: 242 chars; n=10 parity: 297 chars; n=10 random 1847: 2,093 chars;
    n=14 random 1847: 7,248 chars; n=16 random 1847: 21,784 chars
    Under ``old`` too the lookup is O(T): 1.33 cells a row at n=14, the tree 154.

Decisions:
    With a ``width`` the lookup takes ten columns or more, eleven under
    ``old``; the tree n + 8.
"""

from __future__ import annotations

from collections.abc import Callable

from esolangs.generation.grid import grid_area, grid_rank, grid_width
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import input_weights, readings
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import rendered_side
from esolangs.generation.wrap import balance_score
from esolangs.languages.b_tapemark.builder import Builder
from esolangs.languages.b_tapemark.dialect import validate_swap_marker
from esolangs.languages.b_tapemark.in_place import placed
from esolangs.languages.b_tapemark.pipe_loop import pipe_loops
from esolangs.languages.b_tapemark.walk import walks
from esolangs.runtime._program import Program


def _tree(table: str, n: int, swap_marker: str) -> str:
    r"""Draw a full decision tree.

    A node runs west: it leaves ``%`` and ``\`` on the blank grid, reads an input
    above the ``\``, and turns south through ``0``.  A 0 swaps onto the ``\``,
    whose turn east meets the ``%`` that swaps back; a 1 goes on south.  The ``|``
    then move to cells no node on the path has marked.
    """
    b = Builder()
    # Under ``old`` the 0 steps off its compare before it turns, a row lower.
    turn = 1 + (swap_marker == "old")

    def draw(entries: str, top: int, lane: int) -> tuple[int, int]:
        """Draw a subtree from row ``top``; return its entry row and the row below."""
        if len(entries) == 1:
            b.row(5, top, "!" + entries)
            return top, top + 1
        half = len(entries) // 2
        zero, top = draw(entries[:half], top, lane - 1)
        for at, row in enumerate(("/\\", "0-||", "||", "|\\\\*|%*", "|", "\\")):
            b.row(0, top + at, row)
        # A lane east of the subtrees takes each branch to its entry.
        b.put(lane, zero, "\\")
        b.put(lane, top + turn, "/")
        b.put(lane, top + 5, "\\")
        one, below = draw(entries[half:], top + 6, lane - 1)
        b.put(lane, one, "/")
        return top + 3, below

    entry, _ = draw(table, 0, n + 6)
    b.put(n + 7, entry, "<")
    return b.render()


def _constant(answer: str, n: int, width: int | None) -> str:
    """Read each input into a fresh mark and print ``answer``."""
    row = ">" + "-|" * (n - 1) + "-" + answer + "!"
    if width is None or len(row) <= width:
        return row
    # The final mirror turns right, so the digit prints rather than compares.
    return "v\n" + "-\n|\n" * (n - 1) + "-\n\\" + answer + "!"


def _beats(
    candidates: list[str], width: int | None, *, balance: bool
) -> Callable[[int, int], bool]:
    """Return whether a layout of at least a box could rank above ``candidates``.

    Of those that fit ``width``, if any does; a layout fits it or is skipped,
    and the lookup is narrower than the pipe loop.
    """
    fits = [grid for grid in candidates if width is None or grid_width(grid) <= width]
    if not fits:
        return lambda *_: True
    if balance:
        side = min(balance_score(grid)[0] for grid in fits)
        return lambda wide, high: rendered_side(wide, high) <= side
    area = min(map(grid_area, fits))
    return lambda wide, high: wide * high <= area


def b_tapemark(
    truth_table: str,
    width: int | None = None,
    *,
    swap_marker: str = "new",
    balance: bool = False,
) -> str:
    """Build a B-tapemark program computing ``truth_table``.

    The least by area ships: of those that fit a ``width``, if any does, else
    the narrowest; with ``balance`` the squarest.  ``swap_marker`` selects the
    dialect it runs in (see the interpreter's ``Decisions``).
    """
    validate_swap_marker(swap_marker)
    n = _validate_truth_table(truth_table)
    if (answer := constant_output(truth_table)) is not None:
        return _constant(answer, n, width)
    candidates = []
    old = swap_marker == "old"
    # The tree is smaller at one input, and under ``old`` over all at two.
    for used in readings(truth_table, n) if n > 1 + old else ():
        lookup = input_weights(truth_table, n, essential=used)
        if layout := placed(lookup, width, balance=balance, old=old):
            candidates.append(layout)
    if not old:
        best = min(map(grid_area, candidates), default=1 << 30)
        candidates += walks(truth_table, n, best, balance=balance)
        beats = _beats(candidates, width, balance=balance)
        candidates += pipe_loops(truth_table, n, width, balance=balance, beats=beats)
    # The lookup at its narrowest is no wider than the tree where both could run.
    if not candidates:
        candidates.append(_tree(truth_table, n, swap_marker))
    if width is not None:
        fits = [grid for grid in candidates if grid_width(grid) <= width]
        candidates = fits or [min(candidates, key=grid_width)]
    default = min(candidates, key=grid_rank)
    return min(default, *candidates, key=balance_score) if balance else default


def b_tapemark_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return b_tapemark(
        request.table,
        None if request.balance else request.width,
        swap_marker=request.options.text("swap_marker"),
        balance=request.balance,
    )
