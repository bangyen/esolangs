"""One loop that walks a state machine, a pass an input.

Array 0's head carries the state.  A pass leaves ``[0, state]`` there, reads
the bit and doubles the sum, so state and bit name a slot.  A slot runs a SEED
for each unit of the next state and jumps from array ``T``, whose landing is
its non-head sum: the head's SEEDs, which differ by the path, cancel, and all
slots merge.  The pass then pops array 0 down to that head.

``T`` routes to array 0 by a cell, not its head, and pops one index of such a
cell a pass.  The pop lowers the landing, so passes land down a sled; the last
but one is ``v``, a stub's length, and the last lands on the stub, which jumps
by state onto a print: an answer's states share a side of ``y`` more SEEDs.

In order: the print arrays' setup and a jump, the print, the stub, the sled
and the pass, the slots, ``T``'s setup and the first pass.  Past eleven states
the slots come before the stub, and another index reaches them (``_WIDE``).
"""

from collections import Counter
from collections.abc import Callable, Container, Iterable, Sequence
from copy import deepcopy

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.generation.machine import Machine
from esolangs.languages.slow_acv_mammalian._sums import _MODULUS
from esolangs.languages.slow_acv_mammalian.dialect import ARRAYS as _ARRAYS

_IO = 255
#: An even slot is five tokens and a SEED for each earlier state, 16 at most.
_STATES = 11
#: Print arrays by digit.  Array ``k``'s head is a multiple of ``k + 1``, so at
#: most 240 and 248: a last cell that high makes the closing LEAPFROG halt.
_DIGITS = (15, 7)
#: Merge arrays raced, each with how many cells route to array 0.
_MERGES = ((22, 2), (21, 5), (8, 2), (12, 4))
#: Arrays whose doubled sum makes the jump over the slots.
_JUMPS = (1, 3, 8, 17)
_DOUBLE = ["DIGEST", "EXCRETE"]
_JUMP = ["DIGEST", "LEAPFROG"]
#: The index past eleven states: doubled sums wrap the I/O modulus, so its slots
#: land unevenly over 2,700 addresses.  The four SEED runs and three doubling
#: counts are the best of 55 million sampled (2026-12-24) by how many of forty
#: machines their slots hold.  All 959 random machines of 12 to 22 states
#: tried fit, none of 23.  The SEEDs make array 0's head 28, which routes to 5.
_WIDE = [
    *["EXCRETE", *["SEED"] * 22, *_DOUBLE * 3, "ACCEPT", *["SEED"] * 5],
    *[*_DOUBLE * 5, "SEED", *_DOUBLE * 5, *_JUMP],
]
_WIDE_MERGE = 5
_WIDE_HOLE = 6
_WIDE_STATES = 22


class _Arrays:
    """The 23 arrays cell by cell, run as the tokens are emitted."""

    def __init__(self) -> None:
        self.cells = [[0] for _ in range(_ARRAYS)]
        self.at = self.acc = 0
        self.out: list[str] = []

    def run(self, tokens: Iterable[str], bit: int = 0) -> None:
        for token in tokens:
            here = self.cells[self.at]
            self.out.append(token)
            if token == "SEED":
                for step, cells in enumerate(self.cells, 1):
                    cells[0] = (cells[0] + step) % _MODULUS
            elif token == "EXCRETE":
                here.append(self.acc % _IO)
                self.acc = 0
            elif token == "CONSUME":
                self.acc = here.pop((len(here) - 1) // 2)
            elif token == "DIGEST":
                self.acc ^= sum(here)
            elif token == "ACCEPT":
                self.cells[0].append(_ASCII_ZERO + bit ^ self.acc)
            elif token == "SPRINT" and self.acc < len(here):
                self.at = (self.at + here[self.acc]) % _ARRAYS

    def append(
        self, wanted: Container[int], price: Callable[[int], int] = lambda _: 0
    ) -> int | None:
        """Append the cheapest wanted value to the current array, or None."""
        head, *rest = self.cells[self.at]
        options = [
            (seeds + price(value), seeds, value)
            for seeds in range(_MODULUS)
            if (value := ((head + (self.at + 1) * seeds) % _MODULUS + sum(rest)) % _IO)
            in wanted
        ]
        if not options:
            return None
        _, seeds, value = min(options)
        self.run(["SEED"] * seeds + _DOUBLE)
        return value

    def go(self, to: int) -> None:
        """Move to array ``to`` by the current one's head."""
        if self.at != to:
            head, step = self.cells[self.at][0], self.at + 1
            seeds = next(
                seeds
                for seeds in range(_MODULUS)
                if (self.at + (head + step * seeds) % _MODULUS) % _ARRAYS == to
            )
            self.run(["SEED"] * seeds + ["SPRINT"])

    def landing(self) -> int:
        """Return where a jump from the current array lands."""
        return sum(self.cells[self.at][1:])


def _pops(length: int, count: int) -> tuple[list[int], list[int]]:
    """Return the places ``count`` CONSUMEs take of ``length`` cells, and the rest."""
    left = list(range(length))
    return [left.pop((len(left) - 1) // 2) for _ in range(count)], left


def _prints(st: _Arrays) -> None:
    """Give each print array its digit in the middle and a halting last cell."""
    for digit, array in enumerate(_DIGITS):
        st.go(array)
        if digit:
            # An even head makes an odd sum only past the I/O modulus.
            st.append(range(_IO + _ASCII_ZERO + 1 - (_MODULUS - array - 1), _IO))
        else:
            st.run(["EXCRETE"])
        st.append({_ASCII_ZERO + digit})
        st.run(["EXCRETE"])
        st.append(range(_MODULUS - array - 1, _IO))


def _merge(
    st: _Arrays, array: int, routes: int, n: int, low: int, high: int, stub: int
) -> int | None:
    """Fill the merge array so that its first landing is in ``low .. high``.

    Return the sled's length: the pops of all passes but the last two.
    """
    st.go(array)
    length = max(stub + 1, routes + 2) + n + 1
    # A landing past 2,000 takes some twenty cells of 127 on average.
    distant = low > 2000
    length += 10 * distant
    taken = _pops(length, n)[0]
    # At the pass that pops ``stub``, that is the index of a routing cell too.
    far = _pops(length, n - 1)[1][stub]
    home = range(-array % _ARRAYS or _ARRAYS, _IO, _ARRAYS)
    pops = []
    for at in range(1, length):
        # Doubled sums are cheap weight toward a far landing.
        idle = at not in taken and at > routes and at not in (far, length - 1)
        if distant and idle and st.landing() < low:
            st.run(_DOUBLE)
            continue
        if at == taken[n - 2]:
            value = st.append({stub})
        elif at in taken:
            value = st.append(range(1, routes + 1), lambda pop: 3 * pop)
            pops.append(value or 0)
            if at == taken[-1]:
                pops.pop()
        elif at <= routes or at == far:
            value = st.append(home, lambda cell: cell // 2)
        elif at == length - 1:
            now = st.landing()
            sled = sum(pops)
            value = st.append(range(max(1, low + sled - now), high - now + 1))
        else:
            st.run(["EXCRETE"])
            continue
        if value is None:
            return None
    return sum(pops)


def walk(found: Machine, n: int, early: int, late: int, resume: str) -> str | None:
    """Return the shortest loop over ``found``'s ``n`` inputs, or None.

    ``early`` and ``late`` ignored inputs are read before and after them.
    """
    if n < 3 or len(set(found.answers) - {None}) < 2:
        return None
    programs = [
        program
        for array, routes in _MERGES
        if (program := _loop(found, n, early, late, resume, array, routes))
    ]
    if len(found.answers) > _STATES and (
        program := _loop(found, n, early, late, resume, _WIDE_MERGE, 3, wide=True)
    ):
        programs.append(program)
    return min(programs, key=len, default=None)


def _loop(
    found: Machine,
    n: int,
    early: int,
    late: int,
    resume: str,
    array: int,
    routes: int,
    *,
    wide: bool = False,
) -> str | None:
    """Return the loop that merges on ``array``, or None where it does not fit."""
    # The states most moves lead to take the fewest SEEDs.
    into = Counter(after for half in found.moves for after in half)
    order = sorted(
        range(len(found.answers)),
        key=lambda s: (bool(found.answers[s]), -into[s] if wide else 0),
    )
    base = array + _ARRAYS * wide
    # Code 6 is no state's: its sum on a 1 ends in a 0 cell, where no jump fires.
    code = {
        state: base + at + (wide and at >= _WIDE_HOLE) for at, state in enumerate(order)
    }
    states = len(order)
    width = 8 if states <= 4 else 16
    if states > (_WIDE_STATES if wide else _STATES):
        return None

    # From ``[0]`` and the state in the accumulator to its slot.
    index = ["EXCRETE", *["SEED"] * array, *_DOUBLE, "ACCEPT"]
    index += [*_DOUBLE * (width.bit_length() - 1), *_JUMP]
    if wide:
        index = _WIDE
    tokens: dict[int, str] = {}
    size = 0
    for state in order:
        for bit in (0, 1):
            st = _Arrays()
            st.acc = code[state]
            st.run(index[:-1], bit)
            size = len(st.cells[0]) + 1
            to = found.moves[bit][state]
            if wide and to is None:
                continue
            slot = ["DIGEST", "EXCRETE", "SPRINT"]
            slot += ["SEED"] * (0 if to is None else code[to] - base) + _JUMP
            if not _put(tokens, st.landing(), slot):
                return None
    first, end = min(tokens), max(tokens) + 1
    clear = ["CONSUME", "SPRINT", *["CONSUME"] * (size - 1)]

    setup = _Arrays()
    _prints(setup)
    zeros = sum(not found.answers[state] for state in order)
    best = None
    for seeds in range(1, _ARRAYS):
        st = _Arrays()
        lands = []
        for state in order:
            st.cells[0], st.acc = [0], code[state]
            onto = ["EXCRETE", *["SEED"] * seeds, *_DOUBLE * 3, *_JUMP]
            st.run(onto[:-1])
            lands.append(st.landing())
        # The first side's extra SEEDs send it to the 0's array.
        extra = (_DIGITS[0] - _DIGITS[1]) % _ARRAYS
        side = lands[zeros] - lands[zeros - 1]
        if side < extra or lands != sorted(lands):
            continue
        shown = ["SPRINT"] * (lands[zeros] - lands[0] - extra) + ["SEED"] * extra
        shown += ["SPRINT"] * (lands[-1] - lands[zeros] + 1) + ["EXCRETE"]
        shown += ["ACCEPT"] * late + ["SEED"] * ((_DIGITS[1] - seeds) % _ARRAYS)
        shown += ["SPRINT", "CONSUME", "PRONOUNCE", *["CONSUME"] * 3, "LEAPFROG"]
        if lands[0] > len(setup.out) + 45:
            best = lands[0], shown, [*clear, *onto]
            break
    if best is None:
        return None
    at, shown, stub = best
    if not _put(tokens, at, shown):
        return None
    low, high = at + len(shown) + len(stub), first - len(clear) - len(index)
    if wide:
        low, high = end + len(stub), end + 2 * _MODULUS
    programs = []
    for jump in _JUMPS:
        program = _laid(
            setup, jump, tokens, end, (at, low, high), (array, routes, n),
            (stub, [*clear, *index]), (code[found.start], early, index), resume, wide,
        )  # fmt: skip
        if program is not None:
            programs.append(program)
    return min(programs, key=len, default=None)


def _laid(
    setup: _Arrays,
    jump: int,
    slots: dict[int, str],
    end: int,
    room: tuple[int, int, int],
    merge: tuple[int, int, int],
    passes: tuple[list[str], list[str]],
    begin: tuple[int, int, list[str]],
    resume: str,
    wide: bool,  # noqa: FBT001
) -> str | None:
    """Jump from array ``jump`` past the slots, and set the merge array up there."""
    st = _Arrays()
    st.run(setup.out)
    st.go(jump)
    if wide:
        end = room[1] + _MODULUS + len(passes[1])
    while st.landing() < end or not st.cells[jump][-1]:
        st.run(_DOUBLE)
    st.run(_JUMP[:1])
    tokens = dict(slots)
    if len(st.out) >= room[0]:
        return None
    _put(tokens, 0, [*st.out, "LEAPFROG"])
    opening = len(tokens) - len(slots)
    target = st.landing()
    st.out = []
    st.run(["EXCRETE"])
    array, routes, n = merge
    stub, body = passes
    if wide:
        # An odd array's head stays even: a token more turns the parity asked.
        trial = deepcopy(st)
        if _merge(trial, array, routes, n, room[1], room[2], len(stub)) is None:
            stub = [*stub, "SPRINT"]
    sled = _merge(st, array, routes, n, room[1], room[2], len(stub))
    if sled is None:
        return None
    lands = st.landing() - sled
    st.go(0)
    # Array 0 becomes one 0, then the start state is its head under two cells.
    start, early, index = begin
    st.run(["ACCEPT"] * early + ["EXCRETE", *["CONSUME"] * (early + 1), "EXCRETE"])
    st.run(["SEED"] * start + ["EXCRETE", "CONSUME", "CONSUME", *index])
    if not (
        _put(tokens, lands - len(stub), stub)
        and _put(tokens, lands, ["SPRINT"] * sled + body)
        and _put(tokens, target, st.out)
    ):
        return None
    # The other reading resumes one token earlier; only landings may move.
    if resume == "at":
        tokens = {at if at < opening else at - 1: t for at, t in tokens.items()}
    return " ".join(tokens.get(at, "SEED") for at in range(max(tokens) + 1))


def _put(tokens: dict[int, str], at: int, run: Sequence[str]) -> bool:
    """Write ``run`` from ``at``, or return False where a token stands."""
    spots = range(at, at + len(run))
    if any(spot in tokens for spot in spots):
        return False
    tokens.update(zip(spots, run, strict=True))
    return True
