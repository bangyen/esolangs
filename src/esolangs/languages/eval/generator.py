"""Eval Boolean program generator: a literal table halved once per input.

The answers are pushed by a weighted sum of the inputs, by row number to begin with,
and each input drops its weight of them from one end: the top on 0, the bottom on 1,
a staged copy of its bit undoing the reversal.  The one left is the row's
(:func:`_summed`).  A negative weight drops the bottom on a 0.

A dense table holds two rows an entry, and a string an input keeps every second one
(:func:`_paired`): the table is a queue, turned over to reach its other end, and a
string within the string calls itself until a marker comes up.

A table few states answer is walked: one step held in a string and run after each
input, O(k 2^w) commands a run for k states of w bits (:func:`_walk`; n=12 two
adjacent ones: 163 chars with the start-stack prefix, 2026-12-31).

Size:
    At most T + O(n) chars: n=10 random 1847: 806 chars, n=16 and: 126 chars.
    Constants: n + 6 chars, n + 7 commands including frame completion.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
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

#: Push the bit on the first stack.
PAIR = ("0", "`")
_INPUT = InputSlot(len(PAIR[0]), PAIR)
#: Stage it on the second.
_STAGED = (_INPUT, "=")

#: Copy the input bit, reverse on 1, drop the top, reverse back on the copy.
_STEP = "~^=~?*{}~=~?*"
#: The same with a reversal on 0: a second one follows each.
_CLEAR_STEP = "~^=~?**{}~=~?**"


def eval(truth_table: str) -> str:  # noqa: A001 - the language is named "Eval"
    """Build an Eval template for the given truth table.

    Inputs index the table most significant first; the program prints
    ``'0'`` or ``'1'``.

    Each placeholder pushes one equal-width bit; ignored inputs are drained,
    except a constant's, which no step reads.
    """
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _on_the_left(layout_fragments((*(_INPUT,) * n, _values(bit), ".")))
    lookup = input_weights(truth_table, n)
    built = [
        _summed(each.table, each.weights) for each in (lookup, *signed_lookups(lookup))
    ]
    built += filter(
        None, (_paired(lookup.table, lookup.weights), _walk(truth_table, n))
    )
    return _on_the_left(min(built, key=lambda layout: len(layout.source)))


#: The page never says which stack a run starts on, and a backquote's value
#: depends on it: from the left, push 1, no skip, switch twice; from the
#: right, push 0, skip one switch, switch once.  Both end on the left, the
#: stacks untouched.  Without it a right-hand start fails 1,406 of 2,792 rows
#: through n=3 and sampled n=4..6 (2026-12-31).
_LEFT = "`?~~"


def _on_the_left(layout: TemplateLayout) -> TemplateLayout:
    """Return ``layout`` behind :data:`_LEFT`."""
    return layout_fragments((_LEFT, *layout.fragments()))


def _values(bits: str) -> str:
    """Push ``bits``: a backquote on the first stack is 1."""
    return bits.replace("1", "`")


def _summed(outputs: str, weights: Sequence[int]) -> TemplateLayout:
    """Drop a weight's entries per input, the last first: its bit is on top.

    The copy staged by ``^`` restores the orientation, so whatever the order
    the last entry left is ``outputs[sum of set weights]``.  An ignored input is
    drained; a negative weight's bottom drop is on 0.
    """
    steps = "".join(
        (_CLEAR_STEP if weight < 0 else _STEP).format(";" * abs(weight))
        if weight
        else "~;~"
        for weight in reversed(weights)
    )
    return layout_fragments(
        (
            *_STAGED * len(weights),
            _values(outputs),
            steps.replace("~~", ""),
            ".",
        )
    )


#: The value v holding a pair's rows: on v plus the input picking one, 0 and 1
#: answer 1, and -1, 2 and 3 answer 0.
_PAIRS = {"01": "0-", "11": "0", "10": "`", "00": "`+"}
#: Move the top entry to the bottom, then drop the next and run a copy of this
#: string again unless that entry was -2: the marker is dropped as it is found.
#: The string itself waits on the other stack.
_ALTERNATE = "^~=*~=~*++=~?!"
#: Keep every second entry, the even ones from the bottom on a 1 and the others on a
#: 0: that turns the table over, which -2 goes under.  The first drop comes before
#: the string, so the marker lands on a dropped entry.  Ends on the table.
_HALVE = f"~?*0--*;~`{_ALTERNATE}`^!;;~"


def _spread(rows: Sequence[str]) -> list[str]:
    """Order ``rows`` for halving by each input in turn, the first one first.

    A 1 keeps the even places from the bottom in order, a 0 the odd ones turned
    over: the upper half goes to the even places, the lower one turned over to the
    odd ones.
    """
    if len(rows) == 1:
        return list(rows)
    spread = [""] * len(rows)
    middle = len(rows) // 2
    spread[::2] = _spread(rows[middle:])
    spread[1::2] = reversed(_spread(rows[:middle]))
    return spread


def _paired(table: str, weights: Sequence[int]) -> TemplateLayout | None:
    """Hold two rows an entry: each input halves the table, and the last picks one."""
    used = [i for i, weight in enumerate(weights) if weight]
    if len(used) < 2:
        return None
    pairs = _spread([table[at : at + 2] for at in range(0, len(table), 2)])
    # A single 1 waits below the string; the entry's own is 1 for a zero, and
    # then ``?-`` lowers the waiting 1 to 0.
    # An entry equal to the one just pushed is ``^``: one char where it took two.
    tokens: list[TemplateToken] = [
        f'~0+"{_HALVE}"~',
        "".join(
            "^"
            if at and pair == pairs[at - 1] and len(_PAIRS[pair]) > 1
            else _PAIRS[pair]
            for at, pair in enumerate(pairs)
        ),
    ]
    for i in range(len(weights)):
        tokens.append(_INPUT)
        if i not in used:
            tokens.append(";")
        elif i == used[-1]:
            tokens.append("?+^?-")
        else:
            # The last one runs the string, so ``^`` has no copy left to make.
            tokens.append("~!" if i == used[-2] else "~^!")
    return layout_fragments((*tokens, "=~?-."))


def _pick(entries: Sequence[Sequence[int]], reads: int) -> str:
    """Push ``entries`` and keep the one ``reads`` staged bits name.

    This runs inside a string, where a backquote is the quote: a 1 is ``0+``.
    """
    size = len(entries) * len(entries[0])
    halvings = (_STEP.format(";" * (size >> k + 1)) for k in range(reads))
    cells = ("0+" if cell else "0" for entry in entries for cell in entry)
    return "".join((*cells, *halvings)).replace("~~", "")


def _walk(table: str, n: int) -> TemplateLayout | None:
    """Return a walk of a state machine, one step's string run per input.

    The step is a string on one stack and the state's bits lie on the other.
    After each input, ``^!`` runs it: it moves the state and the input across,
    pushes each state and bit's next state, halves down to one and leaves it
    there.  An ignored input is drained instead, 3 chars.
    """
    used = essential_inputs(table, n)
    if (found := machine(read_at(table, used, n))) is None:
        return None
    k = len(found.answers)
    bits = (k - 1).bit_length()
    codes = [[s >> bits - 1 - i & 1 for i in range(bits)] for s in range(k)]
    # Unused states and moves no row makes are zeros.
    entries = [
        codes[(found.moves[b][s] or 0) if s < k else 0]
        for s in range(1 << bits)
        for b in (0, 1)
    ]
    answers = [[int(bool(found.answers[s])) if s < k else 0] for s in range(1 << bits)]
    step = f"~{'=' * (bits + 1)}{_pick(entries, bits + 1)}~".replace("~~", "")
    # The last input runs the string, so ``^`` has no copy left to make.
    calls: list[TemplateToken] = []
    for i in range(n):
        calls += [*_STAGED, "^!" if i in used else "~;~"]
    calls[3 * used[-1] + 2] = "!"
    # Pushed on the second stack, where a backquote is 0.
    start = "".join("0+" if bit else "0" for bit in codes[found.start])
    tail = f"~{'=' * bits}{_pick(answers, bits)}.".replace("~~", "")
    return layout_fragments((f'"{step}"~{start}~', *calls, tail))


def eval_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
