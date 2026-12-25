"""Eval Boolean program generator: a literal table halved once per input.

The answers are pushed by a weighted sum of the inputs, by row number to begin with,
and each input drops its weight of them from one end: the top on 0, the bottom on 1,
a staged copy of its bit undoing the reversal.  The one left is the row's
(:func:`_summed`).  A negative weight drops the bottom on a 0.

Dropping many takes few characters: a string of ``;`` waits on the other stack and
runs repeatedly, about the square root of the entries it drops (:func:`_drop`).
Where it is shorter an entry holds two rows, half a table apart (:func:`_paired`).

A table few states answer is walked: one step held in a string and run after each
input, O(k 2^w) commands a run for k states of w bits (:func:`_walk`; n=12 two
adjacent ones: 159 chars).

Size:
    At most T + O(sqrt T) chars: n=10 random 1847: 1,066 chars, n=16 and: 122 chars.
    Constants: 2n + 2 chars, 2n + 3 commands including frame completion.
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

#: Stage the bit on the tree stack (``0`` or backtick), ``=`` moves it to the
#: input stack. Each slot has the same width as the bit instruction.
PAIR = ("0=", "`=")
_EVAL_INPUT = InputSlot(len(PAIR[0]), PAIR)

#: Copy the input bit, reverse on 1, drop the top, reverse back on the copy.
_STEP = "~^=~?*{}~=~?*"
#: The same with a reversal on 0: a second one follows each.
_CLEAR_STEP = "~^=~?**{}~=~?**"


def eval(truth_table: str) -> str:  # noqa: A001 - the language is named "Eval"
    """Build an Eval template for the given truth table.

    Inputs index the table most significant first; the program prints
    ``'0'`` or ``'1'``.

    Each placeholder stages one equal-width bit on the input stack; ignored
    inputs are drained, except a constant's, which no step reads.
    """
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return layout_fragments((*(_EVAL_INPUT,) * n, _values(bit), "."))
    lookup = input_weights(truth_table, n)
    built = [
        _summed(each.table, each.weights) for each in (lookup, *signed_lookups(lookup))
    ]
    built += filter(
        None, (_paired(lookup.table, lookup.weights), _walk(truth_table, n))
    )
    return min(built, key=lambda layout: len(layout.source))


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
        (_CLEAR_STEP if weight < 0 else _STEP).format(_drop(abs(weight)))
        if weight
        else "~;~"
        for weight in reversed(weights)
    )
    return layout_fragments(
        (
            *(_EVAL_INPUT,) * len(weights),
            _values(outputs),
            steps.replace("~~", ""),
            ".",
        )
    )


#: The value v holding a pair's rows: on v plus the input picking one, 0 and 1
#: answer 1, and -1, 2 and 3 answer 0.
_PAIRS = {"01": "0-", "11": "0", "10": "`", "00": "`+"}
#: Add the bit and fold 1 onto 0; the test for zero then picks an end of the answers.
_PICK = "~=~?+^?-=0`~=~?*"


def _paired(table: str, weights: Sequence[int]) -> TemplateLayout | None:
    """Hold two rows an entry; the first input the table reads picks one of them."""
    half = len(table) // 2
    if half < 2:
        return None
    values = "".join(_PAIRS[table[at] + table[at + half]] for at in range(half))
    steps = "".join(
        "~;~"
        if not weight
        else _PICK
        if weight == half
        else _STEP.format(_drop(weight))
        for weight in reversed(weights)
    )
    return layout_fragments(
        (*(_EVAL_INPUT,) * len(weights), values, steps.replace("~~", ""), ".")
    )


def _drop(size: int) -> str:
    """Return the shortest drop of ``size`` entries, by one string run many times."""
    drops = [";" * size]
    runs = 2
    while size % runs == 0:
        drops.append(f'~"~{";" * (size // runs)}~"{"^!" * (runs - 1)}!~')
        runs *= 2
    return min(drops, key=len)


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
        calls += [_EVAL_INPUT, "^!" if i in used else "~;~"]
    calls[2 * used[-1] + 1] = "!"
    # Pushed on the second stack, where a backquote is 0.
    start = "".join("0+" if bit else "0" for bit in codes[found.start])
    tail = f"~{'=' * bits}{_pick(answers, bits)}.".replace("~~", "")
    return layout_fragments((f'"{step}"~{start}~', *calls, tail))


def eval_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
