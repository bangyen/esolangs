"""Eval Boolean program generator: a literal table halved once per input.

The table is stored in Gray order. A zero discards the top half; a one
reverses then discards it, leaving that half reversed. Carried reversals
complement the lower index bits, which the Gray layout compensates. Each
halving consumes its input copy without a restoring reversal.

When enough inputs are essential (from n=6), the top input selects a stack:
the lower half goes on one stack and the upper on the other. Each half has
its own Gray layout. Every input is staged on both stacks, and a conditional
``~`` exposes the chosen half. A one on the second stack costs ``0+``;
``^`` extends a run, since backtick pushes zero there.

A symmetric table races its n+1 outputs by set count instead: each input
drops one end, and a staged copy of its bit undoes the reversal, so the
last entry is the count's (:func:`_counted`); it ships from n=5.

Shared subtables race too (:func:`_diagram`): the quasi-reduced diagram
(:func:`subtree_ids`), read in groups of levels.  A group pushes a list
holding, for each subtable at its first depth and each setting of its
inputs, the binary id of the subtable reached; the same halving picks one
entry by the id bits the last group staged, then the group's inputs, and
``=`` stages the entry for the next group.  One group spanning every input
is the lookup; a dynamic program over each group's characters picks them.
All race on characters, the earlier build winning ties.

Size:
    About 1.75T chars from n=6 (2T below);
    n=10 random 1847: 1,754 chars, n=16 and: 242 chars (15n+2 counted).
    A diagram group of r reads and w-bit ids costs 2^(r+1)w + 5r chars.
    Constants: n + 2 chars, n + 3 commands including frame completion.
"""

from esolangs.generation.helpers import (
    _validate_truth_table,
    permute_truth_table,
    subtree_ids,
)
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)

#: Stage the bit on the tree stack (``0`` or backtick), ``=`` moves it to the
#: input stack. Each slot has the same width as the bit instruction.
PAIR = ("0=", "`=")
_EVAL_INPUT = InputSlot(len(PAIR[0]), PAIR)

#: The two-stack build stages each bit on both stacks (``^`` copies it).
DUAL_PAIR = ("0^=", "`^=")
_DUAL_INPUT = InputSlot(len(DUAL_PAIR[0]), DUAL_PAIR)
_DUAL_SELECT = "~;~?~"


def eval(truth_table: str) -> str:  # noqa: A001 - the language is named "Eval"
    """Build an Eval template for the given truth table.

    Inputs index the table most significant first; the program prints
    ``'0'`` or ``'1'``.

    Each placeholder stages one equal-width bit on the input stack; ignored
    inputs are drained, except a constant's, which no halving step reads.
    """
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        answer = "0." if truth_table[0] == "0" else "`."
        return layout_fragments((*(InputSlot(1, ("0", "`")),) * n, answer))
    table = permute_truth_table(truth_table, tuple(reversed(range(n))))
    used = essential_inputs(table, n)
    # With carried orientation, the two-stack saving is R/2-runs-2n-1.
    # At most R/4 one-runs makes R>=8n+4 sufficient, without a program race.
    if 0 in used and 2 ** len(used) >= 8 * n + 4:
        built = _eval_dual(table, used, n)
    else:
        built = _ordered(table, "", n, used)
    diagram = _diagram(table, n)
    if len(diagram.source) < len(built.source):
        built = diagram
    if (outputs := counted_outputs(truth_table, n)) is None:
        return built
    return min(built, _counted(outputs), key=lambda layout: len(layout.source))


#: Copy the input bit, reverse on 1, drop the top, reverse back on the copy.
_COUNT_STEP = "~^=~?*;~=~?*"


def _counted(outputs: str) -> TemplateLayout:
    """Drop one end of the n+1 outputs per input: the top on 0, the bottom on 1.

    The copy staged by ``^`` restores the orientation, so whatever the order
    the last entry left is ``outputs[set count]``.
    """
    n = len(outputs) - 1
    values = "".join("`" if bit == "1" else "0" for bit in outputs)
    return layout_fragments((*(_EVAL_INPUT,) * n, values, _COUNT_STEP * n, "."))


def eval_setters(template: str, n: int) -> tuple[tuple[str, str], ...]:
    """Return the per-input pair: three wide in the two-stack build."""
    # Only the two-stack build holds ``~;~?~``; the one-stack drains are
    # followed by ``~=~?*`` or ``.``.
    clean = template.replace("\n", "")
    if (
        len(clean) == n + 2
        and clean[-2:] in ("0.", "`.")
        and not clean[:-2].strip("$0`")
    ):
        return (("0", "`"),) * n
    dual = _DUAL_SELECT in clean
    return ((DUAL_PAIR if dual else PAIR),) * n


def _gray_order(table: str) -> str:
    """Compensate prefix-XOR orientation by storing table[Gray(i)] at i."""
    # [ablations.trick_prototype_20261102_orientation_carry]
    return "".join(table[i ^ (i >> 1)] for i in range(len(table)))


def _eval_dual(table: str, used: list[int], n: int) -> TemplateLayout:
    """Emit the two-stack lookup: the top input picks the stack holding its half."""
    reduced = read_at(table, used, n)
    half = len(reduced) // 2
    lower, upper = _gray_order(reduced[:half]), _gray_order(reduced[half:])
    out: list[TemplateToken] = [
        "".join("`" if bit == "1" else "0" for bit in lower),
        "~",
    ]
    previous = "0"
    for bit in upper:
        out.append("0" if bit == "0" else "^" if previous == "1" else "0+")
        previous = bit
    out.extend(("~", *(_DUAL_INPUT,) * n, _DUAL_SELECT, ";" * (n - 1)))
    used_set = set(used)
    remaining = half
    for level in range(1, n):
        if level not in used_set:
            out.append("~;~")
            continue
        remaining //= 2
        out.extend(("~=~?*", ";" * remaining))
    out.append(".")
    return layout_fragments(out)


def _ordered(truth_table: str, ops: str, n: int, used: list[int]) -> TemplateLayout:
    """Render a validated table with its already known essential inputs."""
    reduced = read_at(truth_table, used, n)
    values = "".join("`" if bit == "1" else "0" for bit in _gray_order(reduced))
    out: list[TemplateToken] = [*(_EVAL_INPUT,) * n, ops, values]
    remaining = len(reduced)
    used_set = set(used)
    for level in range(n):
        if level not in used_set:
            # A constant's drains are dead weight: no halving step swaps
            # back to the read stack, so staged inputs sit until ``.``
            # (5n+2 -> 2n+2, measured n = 2..8).  With an essential input
            # the drains stay -- dropping them would let a reordered
            # build win (n = 3, 00001111: 24 vs 27), breaking no-reorder.
            if used_set:
                out.append("~;~")
            continue
        remaining //= 2
        out.extend(("~=~?*", ";" * remaining))
    out.append(".")
    return layout_fragments(out)


def _select(size: int, reads: list[int]) -> list[int]:
    """Cells left, bottom first, after halving ``size`` cells by ``reads``."""
    stack = list(range(size))
    for bit in reads:
        if bit:
            stack.reverse()
        del stack[len(stack) // 2 :]
    return stack


def _bits(value: int, width: int) -> list[int]:
    return [value >> (width - 1 - i) & 1 for i in range(width)]


def _diagram(table: str, n: int) -> TemplateLayout:
    """Select each level group's child id from a list of ids.

    ``table`` is in reading order, the first input read most significant.
    """
    ids = subtree_ids(table)
    # Each depth's subtables in first-seen order, with the chunk first holding each.
    levels: list[dict[int, int]] = []
    for row in ids:
        first: dict[int, int] = {}
        for k, node in enumerate(row):
            first.setdefault(node, k)
        levels.append(first)
    # Bits naming a depth's subtable; the leaves are the one output bit.
    width = [(len(level) - 1).bit_length() for level in levels[:n]] + [1]

    def cost(a: int, b: int) -> int:
        reads, out = width[a] + b - a, width[b]
        if not out:
            return 3 * reads
        cells = out << reads
        return 2 * cells - out + 5 * reads + (out if b < n else 0)

    best = [0] * (n + 1)
    group = [n] * (n + 1)
    for a in range(n - 1, -1, -1):
        best[a], group[a] = min((cost(a, b) + best[b], b) for b in range(a + 1, n + 1))
    index = [{node: i for i, node in enumerate(level)} for level in levels]
    tokens: list[TemplateToken] = [*(_EVAL_INPUT,) * n]
    a = 0
    while a < n:
        b = group[a]
        span, out = b - a, width[b]
        reads = width[a] + span
        if not out:
            tokens.append("~;~" * reads)
            a = b
            continue
        cells = [0] * (out << reads)
        for node, chunk in levels[a].items():
            prefix = _bits(index[a][node], width[a])
            for x in range(1 << span):
                child = ids[b][chunk << span | x]
                code = child if b == n else index[b][child]
                left = _select(len(cells), prefix + _bits(x, span))
                for cell, bit in zip(left, _bits(code, out), strict=True):
                    cells[cell] = bit
        tokens.append("".join("`" if bit else "0" for bit in cells))
        size = len(cells)
        for _ in range(reads):
            tokens.append("~=~?*" + ";" * (size // 2))
            size //= 2
        if b < n:
            tokens.append("=" * out)
        a = b
    tokens.append(".")
    return layout_fragments(tokens)


def eval_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
