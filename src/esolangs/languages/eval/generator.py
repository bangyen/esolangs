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

Size:
    About 1.75T chars from n=6 (2T below), no subtrees to fold or share;
    n=10 random 1847: 1,754 chars, n=16 and: 242 chars (15n+2 counted).
    Constants: n + 2 chars, n + 3 commands including frame completion.
"""

from esolangs.generation.helpers import _validate_truth_table, permute_truth_table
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


def eval_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
