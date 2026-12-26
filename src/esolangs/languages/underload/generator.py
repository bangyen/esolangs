"""Underload Boolean generator: drop lists, a marked list and a state walk.

Drop list.  One four-character slot per input holds ``(~~)`` for 0 or
``(~!)`` for 1.  Over the essential inputs, each selector is swapped up,
doubled by ``:*`` once per place and appended, so the row index ``r``
becomes ``r`` copies of ``~!`` among no-op ``~~``.  The table's entries are
pushed last-first, a repeat as ``:``, under a dummy ``()``; running them
with the drops appended removes ``r`` entries from under the dummy, and
``!S`` prints entry ``r``.  ``0110`` (exclusive or) on inputs 1, 0 runs as

    (~!)(~~)~:**((0)(1):(0)())~*^!S

and prints 1.

Inputs the table cannot tell apart share a weight, their selectors repeated
that often, over the outputs by sum ([ablations.class_weights]).  A negative
weight's selector is turned over first.  Threshold-2 on four inputs is the
selectors and

    ~*~*~*((1)::(0):())~*^!S

Coded entries ([ablations.coded_entries]).  From three essential inputs an
entry may instead hold a program of at most three commands; between
``_PREPARE`` and ``_UNPACK`` it leaves four answers on the stack.  The
last two inputs become drops among those, the rest drops among the entries.

Marked list ([ablations.marked_list]).  The table may instead be commands, one
for two rows, run over empty strings.  Each takes one off until a command
meets the marker the inputs placed, and that command decides the answer.

State walk (:mod:`.walk`).  A table that a machine of at most 127 states
answers, reading the inputs from the last, races one step's string repeated an
input ([ablations.state_machine]).

Every table embeds the same pair (docs/limitations.md "Parameterized
generators").  Its four characters do not fit a width under 5, where the pair
is ``!``/``*`` after ``()(~!)``: a 0 drops the ``~!`` and a 1 joins it to the
empty string, which keeps an entry as ``~~`` does.  The rest is the same.
A constant pushes and drops its selectors, then prints.

Size:
    A marked list is at most T+10n+90 chars, the worst case from n=8.
    A list over the count of ones is 7n+10 chars and 2 a change of output.
    n=10 parity: 113 chars, n=10 and: 82 chars, n=10 random 1847:
    959 chars.
    Constants push/drop each selector: 5n+4 chars, 2n+2 commands;
    written workspace 16n+bl(5n+4) bits.
"""

import re
from collections.abc import Iterable, Sequence

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.helpers import _validate_truth_table, copy_chain
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import TokenWrapper
from esolangs.languages.underload.walk import walked

#: Drop-list selectors: under a dummy top, ``~!`` drops the entry beneath it
#: and ``~~`` keeps it.
LIST_PAIR = ("(~~)", "(~!)")
#: The pair below width 5, after :data:`_NARROW`.
_BIT_PAIR = ("!", "*")
_NARROW = "()(~!)"
#: ``_CODES[v]`` run between these leaves the four bits of ``v`` on the stack,
#: the first on top.
_PREPARE = "(()^(0):~):!:(1)()^a:(0)a"
_UNPACK = "~**:*^"
_CODES = (
    *("::", "**", ":", "!*", "~!~", "*:", "~", "~:*"),
    *("~!", ":*", "*", "", "!", "~:", "!:*", "!:"),
)

#: A command that takes one empty string off a stack of them, for each two rows.
_COMMANDS = {"00": "^", "01": "*", "11": "~*", "10": "~^"}
#: A string that pushes itself when run, so it stays on top of empty ones.
_LASTING = "(:a~*):a~*"
#: Two spare empty strings, then what pushes a marker and runs the string found
#: on top.  A marker is two strings over empty ones.  The second pair leaves
#: ``_LASTING`` where ``~*`` or ``~^`` met it: each string drops the top and pushes its
#: own answer, so the one that runs last decides, and a ``~`` makes it the lower one.
#: The first leaves it where ``*`` or ``~*`` did, telling two strings joined from one
#: run alone.  It was found by trying short strings in order of length (2026-12-25).
#: Strings that push their answer below the top, so that the first to run decides,
#: would split the commands as well, but ``~^`` runs the upper string one command early
#: and they do not stand that: every labelling fails a row of three-input tables.
#: At most 13 stacks follow a command, all printing right.
_MARKERS = f"()~()~((({_LASTING})~^*:)~((!)~^~)~)(!(!({_LASTING}))~(!(!))~)()"
#: Print 1 if ``_LASTING`` is on top, 0 if an empty string is.
_SHOW = "^^(0)~(1)~^!S"

_WRAPPER = TokenWrapper(r"\([01]\)|.")

#: From a selector, the string that drops an entry where its bit is 0: ``()``
#: joined to the top dummy on 1, ``!!`` on 0, run, and a new dummy pushed.
_DROP_CLEAR = "((!!)())~*(*^())*"


def _entries(codes: Iterable[str]) -> str:
    """Return the string pushing the entries last-first, then the dummy."""
    return "(" + _repeated([f"({code})" for code in reversed([*codes])]) + "())"


def _repeated(entries: Sequence[str]) -> str:
    """Return the entries, one like the last copied."""
    pairs = zip(["", *entries], entries, strict=False)
    return "".join(":" if entry == last else entry for last, entry in pairs)


def _drop_list(weights: Sequence[int], table: str) -> str:
    """Return the body after the selectors: drop ``r`` entries, print the top.

    ``r`` is the weighted sum of the inputs.  The last input's selector is on
    top; each is swapped up, repeated its weight over and appended, one of
    weight 0 dropped, so the drop string has ``r`` copies of ``~!``.  A negative
    weight's selector is turned over first.
    """
    steps, up = "", ""
    for weight in reversed(weights):
        if not weight:
            steps += up + "!"
            continue
        turned = _DROP_CLEAR * (weight < 0)
        steps += up + turned + copy_chain(abs(weight), "*") + "*" * bool(up)
        up = "~"
    return steps + _entries(table) + "~*^!S"


def _coded_list(table: str, kept: Sequence[int], n: int) -> str:
    """Return :func:`_drop_list` with a code for four rows an entry.

    Needs three essential inputs.  The last two become drops on the four
    answers; the rest become drops on the entries, put in front of the code
    that runs the entry between ``_PREPARE`` and ``_UNPACK``.
    """
    place = {i: len(kept) - 1 - k for k, i in enumerate(kept)}
    steps = "!" * (n - 1 - kept[-1])
    for i in reversed(range(kept[-1])):
        if i not in place:
            steps += "~!"
        elif place[i] == 1:
            steps += f"~:**(!({_PREPARE})~*^{_UNPACK}())~*"
        else:
            steps += "~" + ":*" * (place[i] - 2) + "~*"
    codes = (_CODES[int(table[at : at + 4], 2)] for at in range(0, len(table), 4))
    return steps + _entries(codes) + "~*^!S"


def _marked_list(table: str, kept: Sequence[int], n: int) -> str:
    """Return a body that runs the table, a command for two rows, over a marker.

    The commands come last row first.  Each takes one empty string off the stack
    until one meets the marker; what it leaves there outlasts the rest, and
    ``_SHOW`` prints it.  The first essential input picks which row of the two the
    marker tells, the rest how many empty strings lie over it.
    """
    # Each input from the top is worth half the one before it.
    steps = "!" * (n - 1 - kept[-1])
    for i in reversed(range(kept[0] + 1, kept[-1])):
        steps += ":*~*" if i in kept else "~!"
    empties = "(())" + ":*" * (len(kept) - 1) + ":a*~*"
    # The empty strings, which marker, and as many again less the row's.
    steps += f"(!^^)~**({_MARKERS})~*{empties}^!"
    rows = read_at(table, [*range(len(kept))][::-1], len(kept))
    pairs = [rows[at : at + 2] for at in range(0, len(rows), 2)]
    return steps + "".join(_COMMANDS[pair] for pair in reversed(pairs)) + _SHOW


def underload(truth_table: str, width: int | None = None) -> str:
    """Return the shortest list or walk, wrapped where ``width`` is given."""
    return _layout(truth_table, width).source


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    """Put the selectors ahead of the shortest body."""
    n = _validate_truth_table(truth_table)
    slot: tuple[str | InputSlot, ...] = (InputSlot(len(LIST_PAIR[0]), LIST_PAIR),)
    if width is not None and width < 5:
        slot = (_NARROW, InputSlot(1, _BIT_PAIR))
    layout = layout_fragments((*slot * n, _body(truth_table, n)))
    return layout if width is None else _WRAPPER.wrap_template(layout, width)


def _body(truth_table: str, n: int) -> str:
    """Return the shortest code that prints the answer from the selectors."""
    if (bit := constant_output(truth_table)) is not None:
        return "!" * n + f"({bit})S"
    kept = essential_inputs(truth_table, n)
    weighed = input_weights(truth_table, n, essential=kept)
    table = weighed.table
    # First: on a size tie it drops fewer entries.
    bodies = [_drop_list(*lookup) for lookup in signed_lookups(weighed)]
    bodies.append(_drop_list(*weighed))
    if len(kept) >= 3:
        bodies.append(_coded_list(table, kept, n))
        bodies.append(_marked_list(table, kept, n))
    if walk := walked(table, n, kept):
        bodies.append(walk)
    return min(bodies, key=len)


def underload_setters(template: str, n: int) -> tuple[tuple[str, str], ...]:
    """Return the selector pair, the wide one where a slot comes first."""
    return (LIST_PAIR if template.startswith(TEMPLATE_CHAR) else _BIT_PAIR,) * n


def _underload_layout_tokens(template: str) -> list[str]:
    """Ignore layout LF while retaining whole output literals as atoms."""
    return re.findall(r"\${3,4}|\([01]\)|[^\n]", template)


def _same_layout(template: str, plain: str, _layout: object) -> bool:
    """Compare layout tokens while preserving the output literals."""
    return _underload_layout_tokens(template) == _underload_layout_tokens(plain)


def underload_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table, request.width)


def underload_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Balance the default selector layout at its whole-token fit."""
    return _WRAPPER.fit_template(request.template_source(), minimum=5)
