"""moar cheese :3 Boolean program generator: each input's call sets the next one's.

An input is a call of ``n`` or ``y``.  In the tree a node sets both to its halves,
and the last call enqueues the answer.  Two more programs race it:

- Lookup: the answers are queued once, the inputs' bits interleaved, and each
  input keeps one half; a pass needs no count.  In state ``n`` an answer
  enqueues itself again and the state turns ``y``, in ``y`` it is dropped and
  the state turns ``n``; each ends by calling ``C``.  ``C`` is undefined while
  the table is queued, so the first input's pass runs then; ``C(())`` makes
  each state dequeue the next answer.  A marker queued behind the table ends a
  pass: it queues the next marker and calls the next input, which starts the
  next pass.  Runs of two to seven answers have names, defined by their halves;
  as a name queues its answers one by one, a run need not fit the inputs.
- Walk: a table few states answer has a name a state, which sets ``n``, ``y`` and
  the answer ``o`` prints if no input comes.

Size:
    O(T) characters: n=4 parity: 51 chars, n=10 random 1847: 775 chars.

Decisions:
    The screening probe's tree, which redefines the dispatch at each node,
    emitted 846 characters at n=6 against 446 for a queue.
    The lookup this one replaced (2026-12-27) counted a pass's dequeues by
    names that double; with both raced it won one table in 36 (n=10 greater,
    627 against 643 chars) and none of the random ones.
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
#: Names free for the walk's states; ``$`` marks an input's slot.  F, K and Z
#: named the old lookup's parts and stay out, so a walk keeps its names.
_NAMES = "".join(c for c in map(chr, range(33, 127)) if c not in "$()01FKZnoy")
#: Uses that pay for a name: 7 characters define it and each saves 2.
_USES = 4
#: The lookup's names; ``C`` ends a state.
_LOOKUP_NAMES = (_NAMES + "FKZ").replace("C", "")
#: Answers a name may stand for.
_RUNS = (2, 3, 4, 5, 6, 7)
#: The two states: ``n`` keeps an answer, ``y`` drops one, and each turns the other.
_STATES = "n(0((0) y) 1((1) y) C) y(0(n) 1(n) C)"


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


def _lookup(table: str, n: int) -> str | None:
    """Queue the answers once and halve them by markers; None without an input.

    The first essential input's call stands just before the table, so its pass
    runs as the table is queued.  The last input, if it is input ``n - 1``,
    reads its call at the end and runs the second pass; each other input is
    called by the marker that ends the pass before it, the last marker queuing
    ``o``, which does nothing.
    """
    kept = essential_inputs(table, n)
    if not kept:
        return None
    first = kept[0]
    last = len(kept) > 1 and kept[-1] == n - 1
    order = [first, kept[-1], *kept[1:-1]] if last else kept
    chain = order[2:] if last else order[1:]
    marks = {at: _LOOKUP_NAMES[-1 - i] for i, at in enumerate(chain)}
    # Each marker queues the next; the last queues o, which does nothing.
    follow = dict(pairwise([*(marks[at] for at in chain), "o"]))
    names = _LOOKUP_NAMES[: len(_LOOKUP_NAMES) - len(chain)]
    # Pass j halves by order[j], the j-th bit of an answer's place.
    answers = read_at(table, order[::-1], n)
    tables = []
    for run in _RUNS:
        defined, (spelled,) = named_runs_apart((answers,), run, names, _USES)
        heads = [f"{name}({' '.join(body)})" for name, body in defined.items()]
        tables.append([*heads, *spelled])
    words = min(tables, key=lambda w: len(" ".join(w)))
    code = [_STATES, *"$" * first, "$", *words]
    code += [
        f"{marks[at]}(({follow[marks[at]]}) $)" if at in marks else "$"
        for at in range(first + 1, n - 1 if last else n)
    ]
    if len(kept) == 1:
        return " ".join(code)
    if last:
        start = marks[chain[0]] if chain else "o"
        return " ".join([*code, "C(())", f"({start})", "$"])
    return " ".join([f"({marks[chain[0]]})", *code, "C(())", "()"])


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
    found = (
        _tree(table),
        _constant(table, n),
        _walk(table),
        _lookup(table, n),
    )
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
