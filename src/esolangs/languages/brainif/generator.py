"""BrainIf Boolean program generator: guarded gotos over input cells.

Each input is read and tested with guarded commands; the residual DAG shares
equal cofactors. From eight inputs, a competing layout stores a selector and
shares suffix words.  Where few states read the inputs one at a time, a
block of lines a state walks them (:mod:`.walk`): n=12 two adjacent ones
1,633 -> 557 chars, or with two numbers' halves in step, a shared bit 8,521 ->
914. Width requests retain the tree or
linear spatial lookup, which stores the table one cell an entry and walks
to the selected one, its widest levels by loop.
Whole constants use one read chain and only their own output tail.
Cells only count up, so a '0' after a drain climbs 48 lines; where only '0'
reads reach a constant zero, the read's 48 is kept and the rest drain in
the next cell, one chain entered at any depth (AND 1,373 to 806 characters
at n=8).  A table whose all-ones row answers 0 always climbs.

Size:
    O(T) lines for the lookup; n=10 parity: 1,213 chars, n=10 random 1847:
    9,427 chars; n=8 or: 425 chars. Constants: 28n+770 chars for zero,
    28n+11 for one;
    n=8 zero: 994 chars.

Decisions:
    The DAG shares equal residuals at each read depth. The looped levels follow
    a cost model (:func:`_top_level`), not a fixed count.  The DAG places a
    node before one of its children (:func:`_chains`), dropping that goto.
"""

from collections.abc import Callable, Mapping
from itertools import count, pairwise
from typing import NamedTuple

from esolangs.generation.decision import (
    DecisionLayers,
    bank_bits,
    decision_layers,
    fold_subtables,
)
from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _ASCII_ONE, _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import align_fields
from esolangs.languages.brainif._assembly import _climb, _Lines, _resolve
from esolangs.languages.brainif._banks import bank_program, bank_widths
from esolangs.languages.brainif._linear import _brainif_linear
from esolangs.languages.brainif.walk import walk
from esolangs.runtime._program import Program

#: The most levels the tree branches on before the linear lookup joins it.
#: An ignored level only reads, so a wide table that depends on at most this
#: many inputs stays a tree however many it reads.
_TREE_LEVELS = 4


def brainif(truth_table: str, width: int | None = None) -> str:
    """Build BrainIf, reading each input in order.

    The residual DAG reuses one input cell and shares equal cofactors.
    OR skips the zero climb; ignored OR rows can cost seven more commands.
    Width requests retain the tree/spatial construction.
    A table symmetric in all its inputs that answers 1 to all ones counts
    its zeros along the tape (:func:`_counted`): majority at n=12
    2,492 -> 789 chars.
    """
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        # Normalize the previous digit before each next read; no branch is needed.
        reads = ["if 0 input"] + ["if 48 increment", "if 49 input"] * (n - 1)
        tail = (
            ["if 49 move right", *_climb(), "if 48 output"]
            if truth_table[0] == "0"
            else ["if 48 increment", "if 49 output"]
        )
        return _resolve(reads + tail)
    if width is not None:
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
    dag = _brainif_dag(truth_table)
    if (counted := _counted(truth_table, n)) is not None and len(counted) < len(dag):
        dag = counted
    for signs, low, answers in signed_sums(input_weights(truth_table, n)):
        negated = SignedSum(
            tuple(-weight for weight in signs), 1 - len(answers) - low, answers[::-1]
        )
        for lookup in (SignedSum(signs, low, answers), negated):
            dag = min(dag, _summed(lookup), key=len)
    if (walked := walk(truth_table, n)) is not None:
        dag = min(dag, walked, key=len)
    if n >= 8:
        # The shared widths still win where few of their wider words occur.
        widths = {bank_widths(n), bank_bits(n)} if n > 9 else {bank_widths(n)}
        # Each top-word reference alone takes at least twelve characters.
        banks = (
            bank_program(truth_table, selector, suffix)
            for selector, suffix in sorted(widths)
            if len(dag) > 12 * (len(truth_table) >> suffix)
        )
        return min((dag, *banks), key=len)
    return dag


def _counted(truth_table: str, n: int) -> str | None:
    """Step right on each 0 read and walk back counting, or None.

    A table symmetric in all its inputs that answers 1 to all ones.  A read
    of 48 leaves it and moves on, so the zeros stand as a run of 48 cells;
    the walk back leaves that run on a grown zero cell, one stage a count.
    A 48 prints 0 as it stands and 1 incremented; with no zero read the
    cell holds 49, which is why that row must answer 1.  The stages stop
    where the remaining counts answer alike and fall into that answer.
    """
    answers = symmetric_outputs(truth_table, n)
    if answers is None or answers[-1] != "1":
        return None
    by_zeros = answers[::-1]
    lines = ["if 49 input", "if 0 input", "if 48 move right"] * n
    # A fresh cell first: its step lands on a 48, which the 49 line skips.
    lines += ["if 0 move left", "if 49 move left"]
    cut = len(by_zeros.rstrip(by_zeros[-1]))
    # A run on its last zero stays there, so only an answer's last count tests.
    for at, bit in enumerate(by_zeros[:cut]):
        if by_zeros[at + 1] != bit:
            lines.append(f"if 0 goto @{bit}")
        lines.append("if 48 move left")
    zero = ["@0", "if 0 move right", "if 48 output"]
    one = ["@1", "if 0 move right", "if 48 increment", "if 49 output"]
    if by_zeros[-1] == "1":
        # The 1 block leaves 49, which the 0 block after it passes over.
        lines += one + (zero if "0" in by_zeros[:cut] else [])
    else:
        lines += [*zero, "if 48 goto @end", *one]
    return _resolve([*lines, "@end"])


def _summed(lookup: SignedSum) -> str:
    """Leave a gap of zeros an input, as wide as its weight, and count them back.

    A 1 moves right past its digit and its weight, a 0 under a negative
    weight; the other digit is overwritten by the next read.  A lap back
    crosses one zero and any digit after it, and stops for good on the 1 the
    walk starts from, so only the last sum of a run of equal answers tests.
    """
    weights, _, answers = lookup
    lines = ["if 0 increment", "if 1 move right"]
    held: tuple[int, ...] = (0,)
    for weight in weights:
        if held == (_ASCII_ZERO, _ASCII_ONE):
            lines += [f"if {_ASCII_ZERO} increment", f"if {_ASCII_ONE} input"]
        else:
            # The cell's own digit first: a digit read never reads again.
            lines += [f"if {value} input" for value in reversed(held)]
        if not weight:
            held = (_ASCII_ZERO, _ASCII_ONE)
            continue
        moved = _ASCII_ONE if weight > 0 else _ASCII_ZERO
        lines += [f"if {moved} move right"] + ["if 0 move right"] * abs(weight)
        held = (0, _ASCII_ZERO + _ASCII_ONE - moved)
    # A lap: the last read's own digit may stand on the first one alone.
    digits = [
        digit
        for digit, sign in ((_ASCII_ZERO, -1), (_ASCII_ONE, 1))
        if any(weight * sign > 0 for weight in weights)
    ]
    first = [0, _ASCII_ZERO, _ASCII_ONE]
    lines += [f"if {value} move left" for value in first]
    lap = [f"if {value} move left" for value in [0, *digits]]
    cut = len(answers.rstrip(answers[-1]))
    for at, bit in enumerate(answers[:cut]):
        if answers[at + 1] != bit:
            lines.append(f"if 1 goto @{bit}")
        lines += lap
    lines += ["@lap", *lap, *(f"if {value} goto @lap" for value in [0, *digits])]
    # The 1 answer raises the first digit, the 0 the start.
    one = ["@1", "if 1 move right", "if 48 increment", "if 49 output"]
    zero = ["@0", *_climb()[1:], "if 48 output"]
    if answers[-1] == "1":
        # The 1 block leaves 49, which the climb passes over.
        lines += one + (zero if "0" in answers else [])
    else:
        lines += [*zero, "if 48 goto @end", *one]
    return _resolve([*lines, "@end"])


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


def _brainif_dag(table: str) -> str:
    """Emit every ordered read, discarding the prior bit before the next.

    An ignored input with an essential one after it has no layer: each node
    of that next layer reads it first and discards it, two lines a node
    against a layer of four-line nodes.  Trailing ones keep their layers,
    which are at most two nodes wide. OR instead keeps its known answer
    byte while a scratch cell reads trailing ignored inputs. A node placed
    directly before a child drops that goto; see :func:`_chains`.
    """
    n = _validate_truth_table(table)
    essential = essential_inputs(table, n)
    last = essential[-1] if essential else -1
    projected = read_at(table, essential, n)
    # [ablations.out0_or_20261102]: OR can reach zero only on a final zero.
    or_family = bool(essential) and projected == "0" + "1" * (len(projected) - 1)
    trailing = n - last - 1
    kept = (
        essential if or_family else [i for i in range(n) if i in essential or i > last]
    )
    if not or_family and trailing:
        projected = read_at(table, kept, n)
    # Layer ``depth`` reads kept input ``kept[-1 - depth]``, after the
    # dropped ones between it and the kept input before it.
    skips = [b - a - 1 for a, b in pairwise([-1, *kept])][::-1]
    return _dag_source(
        decision_layers(projected), skips, or_family=or_family, trailing=trailing
    )


def _trailing(
    last: Mapping[int, tuple[int, int]],
    name: Callable[[int, int], str],
    kids: dict[str, tuple[str, str]],
    trailing: int,
) -> dict[str, list[str]]:
    """Return OR's terminals when ignored inputs follow its last kept one.

    The answer stays in cell 0 and the trailing inputs are read in cell 1.
    A last layer's read is its own answer, so it enters ``out_read`` at
    once (rewriting ``kids``); other ones raise theirs to 49 in ``out_1``.
    The last read is raised to 49 too, so one guarded left returns and the
    answer, 48 or 49, cannot fire a second (x1 at n=8: 365 -> 281).
    """
    for node, children in last.items():
        if children == (0, 1):
            kids[name(0, node)] = ("out_read", "out_read")
    return {
        "out_1": ["@out_1", "if 48 increment"],
        "out_read": [
            "@out_read",
            "if 48 move right",
            "if 49 move right",
            "if 0 input",
            *["if 48 increment", "if 49 input"] * (trailing - 1),
            "if 48 increment",
            "if 49 move left",
            "if 48 output",
            "if 49 output",
        ],
    }


def _dag_source(
    diagram: DecisionLayers, skips: list[int], *, or_family: bool, trailing: int
) -> str:
    """Place a DAG's read blocks and guarded fallthroughs."""
    layers = diagram.children[::-1]
    top = len(layers) - 1

    def name(depth: int, node: int) -> str:
        return f"node_{depth}_{node}" if depth >= 0 else f"out_{node}"

    # Constant zero keeps id 0 at every depth.  If only '0' reads enter it,
    # that read's 48 is the answer: the node steps right and the rest drain
    # there, a chain that steps back onto it; the 48-line climb is never
    # emitted.
    keep = not or_family and all(
        node == 0 or children[1] != 0
        for layer in layers
        for node, children in layer.items()
    )
    blocks: dict[str, list[str]] = {}
    kids: dict[str, tuple[str, str]] = {}
    pair = [f"if {_ASCII_ZERO} increment", f"if {_ASCII_ONE} input"]
    # Depths whose zero read steps right: the drain below starts on a 0 cell.
    stepped = {
        depth
        for depth in range(1, top + 1)
        if keep and any(n and c[0] == 0 for n, c in layers[depth].items())
    }
    # The drains come first so each follows the one above it (:func:`_chains`).
    highest = max(stepped, default=0) - 1
    for depth in range(highest, -1, -1):
        label = f"drain_{depth}"
        # Fallen into on a read cell, entered on a fresh one: one read
        # either way.  Nothing falls into the highest.
        fallen = pair if depth < highest else []
        fresh = ["if 0 input"] if depth + 1 in stepped else []
        blocks[label] = [f"@{label}", *fallen, *fresh, *pair * skips[depth]]
        child = f"drain_{depth - 1}" if depth else "drained"
        kids[label] = (child, child)
    # Guards of a block's two exits; None is an exit the block spells itself.
    guards: dict[str, tuple[int | None, int]] = {}
    for depth in range(top, -1, -1):
        first = ["if 0 input"] if depth == top else pair
        reads = first + pair * skips[depth]
        shared = False
        for node, children in layers[depth].items():
            if keep and node == 0:
                continue
            label = name(depth, node)
            blocks[label] = [f"@{label}", *reads]
            below = [name(depth - 1, child) for child in children]
            if depth in stepped and children[0] == 0 and shared:
                # A later node borrows the first one's step.
                blocks[label].append(f"if {_ASCII_ZERO} goto @step_{depth}")
                below[0] = below[1]
                guards[label] = (None, _ASCII_ONE)
            elif depth in stepped and children[0] == 0:
                shared = True
                blocks[label] += [f"@step_{depth}", f"if {_ASCII_ZERO} move right"]
                below[0] = f"drain_{depth - 1}"
                guards[label] = (0, _ASCII_ONE)
            kids[label] = (below[0], below[1])
    if keep:
        blocks["drained"] = [
            "@drained",
            f"if {_ASCII_ZERO} move left",
            f"if {_ASCII_ONE} move left",
            f"if {_ASCII_ZERO} output",
            "if 48 goto @done",
        ]
        blocks["out_0"] = ["@out_0", f"if {_ASCII_ZERO} output", "if 48 goto @done"]
        # No depth may step, and no last read may be a kept zero.
        reached = _reached(name(top, diagram.root), kids)
        blocks["out_1"] = [
            "@out_1",
            f"if {_ASCII_ZERO} increment",
            f"if {_ASCII_ONE} output",
        ]
    elif or_family and trailing:
        blocks.update(_trailing(layers[0], name, kids, trailing))
    elif or_family:
        blocks["out_0"] = ["@out_0", "if 48 output", "if 48 goto @done"]
        blocks["out_1"] = ["@out_1", "if 48 increment", "if 49 output"]
    else:
        blocks["out_0"] = [
            "@out_0",
            f"if {_ASCII_ONE} move right",
            *_climb(),
            f"if {_ASCII_ZERO} output",
            f"if {_ASCII_ZERO} goto @done",
        ]
        blocks["out_1"] = [
            "@out_1",
            f"if {_ASCII_ZERO} increment",
            f"if {_ASCII_ONE} output",
        ]
    lines: list[str] = []
    terminals: tuple[str, ...] = ("out_0", "out_1")
    if keep:
        terminals = tuple(t for t in ("drained", *terminals) if t in reached)
    elif or_family and trailing:
        reached = _reached(name(top, diagram.root), kids)
        terminals = tuple(t for t in ("out_1", "out_read") if t in reached)
    order = _chains(name(top, diagram.root), kids, terminals)
    for at, (label, follows) in enumerate(order):
        lines.extend(blocks[label])
        lines.extend(_joins(label, order[at + 1 : at + 2], terminals))
        if label in kids:
            exits = guards.get(label, (_ASCII_ZERO, _ASCII_ONE))
            for char, child in zip(exits, kids[label], strict=True):
                if child != follows and char is not None:
                    lines.append(f"if {char} goto @{child}")
    lines.append("@done")
    return _resolve(lines)


def _joins(
    label: str, after: list[tuple[str, str]], terminals: tuple[str, ...]
) -> list[str]:
    """Return the jumps ``out_1`` and ``out_read`` need where not adjacent.

    ``after`` is the next block alone, if any: a copy of all the later ones
    a block was quadratic.
    """
    if label == "out_1" and "out_read" in terminals:
        return [] if after and after[0][0] == "out_read" else ["if 49 goto @out_read"]
    if label == "out_read" and after:
        return ["if 48 goto @done", "if 49 goto @done"]
    return []


def _reached(root: str, kids: dict[str, tuple[str, str]]) -> set[str]:
    """Return the labels reachable from ``root``."""
    reached, stack = set(), [root]
    while stack:
        label = stack.pop()
        if label not in reached:
            reached.add(label)
            stack.extend(kids.get(label, ()))
    return reached


def _chains(
    root: str,
    kids: dict[str, tuple[str, str]],
    terminals: tuple[str, ...] = ("out_0", "out_1"),
) -> list[tuple[str, str]]:
    """Order the blocks, each paired with the child placed right after it.

    Each block follows at most one parent, taken greedily layer by layer
    (parents are in emission order, the zero child first).  The root heads
    the program and ``out_1``, which needs no jump to ``done``, ends it.
    """
    follows: dict[str, str] = {}
    taken: set[str] = set()
    for label, children in kids.items():
        pick = next((c for c in children if c not in taken), None)
        if pick is not None and pick != "out_1":
            follows[label] = pick
            taken.add(pick)
    heads = [label for label in [*kids, *terminals] if label not in taken]
    # ``out_read`` ends the program, so ``out_1`` before it falls in.
    heads.sort(
        key=lambda label: (
            label != root,
            label in ("out_1", "out_read"),
            label == "out_read",
        )
    )
    order: list[tuple[str, str]] = []
    for head in heads:
        cursor: str | None = head
        while cursor is not None:
            nxt = follows.get(cursor)
            order.append((cursor, nxt or ""))
            cursor = nxt
    return order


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
