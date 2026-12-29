"""1-866-025-4037 Boolean program generator.

A bare 0 or 1 prints and halts. Above the leaves, ? reads and chooses a
half. On equal halves, ? k k k X reads once and continues with X.
A table may instead be a flat list of leaves of two rows (:func:`_listed`).
All but the last input, doubling a term that drops arguments, drop the leaves
before theirs; the leaf is the combinator that makes the arguments put after it
read that input and print (:data:`_LEAVES`).
A read at the end of input halts it, whatever leaves are left.
Every table also races a list of its outputs by a weighted sum of the inputs,
the number of ones where it is symmetric: each one read takes that many tails,
then the selected head prints.  A negative weight takes them on a 0.
A table few states answer (:mod:`esolangs.generation.machine`) is walked, one
step's text applied once an input (:func:`_walked`; two adjacent ones at n=12:
141 chars against 2,491).

Size:
    Worst 4T-3 chars through n=5, then at most T+2n+83, the list
    of every input (a list without a middle input is 175 at n=6). n=4 parity: 61 chars,
    n=10 parity: 81 chars, n=10 random 1847: 1,127 chars.
    A list over the number of ones costs 8n+37 chars; a walk of k states
    O(k^2), plus 2 an input.

Decisions:
    Leaves of four rows with annealed arguments were 6% longer on random
    tables at n=12 than two of these, a letter each.
"""

from collections.abc import Callable, Sequence

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.machine import machine, ranked
from esolangs.generation.projection import (
    input_weights,
    read_at,
    readings,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

_I = "`kk"  # k k x = x
_FIRST = "``rkr"  # r k r x y = x
_K = _FIRST  # r k r x y = r x k y = k y x = x
_SKIP = "````?kkk"  # ? k k k X -> X after a read


def _read(one: str, zero: str) -> str:
    """``λa. ? one zero a``: r zero (r (? one) r) a = ? one zero a.

    ``? one zero`` itself is a read waiting to run.  Copied by ``o``, each copy
    reads; shared, as lazy evaluation may, one read answers every copy (the
    2026-12-27 audit: 67 wrong of 128 rows at n=6).  This form holds no read
    until applied, so each application reads in nodes of its own.
    """
    return f"``r{zero}``r`?{one}r"


# q q (o (o k)) P f = P (P f).  A frozen searched constant: every term over
# k, o, q, r of up to 6 atoms (11 chars) was normalised on opaque P, f, and the
# first hit is at 5 atoms (notes/size-round-27/one_866_025_4037/twice.py 6).
_TWICE = "``qq`o`ok"
#: Read an input and go on with the drop done twice, and once more on a 1:
#: q R (q TWICE) a = R (q TWICE a), and R x = ? (q (q K)) I x reads, then
#: q (q K) x P f = x P (K f) on a 1 and I x = x on a 0.  The one TWICE is
#: shared across the read rather than written in both of its branches.
_INDEX = f"``q{_read(f'`q`q{_K}', _I)}`q{_TWICE}"

#: What a leaf is applied to: a read, then the terms that print.  With 1 and 0
#: for the last two, a leaf ``s`` before them goes on as
#:
#:     k  ? k k 1 0        k 1 0 = 0 either way
#:     q  ? (k k) k 1 0    k k 1 0 = 1 on a 1, k 1 0 = 0 on a 0
#:     o  ? (k ?) k k 1 0  k ? k 1 0 = 0 on a 1, k k 1 0 = 1 on a 0
#:     r  ? k k k 1 0      k k 1 0 = 1 either way
#:
#: The ? after a print reads the end of input.
_ARGUMENTS = ("k", "?", "k", "k", "`1?", "`0?")
_LEAVES = {"00": "k", "01": "q", "10": "o", "11": "r"}


def one_866_025_4037(truth_table: str) -> str:
    """Build a program printing the table entry after reading all inputs."""
    n = _validate_truth_table(truth_table)
    kept = readings(truth_table, n)
    programs = [
        _tree(truth_table),
        *(_listed(truth_table, used) for used in kept),
        _walked(truth_table, n),
        _constant(truth_table, n),
    ]
    best = min(filter(None, programs), key=len)
    if len(set(truth_table)) == 1:
        return best
    found = [
        lookup
        for used in kept
        for lookup in signed_lookups(input_weights(truth_table, n, essential=used))
    ]
    # A cell is six characters, so a longer list is not written out.
    lists = [_profile_list(*one) for one in found if 6 * len(one.table) < len(best)]
    return min([best, *lists], key=len)


def _constant(truth_table: str, n: int) -> str:
    """Return one skip applied ``n`` times to a constant table's bit."""
    if len(set(truth_table)) > 1:
        return ""
    return _repeated(_SKIP[1:], truth_table[0], n)


def _tree(truth_table: str) -> str:
    """Read inputs down to a bare bit for each run of equal rows."""
    ids = subtree_ids(truth_table)

    parts: list[str] = []

    def draw(depth: int, k: int) -> None:
        if 1 << depth == len(truth_table):
            parts.append(truth_table[k])
            return
        low, high = 2 * k, 2 * k + 1
        # A skip is longer than a read and a second leaf.
        above = 2 << depth == len(truth_table)
        if not above and ids[depth + 1][low] == ids[depth + 1][high]:
            parts.append(_SKIP)
        else:
            parts.append("``?")
            draw(depth + 1, high)
        draw(depth + 1, low)

    draw(0, 0)
    return "".join(parts)


def _listed(truth_table: str, used: list[int]) -> str:
    """Return the list of two-row leaves, or nothing under two inputs.

    A leaf runs one of the two printing arguments once, which reads the ignored
    last inputs first.
    """
    if len(truth_table) < 4:
        return ""
    # The list is of two inputs at least.
    n = max([1, *used]) + 1
    late = len(truth_table).bit_length() - 1 - n
    truth_table = truth_table[:: 1 << late]
    live = [i for i in used if i < n - 1]
    rows = read_at(truth_table, [*live, n - 1], n)
    leaves = [_LEAVES[rows[at : at + 2]] for at in range(0, len(rows), 2)]
    *arguments, one, zero = _ARGUMENTS
    skip = _SKIP * late
    # The drop, done, is followed by the leaf: run it, then the arguments.
    done = f"``r{_thrush([*arguments, skip + one, skip + zero])}{_I}"
    index = _tails(
        done,
        [i in live for i in range(n - 1)],
        lambda _: _INDEX,
        lambda term: f"``q{term}{_SKIP[1:]}",
    )
    # Two k past the last leaf let its rows read the end of input as the rest do.
    leaves += ["k", "k"]
    return "".join(("`" * len(leaves), f"`{index}{_I}", *leaves))


def _profile_list(weights: Sequence[int], outputs: str) -> str:
    """Apply an input one's weight in tails, then select the output head.

    A run of read inputs of one weight applies the step by ``o``; an ignored input
    between runs is a skip.  The outermost term reads first, so the list is wrapped
    from the last input in.
    """
    # r b (r d) s = s b d. Only the head of the last cell is reachable.
    cells = "".join(f"``r{head}`r" for head in outputs[:-1])
    return f"`{_tails(f'{cells}`{_FIRST}{outputs[-1]}', weights, _step)}{_FIRST}"


def _tails(
    term: str,
    weights: Sequence[int],
    step: Callable[[int], str],
    skip: Callable[[str], str] = _SKIP.__add__,
) -> str:
    """Wrap ``term`` in each input's step, the first outermost, or its skip."""
    # H1 f = f term, and (o H) f = f (H f).
    i = len(weights) - 1
    while i >= 0:
        if not (weight := weights[i]):
            term, i = skip(term), i - 1
            continue
        run = 0
        while i >= 0 and weights[i] == weight:
            run, i = run + 1, i - 1
        term = "`" + "`o" * (run - 1) + f"``r{term}{_I}{step(weight)}"
    return term


def _step(weight: int) -> str:
    """Take a list's tail ``weight`` times on a 1, or its negative on a 0."""
    # tail x = x k, k b d = d, and r k t x = t x k repeats it.
    taken = "``rk" * abs(weight) + _I
    return _read(_I, taken) if weight < 0 else _read(taken, _I)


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
    entries = [_read(codes[one], codes[zero]) for zero, one in zip(*moves, strict=True)]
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
