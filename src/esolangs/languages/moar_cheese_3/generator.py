"""moar cheese :3 Boolean program generator: each input's call sets the next one's.

An input is a call of ``n`` or ``y``.  In the tree a node sets both to its halves,
and the last call enqueues the answer.  Two more programs race it:

- Lookup: the answers are queued, and each input keeps one half.  ``K`` makes a
  bit's call enqueue it again and ``Z`` drops it; an input's bare call, just
  before its pass, sets which half gets which, and the first one's pass runs
  while the table is queued, at ``F`` between its halves.  A pass counts its
  dequeues by names that double.  Runs of four to six answers have names,
  defined by their halves; as a name queues its answers one by one, a run need
  not fit the inputs.  An ignored input's call only sets what its next
  dispatch sets again.
- Walk: a table few states answer has a name a state, which sets ``n``, ``y`` and
  the answer ``o`` prints if no input comes.

Size:
    O(T) characters: n=4 parity: 51 chars, n=10 random 1847: 835 chars.

Decisions:
    The screening probe's tree, which redefines the dispatch at each node,
    emitted 846 characters at n=6 against 446 for a queue.
"""

from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import machine
from esolangs.generation.named_runs import named_runs_apart
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import balance_score
from esolangs.languages.moar_cheese_3.descriptor import PAIR

_SLOT = InputSlot(1, PAIR)
#: Names free for definitions; ``$`` marks an input's slot.
_NAMES = "".join(c for c in map(chr, range(33, 127)) if c not in "$()01FKZnoy")
#: Answers a name may stand for.
_RUNS = (4, 5, 6)
#: Uses that pay for a name: 7 characters define it and each saves 2.
_USES = 4


def _tree(table: str) -> str:
    """Set each input's call to run its half, the last one's to the answer."""
    code = [f"({bit})" for bit in table]
    while len(code) > 1:
        code = [
            f"n({zero}) y({one})"
            for zero, one in zip(code[::2], code[1::2], strict=True)
        ]
    return code[0] + " $" * (len(table).bit_length() - 1)


def _constant(table: str, n: int) -> str | None:
    """Read every input and enqueue the one answer, if there is one."""
    return None if len(set(table)) > 1 else "$ " * n + f"({table[0]})"


def _table(halves: tuple[str, str], run: int, names: str) -> list[str]:
    """Define the names, the dispatch, and every answer by the names of runs.

    ``F`` stands between the halves: the first input's pass runs there.
    """
    defined, (zero, one) = named_runs_apart(halves, run, names, _USES)
    heads = [f"{name}({' '.join(body)})" for name, body in defined.items()]
    return [*heads, "n(K F(Z)) y(Z F(K))", zero, one]


def _lookup(table: str, n: int) -> str | None:
    """Queue the answers and halve them an essential input; None without one.

    Each input is a bare call, which runs ``n`` or ``y``, just before its pass;
    the first one's call stands ahead of the table, its pass between the halves.
    """
    kept = essential_inputs(table, n)
    if not kept:
        return None
    answers = read_at(table, kept, n)
    units = ["()", *reversed(_NAMES)][: len(kept) - 1]
    names = _NAMES[: 1 - len(kept) or None]
    half = len(answers) // 2
    zero_one = (answers[:half], answers[half:])
    tables = (_table(zero_one, run, names) for run in _RUNS)
    # Each answer's name is a word of its own.
    *heads, zero, one = min(
        tables, key=lambda w: len(" ".join([*w[:-2], *w[-2] + w[-1]]))
    )
    code = [
        "K(0((0)) 1((1))) Z(0() 1())",
        *heads,
        *"$" * kept[0],
        "$",
        *zero,
        "F",
        *one,
        *(f"{name}({h} {h})" for h, name in pairwise(units)),
    ]
    ends = [*kept[1:], n]
    # The ignored inputs come before the next dispatch, which has the last word.
    code += [*"$" * (ends[0] - kept[0] - 1)]
    for at, after in pairwise(ends):
        unit = units.pop()
        code += ["$", f"{unit} F {unit}", *"$" * (after - at - 1)]
    return " ".join(code)


def _walk(table: str) -> str | None:
    """Name a state each; None past the names or the states tried."""
    if (found := machine(table, len(_NAMES))) is None:
        return None
    states = zip(*found.moves, found.answers, strict=True)
    code = []
    for name, (zero, one, answer) in zip(_NAMES, states, strict=False):
        sets = [
            f"{c}({_NAMES[to]})"
            for c, to in zip("ny", (zero, one), strict=True)
            if to is not None
        ]
        if answer is not None:
            sets.append(f"o(({int(answer)}))")
        code.append(f"{name}({' '.join(sets)})")
    slots = "$" * (len(table).bit_length() - 1)
    return " ".join([*code, _NAMES[found.start], *slots, "o"])


def moar_cheese_3_request(request: GenerationRequest) -> TemplateLayout:
    """Emit the template through the declared generation request interface."""
    n = _validate_truth_table(request.table)
    table = request.table
    found = (_tree(table), _constant(table, n), _lookup(table, n), _walk(table))
    parts: list[str | InputSlot] = []
    for text in min(filter(None, found), key=len).split("$"):
        parts += [text, _SLOT]
    return layout_fragments(parts[:-1])


def _fold(source: str, breaks: list[int], width: int) -> str:
    """Turn the last fitting separator of each over-wide line into a newline."""
    chars = list(source)
    start, last = 0, None
    for stop in [*breaks, len(source)]:
        if stop - start > width and last is not None:
            chars[last] = "\n"
            start = last + 1
        last = stop
    return "".join(chars)


def moar_cheese_3_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Fold at separators, or keep the line if that is squarer.

    A newline replaces a space one for one, so every slot keeps its offset;
    the space inside ``( )`` is a byte, not a separator.
    """
    layout = request.template_source()
    source = layout.source
    breaks = [
        i for i, c in enumerate(source) if c == " " and source[i - 1 : i + 2] != "( )"
    ]
    words = [
        source[a + 1 : b]
        for a, b in zip([-1, *breaks], [*breaks, len(source)], strict=True)
    ]
    width = balanced_token_width(words, " ")
    folded = TemplateLayout(_fold(source, breaks, width), layout.spans, layout.setters)
    return min(layout, folded, key=lambda candidate: balance_score(candidate.source))
