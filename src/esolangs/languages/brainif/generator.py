"""BrainIf Boolean program generator: guarded gotos over one input cell.

A shared decision tree reads every input into one cell, whose last digit
guards each read and jump.  Where few states read the inputs one at a time, a
block of lines a state walks them (:mod:`.walk`): n=12 two adjacent ones
2,380 -> 557 chars.  From six inputs two kept values and a tree, into a dictionary
of four-row words, races both (:mod:`.bank`): n=12 random 38,657 -> 20,326 chars.
Width requests take a tree or a linear spatial lookup,
which stores the table one cell an entry and walks to the selected one, its
widest levels by loop.
Cells only count up, so a '0' after a '1' read climbs 48 lines in a fresh cell.

Size:
    O(T) lines for the lookup; n=10 parity: 1,213 chars, n=10 random 1847:
    7,954 chars; n=8 or: 425 chars. Constants: 28n+770 chars for zero,
    28n+11 for one;
    n=8 zero: 994 chars.

Decisions:
    The looped levels follow a cost model (:func:`_top_level`), not a fixed
    count.
"""

from itertools import count
from typing import NamedTuple

from esolangs.generation.decision import decision_layers, fold_subtables
from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _ASCII_ONE, _ASCII_ZERO, _validate_truth_table
from esolangs.generation.projection import essential_inputs, input_weights
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import align_fields
from esolangs.languages.brainif._assembly import _climb, _Lines, _resolve
from esolangs.languages.brainif._linear import _brainif_linear
from esolangs.languages.brainif.bank import bank
from esolangs.languages.brainif.walk import walk
from esolangs.runtime._program import Program

#: The most levels the tree branches on before the linear lookup joins it.
#: An ignored level only reads, so a wide table that depends on at most this
#: many inputs stays a tree however many it reads.
_TREE_LEVELS = 4


def brainif(truth_table: str, width: int | None = None) -> str:
    """Build BrainIf, reading each input in order.

    Width requests of a table that is not constant take the tree/spatial
    construction.
    """
    n = _validate_truth_table(truth_table)
    if width is None:
        routes = [_shared_tree(truth_table), walk(truth_table, n), bank(truth_table)]
        return min((text for text in routes if text is not None), key=len)
    if truth_table.count(truth_table[0]) == len(truth_table):
        return _shared_tree(truth_table)
    essential = essential_inputs(truth_table, n)
    plain = _brainif_tree(truth_table, essential=essential)
    if len(essential) > _TREE_LEVELS:
        # The lookup is the narrow fallback; where the tree fits it is
        # 25-59% shorter at n=3..14 ([ablations.wide_tree_race]).
        tree = _resolve(_brainif_tree_entries(truth_table, n, prune=True))
        if grid_width(tree) <= width and len(tree) < len(plain):
            return tree
    if n <= 2 and grid_width(plain) > width:
        # Two-digit output jumps overflow a narrow width; zero jumps are shorter.
        return _brainif_zero_jumps(truth_table)
    return plain


def _agree(zero: int, one: int) -> bool:
    """Whether a node's subtrees are one, so that it only reads its input."""
    return zero == one


def _shared_tree(table: str) -> str:
    """Read every input into one cell, each distinct subtree of a level once.

    A node's read overwrites either digit, a 0 falls into its subtree and a 1
    jumps; a subtree already placed is jumped to.
    """
    layers = decision_layers(table)
    n = len(layers.children)
    lines: list[str] = []
    placed: set[tuple[int, int]] = set()

    def enter(level: int, key: int, digits: tuple[int, ...]) -> None:
        """Place a subtree where control falls in, or jump to it."""
        if (level, key) in placed:
            lines.extend(f"if {digit} goto @{level}_{key}" for digit in digits)
            return
        placed.add((level, key))
        lines.append(f"@{level}_{key}")
        if level == n:
            # Only a 1 read before a 0 answer has to climb.
            climbs = any(one == 0 for _, one in layers.children[-1].values())
            lines.extend(_ending(key, climbs=climbs))
            return
        lines.extend(["if 48 increment", "if 49 input"] if level else ["if 0 input"])
        zero, one = layers.children[level][key]
        if _agree(zero, one):
            enter(level + 1, zero, (_ASCII_ZERO, _ASCII_ONE))
            return
        if (level + 1, zero) not in placed:
            lines.append(f"if 49 goto @{level + 1}_{one}")
            enter(level + 1, zero, (_ASCII_ZERO,))
            if (level + 1, one) in placed:
                return
        else:
            enter(level + 1, zero, (_ASCII_ZERO,))
        enter(level + 1, one, (_ASCII_ONE,))

    enter(0, layers.root, ())
    if lines[-1].endswith("@end"):
        # The last ending runs off the end.
        lines.pop()
    return _resolve([*lines, "@end"])


def _ending(answer: int, *, climbs: bool) -> list[str]:
    """Print ``answer`` from either digit; a 0 after a 1 climbs a fresh cell."""
    if answer:
        return ["if 48 increment", "if 49 output", "if 49 goto @end"]
    climb = ["if 49 move right", *_climb()] if climbs else []
    return [*climb, "if 48 output", "if 48 goto @end"]


def _zero_jump_tree(
    out: _Lines, table: str, n: int, start: int, end: int, depth: int
) -> None:
    """Emit one zero-jump tree node and, recursively, its two subtrees."""
    if depth == n:
        out.add("if 0 goto @" + ("one" if table[start] == "1" else "zero"))
        return
    # A one moves onto the unread zero cell below it before jumping;
    # a zero stays on its input until the ordinary left step.
    label = f"branch_{start}_{end}"
    out.extend(
        [
            "if 0 input",
            f"if {_ASCII_ONE} move left",
            f"if 0 goto @{label}",
            f"if {_ASCII_ZERO} move left",
        ]
    )
    middle = (start + end) // 2
    _zero_jump_tree(out, table, n, start, middle, depth + 1)
    out.mark(label)
    _zero_jump_tree(out, table, n, middle, end, depth + 1)


def _brainif_zero_jumps(table: str) -> str:
    """Route small trees through unread zero cells before each branch jump."""
    n = _validate_truth_table(table)
    out = _Lines()

    # Cell0 stays zero for the output escape; cell1 holds 48, cell2 is
    # the final zero landing, and input cells lie above it. Two-input
    # addresses fit two digits; larger arities retain the scalable build
    # rather than O(T log T) jump text.
    out.extend(["if 0 move right", "if 0 goto @init"])
    out.mark("zero")
    out.extend(
        [
            "if 0 move left",
            f"if {_ASCII_ZERO} output",
            f"if {_ASCII_ZERO} move left",
            "if 0 goto @done",
        ]
    )
    out.mark("one")
    out.extend(
        [
            "if 0 move left",
            f"if {_ASCII_ZERO} increment",
            f"if {_ASCII_ONE} output",
            f"if {_ASCII_ONE} move left",
            "if 0 goto @done",
        ]
    )
    out.mark("init")
    out.extend(_climb())
    out.add(f"if {_ASCII_ZERO} move right")
    out.extend("if 0 move right" for _ in range(n))

    _zero_jump_tree(out, table, n, 0, len(table), 0)
    out.mark("done")
    return _resolve(out.lines)


class _Span(NamedTuple):
    """Emitter cofactor: a constant bit when uniform, and its two child ids."""

    bit: int | None
    zero: int
    one: int


class _SpanBuilder:
    """Recursive tree spans for one table, sharing equal spans at a level.

    ``shared`` maps each emitted cofactor to its label number, assigned
    in first-emission order; ``labels`` numbers the branches as they split.
    """

    def __init__(self, truth_table: str, n: int, *, prune: bool) -> None:
        self.nodes = [_Span(0, 0, 0), _Span(1, 1, 1)]
        self.root = fold_subtables(truth_table, {"0": 0, "1": 1}, self.branch)
        self.n = n
        self.prune = prune
        self.labels = count()
        self.shared: dict[int, int] = {}

    def branch(self, zero: int, one: int) -> int:
        """Retain one cofactor per canonical fold call, before assigning labels."""
        bit = self.nodes[zero].bit if zero == one else None
        self.nodes.append(_Span(bit, zero, one))
        return len(self.nodes) - 1

    def build(self, node: int, k: int) -> list[str]:
        """Emit a table span, entered with the pointer on cell n-k+1."""
        rest = self.n - (k - 1)
        # Entered on an unread cell (0), or on the answer byte (48) once
        # every input is read, so one guarded jump reuses an equal span.
        if self.prune and node in self.shared:
            return [
                f"if {_ASCII_ZERO if rest == 0 else 0} goto @out_{self.shared[node]}"
            ]
        body = self.span(self.nodes[node], k, rest)
        if self.prune and len(body) > 1:
            self.shared[node] = len(self.shared) + 1
            body.insert(0, f"@out_{self.shared[node]}")
        return body

    def span(self, node: _Span, k: int, rest: int) -> list[str]:
        """Emit one span's own lines, before any shared-label prefix."""
        if rest == 0:
            # The answer byte is 48: add one iff the entry is a 1 and jump to
            # the output tail.
            if node.bit == 0:
                return [f"if {_ASCII_ZERO} goto @out_0"]
            return [
                f"if {_ASCII_ZERO} increment",
                f"if {_ASCII_ONE} goto @out_0",
            ]
        if node.zero == node.one and (self.prune or node.bit is not None):
            # The halves agree, so this input cannot change the answer: read
            # it, step past it and build the one half both values share.
            return [
                "if 0 input",
                f"if {_ASCII_ZERO} move left",
                f"if {_ASCII_ONE} move left",
                *self.build(node.zero, k + 1),
            ]
        # Level ``k`` reads input ``k - 1`` into cell ``n - k + 1``, so the
        # bit it selects is the table's usual most-significant-first one --
        # the reads are in input order even though the pointer walks down.
        label = next(self.labels)
        sub0 = self.build(node.zero, k + 1)
        sub1 = self.build(node.one, k + 1)
        return [
            "if 0 input",
            f"if {_ASCII_ONE} goto @branch_{label}",
            f"if {_ASCII_ZERO} move left",
            *sub0,
            f"@branch_{label}",
            f"if {_ASCII_ONE} move left",
            *sub1,
        ]


def _brainif_tree_entries(truth_table: str, n: int, *, prune: bool) -> list[str]:
    """Emit symbolic tree entries with one shared output tail."""
    # The answer byte goes on cell 0 and the inputs above it, read from the
    # far end back down.
    entries = _climb()
    entries.append(f"if {_ASCII_ZERO} move right")
    entries += ["if 0 move right" for _ in range(n - 1)]

    builder = _SpanBuilder(truth_table, n, prune=prune)
    entries += builder.build(builder.root, 1)
    # One shared tail: the answer cell already holds the byte to print, so
    # this is two lines rather than a climb per digit.
    entries.append("@out_0")
    entries.append(f"if {_ASCII_ZERO} output")
    entries.append(f"if {_ASCII_ONE} output")
    entries.append("")

    return entries


def _brainif_tree(
    truth_table: str, *, prune: bool = True, essential: list[int] | None = None
) -> str:
    """Build the tree/spatial candidate computing the given truth table.

    ``truth_table`` is a binary string of length 2**n indexed by the inputs
    (most significant first), ``n`` is the input count implied by the table length.

    BrainIf reads each input into a cell with ``if 0 input``; a recursive
    decision tree checks each cell with ``if 49 goto``, zero falling through
    to its subtree.  The answer byte is built first on cell 0 (48
    ``increment`` lines once; a climb converges, so one cannot serve both
    digits), the tape grows outward over zero cells, and the tree reads
    from the far cell back down.  A level whose halves agree is read and
    stepped past untested, so every read still happens; equal spans at one
    level share code via one guarded ``goto``.  A wide table stays a tree
    while it branches on at most :data:`_TREE_LEVELS` inputs.
    """
    n = _validate_truth_table(truth_table)
    # Equal halves skip exactly the nonessential inputs. Decide before
    # allocating entries; the unpruned tree retains its arity cutoff.
    if prune:
        if essential is None:
            essential = essential_inputs(truth_table, n)
        if len(essential) > _TREE_LEVELS:
            weights, projected = input_weights(truth_table, n, essential=essential)
            return _brainif_linear(projected, weights)
    elif n > _TREE_LEVELS:
        return _brainif_linear(truth_table)
    entries = _brainif_tree_entries(truth_table, n, prune=prune)
    return _resolve(entries)


def brainif_request(request: GenerationRequest) -> Program:
    """Emit source; balanced output lines each command up after its value."""
    text = brainif(request.table, request.width)
    return align_fields(text, 2) if request.balance else text
