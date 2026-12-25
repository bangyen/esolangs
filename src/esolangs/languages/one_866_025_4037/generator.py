"""1-866-025-4037 Boolean program generator.

A bare 0 or 1 prints and halts. Above the leaves, ? reads and chooses a
half. On equal halves, ? k k k X reads once and continues with X.
Ignored last inputs are read by the prints (:func:`_coded`).
From two inputs a leaf may stand for four rows: the tree is then applied to
shared arguments, and the leaf is a short combinator that makes them read the
last two inputs and print (:data:`_LEAVES`).
Every table also races a list of its outputs by a weighted sum of the inputs,
the number of ones where it is symmetric: each one read takes that many tails,
then the selected head prints.  A negative weight takes them on a 0.
A table few states answer (:mod:`esolangs.generation.machine`) is walked, one
step's text applied once an input (:func:`_walked`; two adjacent ones at n=12:
123 chars against 2,491).

Size:
    Worst 4T-3 chars through n=4, then at most 2T+33. n=4 parity: 57 chars,
    n=10 parity: 69 chars, n=10 random 1847: 1,651 chars.
    A list over the number of ones costs 8n+31 chars; a walk of k states
    O(k^2), plus 2 an input.
"""

from collections.abc import Mapping, Sequence

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.machine import machine, ranked
from esolangs.generation.projection import input_weights, signed_lookups
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

_I = "`kk"  # k k x = x
_FIRST = "``rkr"  # r k r x y = x
_K = _FIRST  # r k r x y = r x k y = k y x = x
_SKIP = "````?kkk"  # ? k k k X -> X after a read

#: What a tree over four-row leaves is applied to, and the leaf for each answer
#: list.  Found by annealing the arguments for short leaves: a head combinator
#: only rearranges what follows it, so distinct leaves make the arguments read
#: the last two inputs and answer differently.  Each read comes before the
#: print, and no argument copied by o prints twice.
_ARGUMENTS = ("```?`kko``rr?", "`r`rk", "`ko", "k", "o", "`1r", "`0r")
_LEAVES = {
    "0000": "`ok",
    "0001": "`ro",
    "0010": "`qr",
    "0011": "`q`rr",
    "0100": "r",
    "0101": "`rr",
    "0110": "`q`qr",
    "0111": "`q`oq",
    "1000": "`rk",
    "1001": "``qor",
    "1010": "q",
    "1011": "o",
    "1100": "`rq",
    "1101": "`r`oo",
    "1110": "`kk",
    "1111": "`qk",
}


def one_866_025_4037(truth_table: str) -> str:
    """Build a program printing the table entry after reading all inputs."""
    n = _validate_truth_table(truth_table)
    programs = [
        _tree(truth_table, {"0": "0", "1": "1"}),
        _coded(truth_table),
        _walked(truth_table, n),
        _constant(truth_table, n),
    ]
    best = min(filter(None, programs), key=len)
    if len(set(truth_table)) == 1:
        return best
    found = signed_lookups(input_weights(truth_table, n))
    # A cell is six characters, so a longer list is not written out.
    lists = [_profile_list(*one) for one in found if 6 * len(one.table) < len(best)]
    return min([best, *lists], key=len)


def _constant(truth_table: str, n: int) -> str:
    """Return one skip applied ``n`` times to a constant table's bit."""
    if len(set(truth_table)) > 1:
        return ""
    return _repeated(_SKIP[1:], truth_table[0], n)


def _tree(truth_table: str, leaves: Mapping[str, str]) -> str:
    """Read inputs down to a leaf for each run of rows ``leaves`` spells."""
    held = len(next(iter(leaves)))
    ids = subtree_ids(truth_table)

    parts: list[str] = []

    def draw(depth: int, k: int) -> None:
        if held << depth == len(truth_table):
            parts.append(leaves[truth_table[k * held : (k + 1) * held]])
            return
        low, high = 2 * k, 2 * k + 1
        # A skip is longer than a read and a second leaf.
        above = held << depth + 1 == len(truth_table)
        if not above and ids[depth + 1][low] == ids[depth + 1][high]:
            parts.append(_SKIP)
        else:
            parts.append("``?")
            draw(depth + 1, high)
        draw(depth + 1, low)

    draw(0, 0)
    return "".join(parts)


def _coded(truth_table: str) -> str:
    """Return the tree over four-row leaves, or nothing under two inputs.

    The tree leaves out ignored last inputs: a leaf runs one of the two
    printing arguments once, which reads them first.
    """
    if len(truth_table) < 4:
        return ""
    ids = subtree_ids(truth_table)
    late = 0
    while len(ids[-1 - late]) > 4 and ids[-1 - late][::2] == ids[-1 - late][1::2]:
        late += 1
    *arguments, one, zero = _ARGUMENTS
    skip = _SKIP * late
    arguments += [skip + one, skip + zero]
    tree = _tree(truth_table[:: 1 << late], _LEAVES)
    return "".join(("`" * len(arguments), tree, *arguments))


def _profile_list(weights: Sequence[int], outputs: str) -> str:
    """Apply an input one's weight in tails, then select the output head.

    A run of read inputs of one weight applies the step by ``o``; an ignored input
    between runs is a skip.  The outermost term reads first, so the list is wrapped
    from the last input in.
    """
    # r b (r d) s = s b d. Only the head of the last cell is reachable.
    cells = "".join(f"``r{head}`r" for head in outputs[:-1])
    return f"`{_tails(f'{cells}`{_FIRST}{outputs[-1]}', weights)}{_FIRST}"


def _tails(term: str, weights: Sequence[int]) -> str:
    """Wrap a list in the reads that take its tails."""
    # H1 f = f data, and (o H) f = f (H f).
    i = len(weights) - 1
    while i >= 0:
        if not (weight := weights[i]):
            term, i = _SKIP + term, i - 1
            continue
        run = 0
        while i >= 0 and weights[i] == weight:
            run, i = run + 1, i - 1
        term = "`" + "`o" * (run - 1) + f"``r{term}{_I}{_step(weight)}"
    return term


def _step(weight: int) -> str:
    """Take a list's tail ``weight`` times on a 1, or its negative on a 0."""
    # tail x = x k, k b d = d, and r k t x = t x k repeats it.
    taken = "``rk" * abs(weight) + _I
    return f"``?{_I}{taken}" if weight < 0 else f"``?{taken}{_I}"


def _thrush(entries: Sequence[str]) -> str:
    """``s -> s e_0 .. e_last``: r e t s = t s e, and t is the rest."""
    term = _I
    for entry in entries:
        term = f"``r{entry}{term}"
    return term


def _wrap(term: str, times: int) -> str:
    """λa. term, ``times`` times: r term k a = k a term = term."""
    return "``r" * times + term + "k" * times


def _select(width: int, j: int) -> str:
    """λa_0 .. a_{width-1}. a_j; later arguments pass through to a_j.

    Built from k, q and r only: o would copy an argument.
    """
    rest = width - 1 - j
    if rest == 0:
        return _I if j == 0 else _wrap("k", j - 1)
    # Exhaustive search through 13 characters found the core for rest = 2;
    # q c K a = K (c a) drops one more after it.
    core = _K if rest == 1 else "``q" * (rest - 2) + "``qr`q``rkk" + _K * (rest - 2)
    return _wrap(core, j)


def _walked(truth_table: str, n: int) -> str:
    """Return the walk of the table's state machine, or nothing without one.

    A state is a selector: it picks the next one from the entries it is applied
    to, each reading an input to choose between its moves, and at the end picks
    the answer.  The step ``q P`` makes ``X`` into ``s -> X (P s)``.
    """
    if (found := machine(truth_table)) is None:
        return ""
    k = len(found.answers)
    codes = [_select(k, state) for state in range(k)]
    moves, answers, start = ranked(found, lambda state: len(codes[state]))
    entries = [
        f"``?{codes[one]}{codes[zero]}" for zero, one in zip(*moves, strict=True)
    ]
    step = "`q" + _thrush(entries)
    base = _thrush(["01"[answer] for answer in answers])
    chain = min(f"`{step}" * n + base, _repeated(step, base, n), key=len)
    return f"`{chain}{codes[start]}"


def _repeated(step: str, base: str, n: int) -> str:
    """Apply ``step`` to ``base`` n times: o^n (K base) step, with one copy."""
    return f"`{'`o' * n}`{_K}{base}{step}"


def one_866_025_4037_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return one_866_025_4037(request.table)
