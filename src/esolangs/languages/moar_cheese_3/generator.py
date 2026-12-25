"""moar cheese :3 Boolean program generator: each input's call sets the next one's.

An input is a call of ``n`` or ``y``.  In the tree a node sets both to its halves,
and the last call enqueues the answer.  Two more programs race it:

- Lookup: the answers are queued, and each input keeps one half.  ``K`` makes a
  bit's call enqueue it again and ``Z`` drops it; an input's own byte, queued
  ahead of the table, sets which half gets which.  A pass counts its dequeues by
  names that double.  Runs of four to six answers have names, defined by their
  halves; as a name queues its answers one by one, a run need not fit the
  inputs.  An ignored input's call only sets what its next dispatch sets again.
- Walk: a table few states answer has a name a state, which sets ``n``, ``y`` and
  the answer ``o`` prints if no input comes.

Size:
    O(T) characters: n=4 parity: 51 chars, n=10 random 1847: 898 chars.

Decisions:
    The screening probe's tree, which redefines the dispatch at each node,
    emitted 846 characters at n=6 against 446 for a queue.
"""

from collections import Counter
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import machine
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


def _named(table: str, run: int, names: str) -> tuple[dict[str, str], str]:
    """Return a definition a name, and the names that spell ``table``.

    A run of ``run`` answers used :data:`_USES` times has a name, defined by its
    two halves; the others are spelled by their halves in place, and so on down.
    """
    runs = [table[at : at + run] for at in range(0, len(table), run)]
    uses = Counter(runs)
    often: list[str] = []
    for size in range(run, 1, -1):
        for row in [row for row in uses if len(row) == size]:
            named = uses[row] >= _USES
            often += [row] * named
            for half in (row[: size // 2], row[size // 2 :]):
                uses[half] += 1 if named else uses[row]
    # The short runs first, as the names may run out.
    given = dict(zip(reversed(often), names, strict=False))

    def halves(row: str) -> str:
        return spelled(row[: len(row) // 2]) + spelled(row[len(row) // 2 :])

    def spelled(row: str) -> str:
        return row if len(row) == 1 else given.get(row) or halves(row)

    defined = {name: halves(row) for row, name in given.items()}
    return defined, "".join(map(spelled, runs))


def _table(table: str, run: int, names: str) -> str:
    """Call every answer, by the names of runs of up to ``run``."""
    defined, calls = _named(table, run, names)
    heads = [f"{name}({' '.join(body)})" for name, body in defined.items()]
    return " ".join([*heads, "K", *calls])


def _lookup(table: str, n: int) -> str | None:
    """Queue the answers and halve them an essential input; None without one."""
    kept = essential_inputs(table, n)
    if not kept:
        return None
    units = ["()", *reversed(_NAMES)][: len(kept)]
    answers = read_at(table, kept, n)
    names = _NAMES[: 1 - len(units) or None]
    code = [
        *"$" * kept[0],
        "($) K(0((0)) 1((1))) Z(0() 1())",
        min((_table(answers, run, names) for run in _RUNS), key=len),
        "n(K F(Z)) y(Z F(K))",
        *(f"{name}({half} {half})" for half, name in pairwise(units)),
    ]
    for at, after in zip(kept, [*kept[1:], n], strict=True):
        # The ignored inputs come first, since the dispatch must have the last word.
        code += [*"$" * (after - at - 1), "()"]
        if after < n:
            code.append("($)")
        unit = units.pop()
        code.append(f"{unit} F {unit}")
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
