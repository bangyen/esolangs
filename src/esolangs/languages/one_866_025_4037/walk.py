"""1-866-025-4037 state-machine walk: one step's text applied once an input.

The state (:mod:`esolangs.generation.machine`) is a function picking the next
state from the entries it is applied to: a selector, or a count of tails to
take off their list.  A step is ``q P``: ``X`` becomes ``s -> X (P s)``, and
``o^r (K X)`` applied to ``q P`` does that r times with one copy of it.  The
entries are the next states, the last ones the answers.  Either ``P`` reads
and then picks the entries, so the machine walks the inputs from the last, or
the entries each read, after the state's own reads, and it walks them as given.
Two numbers' bits are walked in step where ``? (q P_1) (q P_0)`` reads the
first's to pick the step that will read the second's (:func:`paired`).

Size:
    O(k^2) for k states, plus 2 chars an input.  n=12: two adjacent ones 123
    chars against 593, contains 01011 299 against 2,079, longest run parity
    1,269 against 6,315; the narrow mod-3 counter at n=16, 133 against the
    shared route's 877.
"""

from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from itertools import chain
from math import isqrt

from esolangs.generation.machine import STATES, Machine, machine, paired, ranked
from esolangs.generation.projection import essential_inputs, read_at

_I = "`kk"  # k k x = x
_FIRST = "``rkr"  # r k r x y = x
_K = "``rkr"  # r k r x y = r x k y = k y x = x
_SKIP = "````?kkk"  # ? k k k X -> X after a read


#: ``q (? I I) X``: the step for an ignored input, ``? I I s`` being ``s``.  A
#: bare skip would read as ``X`` is applied, ahead of the steps' own reads.
_IGNORE = f"``q``?{_I}{_I}"


def _thrush(entries: Sequence[str]) -> str:
    """``s -> s e_0 .. e_last``: r e t s = t s e, and t is the rest."""
    term = _I
    for entry in entries:
        term = f"``r{entry}{term}"
    return term


def _list(entries: Sequence[str]) -> str:
    """A cell a head: r b (r d) s = s b d."""
    cells = "".join(f"``r{head}`r" for head in entries[:-1])
    return f"{cells}`{_FIRST}{entries[-1]}"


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


def _tail(j: int) -> str:
    """Take ``j`` tails, tail x = x k being ``rk: spelled out, or by o."""
    return min("``rk" * j + _I, f"`{'`o' * j}`{_K}{_I}`rk", key=len)


#: A state's code among ``k``, and what a state is applied to for its entries.
type _Encoding = tuple[
    Callable[[int, int], str], Callable[[Sequence[str]], Sequence[str]]
]

_ENCODINGS: tuple[_Encoding, ...] = (
    (_select, lambda entries: entries),
    (lambda _, j: _tail(j), lambda entries: (_list(entries), _FIRST)),
)


def _reading(zero: Sequence[str], one: Sequence[str], *, select: bool) -> str:
    """Return the ``P`` that reads after the state's reads, by the encoding."""
    if select:
        return _thrush([f"``?{b}{a}" for a, b in zip(zero, one, strict=True)])
    return _thrush((f"``?{_list(one)}{_list(zero)}", _FIRST))


def _walks(found: Machine, *, forward: bool) -> Iterator[tuple[str, str, str]]:
    """Yield the step ``P``, the answers and the start under each encoding."""
    k = len(found.answers)
    for encode, hold in _ENCODINGS:
        codes = [encode(k, state) for state in range(k)]
        sizes = [len(code) for code in codes]
        moves, answers, start = ranked(found, sizes.__getitem__)
        zero, one = ([codes[to] for to in half] for half in moves)
        if not forward:
            step = f"``?{_thrush(hold(one))}{_thrush(hold(zero))}"
        else:
            step = _reading(zero, one, select=encode is _select)
        base = _thrush(hold(["01"[answer] for answer in answers]))
        yield step, base, codes[start]


def _chain(step: str, base: str, kept: Sequence[int], n: int) -> str:
    """Wrap ``base`` in a step a kept input, and one reading nothing else."""
    term, i = base, kept[0]
    while i < n:
        run = 0
        while i + run in kept:
            run += 1
        if not run:
            term, i = _IGNORE + term, i + 1
            continue
        spelled = f"``q{step}" * run + term
        term = min(f"`{'`o' * run}`{_K}{term}`q{step}", spelled, key=len)
        i += run
    return term


def walked(table: str, n: int, limit: int) -> str | None:
    """Return the shortest walk, or None without one worth trying.

    Each state's code is named at least twice and they average over 2k chars,
    so no walk past ``sqrt(limit / 2)`` states is shorter than ``limit``.  The
    forward walk needs every input essential: a skip there reads out of turn.
    """
    kept = essential_inputs(table, n)
    if not kept:
        return None
    states = min(STATES, isqrt(limit // 2) + 1)
    reduced = read_at(table, kept, n)
    backward = read_at(reduced, list(range(len(kept)))[::-1], len(kept))
    machines = [(False, machine(backward, states))]
    if len(kept) == n:
        machines.append((True, machine(table, states)))
    return min(
        (
            # Ignored first inputs are read before the walk is applied.
            f"{_SKIP * kept[0]}`{_chain(step, base, kept, n)}{start}"
            for forward, found in machines
            if found
            for step, base, start in _walks(found, forward=forward)
        ),
        key=len,
        default=None,
    )


def walk_halves(table: str, n: int) -> Iterator[str]:
    """Yield the walks of ``table`` that take two numbers' bits in step.

    The steps wait on the state, which only the answers force, so the first
    number is read before any of them runs and reads its bit of the second.
    """
    if (found := paired(table, n)) is None:
        return
    rows, answers = [*zip(*found.moves, strict=True)], found.answers
    k, half = len(answers), n // 2
    uses = Counter(to for to in chain([0], *rows) if to is not None)
    for encode, hold in _ENCODINGS:
        codes = [encode(k, state) for state in range(k)]
        cheap = sorted(range(k), key=lambda state: len(codes[state]))
        used = sorted(range(k), key=lambda state: -uses[state])
        code: dict[int | None, int] = dict(zip(used, cheap, strict=True))
        # A move no row makes takes the state spelled shortest.
        code[None] = cheap[0]
        old = sorted(range(k), key=code.__getitem__)
        zero, one = (
            _reading(
                [codes[code[rows[state][first]]] for state in old],
                [codes[code[rows[state][first + 1]]] for state in old],
                select=encode is _select,
            )
            for first in (0, 2)
        )
        step = f"``?`q{one}`q{zero}"
        base = _thrush(hold(["01"[bool(answers[state])] for state in old]))
        spelled = f"`{step}" * half + base
        repeated = f"`{'`o' * half}`{_K}{base}{step}"
        yield f"`{min(spelled, repeated, key=len)}{codes[code[0]]}"
