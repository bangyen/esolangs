"""Eval Boolean program generator: a literal table halved once per input.

The table is stored in Gray order, two rows an entry where that is shorter
(:func:`_paired`). A zero discards the top half; a one
reverses then discards it, leaving that half reversed. Carried reversals
complement the lower index bits, which the Gray layout compensates. Each
halving consumes its input copy without a restoring reversal.

Dropping half the rows takes few characters: a string of ``;`` waits on the
other stack and runs repeatedly, from inside a second string once that is
shorter (:func:`drop_plan`), about the cube root of the rows it drops.

A table symmetric on its essential inputs races their outputs by set count
instead: each input drops one end, and a staged copy of its bit undoes the
reversal, so the last entry is the count's (:func:`_counted`); it ships
from n=5.  Inputs the table cannot tell apart otherwise share a weight, each
dropping that many of the outputs by a count a class.  A negative weight drops
them on a 0.

Shared subtables race too (:func:`_diagram`): the quasi-reduced diagram
(:func:`subtree_ids`), read in groups of levels.  A group pushes a list
holding, for each subtable at its first depth and each setting of its
inputs, the binary id of the subtable reached; the same halving picks one
entry by the id bits the last group staged, then the group's inputs, and
``=`` stages the entry for the next group.  One group spanning every input
is the lookup; a dynamic program over each group's characters picks them.
All race on characters, the earlier build winning ties.

Size:
    At most about 3T/4 chars: n=10 random 1847: 924 chars, n=16 and: 242 chars
    (15n+2 counted).  All drops together take about T^(1/3).
    A diagram group of r reads and w-bit ids costs 2^r w + 5r chars and drops.
    Constants: 2n + 2 chars, 2n + 3 commands including frame completion.
    A random table by count over two interleaved classes of six:
    1,569 -> 254 chars.
"""

from collections.abc import Iterable, Iterator, Sequence
from functools import cache
from operator import attrgetter
from typing import NamedTuple

from esolangs.generation.helpers import (
    _validate_truth_table,
    permute_truth_table,
    subtree_ids,
)
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
)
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
        return layout_fragments((*(_EVAL_INPUT,) * n, answer))
    table = permute_truth_table(truth_table, tuple(reversed(range(n))))
    used = essential_inputs(table, n)
    built = _ordered(table, n, used)
    for other in (_paired(table, n, used), _diagram(table, n)):
        if other is not None and len(other.source) < len(built.source):
            built = other
    # The staged bits pop last input first, so ``used`` is the reversed table's.
    projected = input_weights(table, n)
    # A lone essential input is its own count.
    lookup = projected if len(used) == 1 else counted_lookup(projected)
    weighted = [lookup] if lookup is not None else []
    # Weighed in input order: a comparison's place values start at its last bits.
    weighted += [
        WeightedLookup(signed.weights[::-1], signed.table)
        for signed in signed_lookups(input_weights(truth_table, n))
    ]
    counted = (_counted(lookup.table, lookup.weights) for lookup in weighted)
    return min([built, *counted], key=lambda layout: len(layout.source))


#: Copy the input bit, reverse on 1, drop the top, reverse back on the copy.
_COUNT_STEP = "~^=~?*{}~=~?*"
#: The same with a reversal on 0: a second one follows each.
_CLEAR_STEP = "~^=~?**{}~=~?**"


def _counted(outputs: str, weights: Sequence[int]) -> TemplateLayout:
    """Drop a weight's entries per read input: the top on 0, the bottom on 1.

    The copy staged by ``^`` restores the orientation, so whatever the order
    the last entry left is ``outputs[sum of set weights]``.  An ignored input is
    drained; a negative weight's bottom drop is on 0.
    """
    values = "".join("`" if bit == "1" else "0" for bit in outputs)
    steps = "".join(
        (_CLEAR_STEP if weight < 0 else _COUNT_STEP).format(drop_plan(abs(weight)).text)
        if weight
        else "~;~"
        for weight in weights
    )
    return layout_fragments(
        (*(_EVAL_INPUT,) * len(weights), values, steps.replace("~~", ""), ".")
    )


def _gray_order(table: str) -> str:
    """Compensate prefix-XOR orientation by storing table[Gray(i)] at i."""
    # [ablations.trick_prototype_20261102_orientation_carry]
    return "".join(table[i ^ (i >> 1)] for i in range(len(table)))


class DropPlan(NamedTuple):
    """Drop ``size`` entries in one string run ``inner * outer`` times."""

    size: int
    inner: int
    outer: int

    @property
    def text(self) -> str:
        """Return the commands, entering and leaving on the dropped stack."""
        if self.outer == 0:
            return ";" * self.size
        text = _runs("~" + ";" * self.size + "~", self.inner)
        if self.outer > 1:
            # Inside a string a backquote is the quote.
            text = _runs(text.replace('"', "`"), self.outer)
        return f"~{text}~"

    @property
    def length(self) -> int:
        """Return the characters added before another halving, whose ``~`` cancels."""
        if self.outer == 0:
            return self.size
        return self.size + 2 * self.inner + 3 + (self.outer > 1) * (2 * self.outer + 1)


def _runs(body: str, times: int) -> str:
    """Evaluate the string ``body`` the given number of times."""
    return f'"{body}"' + "^!" * (times - 1) + "!"


@cache
def drop_plan(rows: int) -> DropPlan:
    """Return the shortest way to drop ``rows`` entries of the active stack."""
    plans = [DropPlan(rows, 1, 0)]
    for k in range(1, (rows & -rows).bit_length()):
        plans.extend(DropPlan(rows >> k, 1 << k - j, 1 << j) for j in range(k))
    return min(plans, key=attrgetter("length"))


def _halvings(sizes: Iterable[int]) -> str:
    """Keep the half of the active stack each staged bit picks.

    ``sizes`` is the entries each input drops, zero for an ignored one.
    """
    text = "".join("~=~?*" + drop_plan(size).text if size else "~;~" for size in sizes)
    return text.replace("~~", "")


def _ordered(truth_table: str, n: int, used: list[int]) -> TemplateLayout:
    """Render a validated table with its already known essential inputs."""
    reduced = read_at(truth_table, used, n)
    values = "".join("`" if bit == "1" else "0" for bit in _gray_order(reduced))
    # A constant's drains are dead weight: no halving step swaps back to the
    # read stack, so staged inputs sit until ``.`` (5n+2 -> 2n+2, measured
    # n = 2..8).
    levels = range(n if used else 0)
    steps = _halvings(_drops(levels, used, len(reduced)))
    return layout_fragments((*(_EVAL_INPUT,) * n, values, steps, "."))


def _drops(levels: Iterable[int], used: list[int], entries: int) -> Iterator[int]:
    """Yield the entries each level drops, zero for an ignored input.

    The drains stay: dropping them would let a reordered build win (n = 3,
    00001111: 24 vs 27), breaking no-reorder.
    """
    for level in levels:
        if level in used:
            entries //= 2
            yield entries
        else:
            yield 0


#: The value v holding a pair's rows: on v plus the last input, 0 and 1 answer
#: 1, and -1, 2 and 3 answer 0.
_PAIRS = {"01": -1, "11": 0, "10": 1, "00": 2}


def _push(value: int, above: int | None) -> str:
    """Return the shortest push of ``value``, perhaps off a copy of ``above``."""
    starts = [("0", 0), ("`", 1), *([] if above is None else [("^", above)])]
    return min(
        (char + "+-"[value < start] * abs(value - start) for char, start in starts),
        key=len,
    )


def _paired(truth_table: str, n: int, used: list[int]) -> TemplateLayout | None:
    """Hold two rows an entry and add the last essential input to the one left.

    ``^?-`` folds 1 onto 0, the two values answering 1; the test for zero then
    picks an end of the two answers.  Complementing both swaps the cheap
    values with the dear ones, so the shorter takes at most 3/4 a row.
    """
    if len(used) < 2:
        return None
    reduced = read_at(truth_table, used, n)
    last = used[-1]
    built = []
    for answers, rows in (
        ("0`", reduced),
        ("`0", reduced.translate(str.maketrans("01", "10"))),
    ):
        pairs = [rows[at : at + 2] for at in range(0, len(rows), 2)]
        values = [_PAIRS[pairs[i ^ (i >> 1)]] for i in range(len(pairs))]
        pushes = "".join(map(_push, values, (None, *values)))
        pick = f"~=~?+^?-={answers}~=~?*"
        steps = _halvings(_drops(range(last), used, len(pairs))) + pick
        steps += _halvings(0 for _ in range(last + 1, n))
        built.append((pushes, steps.replace("~~", "")))
    pushes, steps = min(built, key=lambda parts: len(parts[0]))
    return layout_fragments((*(_EVAL_INPUT,) * n, pushes, steps, "."))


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
        drops = sum(drop_plan(cells >> k + 1).length for k in range(reads))
        return cells + drops + 5 * reads + (out if b < n else 0)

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
        chunks = list(levels[a].values())
        cells: list[str] = []
        # The halvings leave block g for entry Gray(g), reversed when g is odd.
        for g in range(1 << reads):
            k, x = divmod(g ^ (g >> 1), 1 << span)
            if k >= len(chunks):
                cells.append("0" * out)
                continue
            child = ids[b][chunks[k] << span | x]
            code = f"{child if b == n else index[b][child]:0{out}b}"
            cells.append(code[::-1] if g & 1 else code)
        tokens.append("".join(cells).replace("1", "`"))
        size = out << reads
        tokens.append(_halvings(size >> k + 1 for k in range(reads)))
        if b < n:
            tokens.append("=" * out)
        a = b
    tokens.append(".")
    return layout_fragments(tokens)


def eval_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
