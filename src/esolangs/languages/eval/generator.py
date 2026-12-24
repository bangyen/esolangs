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

A state machine walks too (:func:`_walk`): one step held in a string and run
after each input, O(k 2^w) commands a run for k states of w bits.  At n=12
two adjacent ones take 129 chars against 408, contains 01011 214 against 630
and longest run parity 710 against 1,198.  Two numbers' bits go in step, the
first number's waiting under the string (:func:`_walk_pairs`): a < b on six
bits each, 394 -> 177 chars.

Size:
    At most about 3T/4 chars: n=10 random 1847: 924 chars, n=16 and: 103 chars
    (15n+2 counted).  All drops together take about T^(1/3).
    A diagram group of r reads and w-bit ids costs 2^r w + 5r chars and drops.
    Constants: 2n + 2 chars, 2n + 3 commands including frame completion.
    A random table by count over two interleaved classes of six:
    1,569 -> 254 chars.
"""

from collections.abc import Iterable, Iterator, Sequence
from functools import cache
from itertools import product
from operator import attrgetter
from typing import NamedTuple

from esolangs.generation.helpers import (
    _validate_truth_table,
    permute_truth_table,
    subtree_ids,
)
from esolangs.generation.machine import STATES, machine, numberings, pairs
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    named_orders,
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
    best = min([built, *counted], key=lambda layout: len(layout.source))
    walk = _walk(truth_table, n, len(best.source))
    if walk is not None and len(walk.source) < len(best.source):
        best = walk
    if n % 2 == 0:
        walk = _walk_pairs(truth_table, n, len(best.source))
        if walk is not None and len(walk.source) < len(best.source):
            best = walk
    return best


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


def _cells(entries: Sequence[Sequence[int]], reads: int) -> str:
    """Push ``entries`` of ``w`` bits and keep the one ``reads`` staged bits name.

    This runs inside a string, where a backquote is the quote: a 1 is ``0+``
    or a copy, and a drop uses one string at most.
    """
    cells: list[int] = []
    for g in range(1 << reads):
        entry = entries[g ^ (g >> 1)]
        cells += entry[::-1] if g & 1 else entry
    pushes = "".join(map(_push, cells, (None, *cells))).replace("`", "0+")
    halvings = []
    for k in range(reads):
        rows = len(cells) >> k + 1
        plans = [DropPlan(rows, 1, 0)]
        plans += [
            DropPlan(rows >> j, 1 << j, 1)
            for j in range(1, (rows & -rows).bit_length())
        ]
        halvings.append("~=~?*" + min((plan.text for plan in plans), key=len))
    return pushes + "".join(halvings).replace('"', "`")


def _walk(table: str, n: int, limit: int) -> TemplateLayout | None:
    """Return the shortest walk of a state machine, one step's string run per input.

    The step is a string on one stack and the state's bits lie on the other.
    After each input, ``^!`` runs it: it moves the state and the input across,
    pushes each state and bit's next state, halves down to one and leaves it
    there.  An ignored input is drained instead, 3 chars.
    """
    used = essential_inputs(table, n)
    # A state takes at least two cells.
    states = min(STATES, limit // 2)
    found = machine(read_at(table, used, n), states)
    if found is None:
        return None
    best = None
    for numbered in numberings(found):
        k = len(numbered.answers)
        bits = max(1, (k - 1).bit_length())
        codes = [[s >> bits - 1 - i & 1 for i in range(bits)] for s in range(k)]
        # Unused states and moves no row makes are zeros.
        entries = [
            codes[(numbered.moves[b][s] or 0) if s < k else 0]
            for s in range(1 << bits)
            for b in (0, 1)
        ]
        step = "~" + "=" * (bits + 1) + _cells(entries, bits + 1) + "~"
        literal = f'"{step.replace("~~", "")}"'
        answers = [
            [int(bool(numbered.answers[s])) if s < k else 0] for s in range(1 << bits)
        ]
        # The last input ran the string, so ``^`` had no copy left to make.
        calls: list[TemplateToken] = []
        for i in range(n):
            calls += [_EVAL_INPUT, "^!" if i in used else "~;~"]
        last = 2 * used[-1] + 1
        calls[last] = "!"
        # Pushed on the second stack, where a backquote is 0.
        start = "".join("0+" if bit else "0" for bit in codes[numbered.start])
        tail = "~" + "=" * bits + _cells(answers, bits).replace("`", '"') + "."
        layout = layout_fragments(
            (
                f"{literal}~{start}~",
                *calls,
                tail.replace("~~", ""),
            )
        )
        if best is None or len(layout.source) < len(best.source):
            best = layout
    return best


#: Put the value under the string at the bottom of the other stack, now current.
_FETCH = "=~*~=~*="


def _walk_pairs(table: str, n: int, limit: int) -> TemplateLayout | None:
    """Return the shortest walk by a bit of each half a step, or None.

    The first half waits under the string, its first input on top: a halving
    reverses all of the other stack.  A step brings that bit under the state and
    the second half's input.  Only the states between two pairs are coded.
    """
    _, order, *_ = named_orders(range(n))
    found = machine(read_at(table, order, n), min(STATES, limit // 2))
    if found is None:
        return None
    paired = pairs(found)
    k = len(paired.answers)
    bits = max(1, (k - 1).bit_length())
    layouts = []
    # The start is all zeros or all ones.
    for flip in (0, (1 << bits) - 1):
        codes = [state ^ flip for state in range(k)]
        code = [[to >> bits - 1 - i & 1 for i in range(bits)] for to in codes]
        entries = [[0] * bits for _ in range(4 << bits)]
        answers = [[0] for _ in range(1 << bits)]
        for state, at in enumerate(codes):
            answers[at] = [int(bool(paired.answers[state]))]
            for first, second in product((0, 1), repeat=2):
                to = paired.moves[first][second][state]
                entries[first << bits + 1 | at << 1 | second] = code[to]
        step = _FETCH + "=" * (bits + 2) + _cells(entries, bits + 2) + "~"
        start = "".join("0+" if bit else "0" for bit in code[0])
        calls = (_EVAL_INPUT, "^!") * (n // 2)
        tail = "~" + "=" * bits + _cells(answers, bits).replace("`", '"') + "."
        literal = f'"{step.replace("~~", "")}"'
        layouts.append(
            layout_fragments(
                (
                    # A 1 is a backquote, so a slot runs on the first stack.
                    *[_EVAL_INPUT] * (n // 2),
                    f"~{'=' * (n // 2)}~{literal}~{start}~",
                    *calls,
                    tail.replace("~~", ""),
                )
            )
        )
    return min(layouts, key=lambda layout: len(layout.source))


def eval_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
