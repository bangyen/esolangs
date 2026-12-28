"""moar cheese :3 Boolean program generator: each input's call sets the next one's.

An input is a call of ``n`` or ``y``.  In the tree a node sets both to its halves,
and the last call enqueues the answer.  More programs race it:

- Lookup: the answers are queued once, the inputs' bits interleaved, and each
  input keeps one half; a pass needs no count.  In state ``n`` an answer
  enqueues itself again and the state turns ``y``, in ``y`` it is dropped and
  the state turns ``n``; each ends by calling ``C``.  ``C`` is undefined while
  the table is queued, so the first input's pass runs then; ``C(())`` makes
  each state dequeue the next answer.  A marker queued behind the table ends a
  pass: it queues the next marker and calls the next input, which starts the
  next pass.  Runs of two to seven answers have names, defined by their halves;
  as a name queues its answers one by one, a run need not fit the inputs.
  Re-Pair then names the most frequent adjacent pair of what is spelled.
- Stopped lookup: every input after the first is a bare call at the top
  level.  One marker ``M((M))`` ends each pass by queueing itself again and not
  calling ``C``, so the pass unwinds to the top level, where the next input
  starts the next one; ``M(o)`` before the last input makes the marker do
  nothing, so the last pass drops it.
- Walk: a table few states answer has a name a state, which sets ``n``, ``y`` and
  the answer ``o`` prints if no input comes.  A set that every path into its
  state already leaves in force is left out, a state named once is spelled
  where it is named, and the answer may be the queue itself.

Size:
    O(T) characters: n=4 parity: 36 chars, n=10 random 1847: 725 chars.

Decisions:
    The screening probe's tree, which redefines the dispatch at each node,
    emitted 846 characters at n=6 against 446 for a queue.
    The lookup this one replaced (2026-12-27) counted a pass's dequeues by
    names that double; with both raced it won one table in 36 (n=10 greater,
    627 against 643 chars) and none of the random ones.
"""

from collections import Counter
from heapq import heappop, heappush
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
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
#: The stopped lookup's marker, and the names left for its answers.
_MARK = "M"
_DATA_NAMES = _LOOKUP_NAMES.replace(_MARK, "")
#: Answers a name may stand for.
_RUNS = (2, 3, 4, 5, 6, 7)
#: The two states: ``n`` keeps an answer, ``y`` drops one, and each turns the other.
_STATES = "n(0((0) y) 1((1) y) C) y(0(n) 1(n) C)"
#: Where a walk keeps its answer: ``o``, or the queue holding a 0 or a 1 first.
_REGISTERS = (None, 0, 1)
#: A letter no state sets, and one whose value differs by the path in.
_UNSET, _MIXED = "U", "T"
#: A state's sets, by letter, and the letters' values on entry to a state.
type _Sets = list[dict[str, int]]
type _Env = dict[str, int | str]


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


def _repair(
    tokens: list[str], names: list[str]
) -> tuple[dict[str, tuple[str, str]], list[str]]:
    """Re-Pair (Larsson and Moffat): name the most frequent adjacent pair, again.

    The standard greedy pass with a fixed threshold, not a search: while a pair
    is used ``_USES`` times or more (counted without overlap, ``aaa`` once), the
    first most frequent one in order gets the next name, ``X(a b)`` in 7
    characters, and every use, left to right, becomes ``X``.

    The tokens are a linked list and each pair keeps its places, so a round
    touches only the pairs beside its uses; a heap keyed by uses and first
    place picks the pair.  Rescanning every token a round grew with the names
    given: x5.29 from n=12 to n=14 (weekly 52408973100).
    """
    tok, size = list(tokens), len(tokens)
    nxt, prv = [*range(1, size), -1], [-1, *range(size - 1)]
    places: dict[tuple[str, str], set[int]] = {}
    for at in range(size - 1):
        places.setdefault((tok[at], tok[at + 1]), set()).add(at)
    chosen: dict[tuple[str, str], tuple[int, int]] = {}
    heap: list[tuple[int, int, tuple[str, str]]] = []

    def uses(pair: tuple[str, str]) -> list[int]:
        # Left to right without overlap: a place right after one used is not.
        at = sorted(places[pair])
        if pair[0] != pair[1]:
            return at
        kept = [at[0]]
        for place in at[1:]:
            if nxt[kept[-1]] != place:
                kept.append(place)
        return kept

    def rank(pair: tuple[str, str]) -> None:
        if not places.get(pair):
            places.pop(pair, None)
            chosen.pop(pair, None)
            return
        count = len(places[pair]) if pair[0] != pair[1] else len(uses(pair))
        key = (count, min(places[pair]))
        if chosen.get(pair) != key:
            chosen[pair] = key
            heappush(heap, (-key[0], key[1], pair))

    for pair in list(places):
        rank(pair)
    names, defined = list(names), {}
    while names:
        while heap and chosen.get(heap[0][2]) != (-heap[0][0], heap[0][1]):
            heappop(heap)
        if not heap or -heap[0][0] < _USES:
            break
        pair = heap[0][2]
        name = names.pop(0)
        defined[name] = pair
        touched = {pair}
        for at in uses(pair):
            right = nxt[at]
            for left in (prv[at], at, right):
                if left >= 0 and nxt[left] >= 0:
                    side = (tok[left], tok[nxt[left]])
                    places[side].discard(left)
                    touched.add(side)
            tok[at], nxt[at] = name, nxt[right]
            if nxt[at] >= 0:
                prv[nxt[at]] = at
            for left in (prv[at], at):
                if left >= 0 and nxt[left] >= 0:
                    side = (tok[left], tok[nxt[left]])
                    places.setdefault(side, set()).add(left)
                    touched.add(side)
        for side in touched:
            rank(side)
    return defined, _linked(tok, nxt, 0 if size else -1)


def _linked(tok: list[str], nxt: list[int], at: int) -> list[str]:
    """Return the linked list's tokens from ``at`` to its end (-1)."""
    out = []
    while at >= 0:
        out.append(tok[at])
        at = nxt[at]
    return out


def _spell(answers: str, names: str) -> list[str]:
    """Name runs of answers, then pairs by Re-Pair; the shortest at any run size."""
    best: list[str] | None = None
    for run in _RUNS:
        defined, (spelled,) = named_runs_apart((answers,), run, names, _USES)
        heads = [f"{name}({' '.join(body)})" for name, body in defined.items()]
        pairs, tokens = _repair(list(spelled), [c for c in names if c not in defined])
        for words in (
            [*heads, *spelled],
            [*heads, *(f"{x}({a} {b})" for x, (a, b) in pairs.items()), *tokens],
        ):
            if best is None or len(" ".join(words)) < len(" ".join(best)):
                best = words
    assert best is not None
    return best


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
    code = [_STATES, *"$" * first, "$", *_spell(answers, names)]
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


def _stop(table: str, n: int) -> str | None:
    """Queue the answers once; every input after the first starts its own pass.

    None under two essential inputs.  The first one's pass runs as the table is
    queued, as in :func:`_lookup`; then ``C(())`` and the one marker ``M``.  An
    ignored input past the second essential one runs with ``C(o)``.
    """
    kept = essential_inputs(table, n)
    if len(kept) < 2:
        return None
    first = kept[0]
    answers = read_at(table, kept[::-1], n)
    code = [_STATES, *"$" * first, "$", *_spell(answers, _DATA_NAMES)]
    code += "$" * (kept[1] - first - 1)
    # "() || Dequeue a byte and execute it as an instruction": the marker runs
    # M((M)), queues itself and calls nothing, so the pass returns to the top
    # level, as the page's cyclic-tag rule 1(...) () returns after its ().
    code += ["C(())", f"{_MARK}(({_MARK}))", _MARK]
    ends = True
    for at in range(kept[1], n):
        if (at in kept) != ends:
            # "Any undefined instruction || Do nothing": o is never defined, so
            # C(o) lets an ignored input's call start no pass.
            ends = at in kept
            code.append("C(())" if ends else "C(o)")
        if at == kept[-1]:
            # M(o), not M(): the last pass drops the marker, which does nothing.
            code.append(f"{_MARK}(o)")
        code.append("$")
    return " ".join(code)


def _analysed(found: Machine, sets: _Sets, init: _Env) -> bool:
    """Say whether every path keeps every move and answer the machine needs.

    The value of ``n``, ``y`` and ``o`` on entry to each state, joined over
    every path into it: a state's sets, then what was in force before.  An
    unset letter is a call that does nothing, so it is a move only to itself.
    """
    entry: list[_Env | None] = [None] * len(found.answers)
    entry[found.start] = dict(init)
    changed = True
    while changed:
        changed = False
        for state, before in enumerate(entry):
            if before is None:
                continue
            after = {**before, **sets[state]}
            for letter, moves in zip("ny", found.moves, strict=True):
                if (to := moves[state]) is None:
                    continue
                if after[letter] == _UNSET and to == state:
                    continue
                if after[letter] != to:
                    return False
                if (old := entry[to]) is None:
                    entry[to] = dict(after)
                    changed = True
                    continue
                for key, value in old.items():
                    if value not in (after[key], _MIXED):
                        old[key] = _MIXED
                        changed = True
    return all(
        before is None
        or answer is None
        or {**before, **sets[state]}["o"] == int(answer)
        for state, (before, answer) in enumerate(zip(entry, found.answers, strict=True))
    )


def _unset_loops(found: Machine, sets: _Sets, init: _Env) -> _Sets:
    """Leave ``n`` or ``y`` undefined if it only ever moves a state to itself."""
    for letter, moves in zip("ny", found.moves, strict=True):
        if all(to in (state, None) for state, to in enumerate(moves)):
            trial = [{k: v for k, v in kept.items() if k != letter} for kept in sets]
            if _analysed(found, trial, init):
                sets = trial
    return sets


def _drop_inherited(found: Machine, sets: _Sets, init: _Env) -> _Sets:
    """Drop each set, in a fixed order, that every path in leaves in force."""
    for state in range(len(sets)):
        for letter in "oyn":
            if letter in sets[state]:
                trial = [dict(kept) for kept in sets]
                del trial[state][letter]
                if _analysed(found, trial, init):
                    sets = trial
    return sets


def _inlined(found: Machine, sets: _Sets, refs: Counter[int]) -> set[int]:
    """Return the states named once, not the start, that do not name themselves."""
    return {
        state
        for state, kept in enumerate(sets)
        if state != found.start
        and refs[state] == 1
        and not any(kept.get(letter) == state for letter in "ny")
    }


def _walk(table: str, register: int | None = None) -> str | None:
    """Name a state each; None past the names or the states tried.

    ``register`` None prints ``o``; a 0 or a 1 is the queue's first answer, which
    each state's answer replaces.
    """
    if (found := machine(table, len(_NAMES))) is None:
        return None
    sets: _Sets = []
    for state, answer in enumerate(found.answers):
        kept = {
            letter: to
            for letter, moves in zip("ny", found.moves, strict=True)
            if (to := moves[state]) is not None
        }
        if answer is not None:
            kept["o"] = int(answer)
        sets.append(kept)
    init: _Env = {"n": _UNSET, "y": _UNSET}
    init["o"] = _UNSET if register is None else register
    if not _analysed(found, sets, init):
        raise AssertionError("a walk that sets every letter must answer every row")
    sets = _drop_inherited(found, _unset_loops(found, sets, init), init)
    refs = Counter(kept[c] for kept in sets for c in "ny" if c in kept)
    inline = _inlined(found, sets, refs)
    named = [
        state
        for state in range(len(sets))
        if state not in inline and (state != found.start or refs[state])
    ]
    names = dict(zip(named, _NAMES, strict=False))

    def body(state: int, entry: str | None = None) -> str:
        letters = [c for c in "ony" if c in sets[state]]
        if entry in letters:
            # The letter that entered an inlined body is set last, so no body
            # runs on after it redefines itself.
            letters.remove(entry)
            letters.append(entry)
        parts = []
        for c in letters:
            to = sets[state][c]
            if c == "o":
                # "() || Dequeue a byte": the old answer, an undefined 0 or 1,
                # runs and does nothing.
                parts.append(f"o(({to}))" if register is None else f"() ({to})")
            else:
                parts.append(f"{c}({body(to, c) if to in inline else names[to]})")
        return " ".join(parts)

    code = [f"({register})"] * (register is not None)
    code += [f"{names[state]}({body(state)})" for state in named]
    if found.start in names:
        code.append(names[found.start])
    elif start := body(found.start):
        code.append(start)
    code += "$" * (len(table).bit_length() - 1)
    return " ".join([*code, *"o" * (register is None)])


def moar_cheese_3_request(request: GenerationRequest) -> TemplateLayout:
    """Emit the template through the declared generation request interface."""
    n = _validate_truth_table(request.table)
    table = request.table
    found = (
        _tree(table),
        _constant(table, n),
        _lookup(table, n),
        _stop(table, n),
        *(_walk(table, register) for register in _REGISTERS),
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
