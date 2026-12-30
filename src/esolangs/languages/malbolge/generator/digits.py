"""Malbolge's boolean build: a positional address, so no row collides.

A readout word has ten trits, five two-trit *digits*, and three input bits
have eight values, so a digit can hold three bits outright: every row pair owns
its own cell, with no hashing, no shared cells and no decoder.

A 16-op *gadget* over three fresh cells reads three inputs and leaves
them injectively in trit 0 of cells 1 and 2 (``u`` and ``v``); ``crazy`` works
trit by trit, so trits 1..9 of those cells stay constant whatever the input.
The accumulator ``S`` then takes one digit per group: ``p`` over ``S`` with
``A = v`` (bijective in ``v`` because ``S``'s trit 0 is 1), ``*`` rotates ``S``,
``p`` over cell 1 with ``A = S`` (bijective in ``u`` because the rotated trit 0
is 2), ``*`` again.  At trits already holding digits the constants are 2 and
1 -- ``crazy``'s two bijective rows -- so no earlier digit is lost, and the
cells' source characters are chosen so that every untouched trit of ``S``
arrives at trit 0 holding exactly the 1 or 2 it needs (:func:`_allocate`).

Three groups serve up to ten inputs, four up to thirteen and five up to sixteen.
Rotations then bring the digits down to the low trits.  The untouched trits, which
the last group's constants set, are the address of the whole table.
Reads past the inputs are held at a constant, in the last groups.
Where the last group has at most two free reads, a *short* group races it: each
free read is six page ops over one cell, and a group with none is rotations only
(at five and six inputs the group before is short and the last one empty).  A
short layout ships only if every prefix decodes to its own cell.

The code runs around the table: where it meets a table cell it goes on past it, by
an ``i`` over a source character that rotations have turned into an address
(:class:`.emitter._Pieces`).  A swap of 1 and 2 in the last full group makes the
digit it leaves out 0, so the table starts at cell 730, not 6,562, at n=13 to 15.

The row's cell ``S + 1`` holds a character naming one of four answers as a
function of the last input -- ``0``, ``1``, ``x`` or ``not x``
(:mod:`.pointers`).  Every row runs the same ``j``s to one of four cells and
prints ``p`` over it.  Two are source characters; the other two are written from
the last input, which is read just before.
Seventeen inputs would need 65,536 cells, more than the store; they use
the packed decoder (:mod:`.packed`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from functools import cache, lru_cache
from itertools import pairwise, product
from typing import NamedTuple

from esolangs.languages.malbolge.descriptor import _DIGITS_N as _DIGITS_N
from esolangs.languages.malbolge.interpreter import _XLAT2, _crazy

from .emitter import _NEAR, _Jump, _Pieces, _Planner, _UnplacedError
from .isa import (
    _ACTIVE,
    _ALL1,
    _ALL2,
    _ASCII_BIT_TRITS,
    _CONSTS,
    _DIGIT_RADIX,
    _ONE_OPERAND,
    _SOURCE_BYTES,
    _TRITS_PER_DIGIT,
    _WORD_TRITS,
    _WORDS,
    _ZERO_OPERAND,
    _char_for,
    _f,
    _g,
    _program,
    _render,
    _rot,
)
from .pointers import _LANDING, _PAST, _SINKS, _SPARED, _pointers, _table_char

#: Reads per gadget group.
_READS = _DIGIT_RADIX.bit_length() - 1
#: The fewest groups whose table can lie past the code, and the most.
_LEAST_GROUPS, _D_GROUPS = 3, _WORD_TRITS // _TRITS_PER_DIGIT
_ZERO, _ONE = ord("0"), ord("1")
#: The source words of the answer cells.  ``p`` with ``A`` all-2 prints the first
#: two; the last input is written over the others.
_ANSWER_WORDS = {
    "00": _ZERO_OPERAND,
    "11": _ONE_OPERAND,
    "01": 45,
    "10": 43,
}
#: The words the constants grow from: all-2, all-1, 0 and the run filling all-2.
_BOOTSTRAP = (80, 40, 37, 78)
#: The rotations of the run before each ``p`` over all-2.
_RUNS = (4, 3)
#: The ways to finish a readout, each a permutation of its trits: ``p`` over all-1
#: (``K1``) and ``p`` from all-2 (``K2``).
_FINISHES: tuple[tuple[str, ...], ...] = (("K1",), ("K1", "K2"), ("K2", "K1"))
#: Walked cells past the last working one, for a way back from it.
_TAIL = 15
#: The fewest free cells between two of the table's that code goes on in.
_LEAST_GAP = 300
#: The start walk leaves every word once in 94 cells: room for each three times.
_WALKED_STOP = _LANDING + 1 + 3 * 94
#: The start's ``j`` cell, and the steps from it to its ``i``.
_SEEK, _WALK = 8, 3
#: The ``i`` reads this cell's character, so the walk must run ``o`` there.
_POINTER = _LANDING + 1 + _WALK

# Short last groups.  Where the last group has at most two free reads, each
# free read can instead be one chain of page ops over a single cell ``v``:
# ``/``, ``p v``, ``* twos``, ``p v``, ``p S``, ``* S``.  Over the read's word
# ``v' = crazy(all-2, crazy(read, v))`` is 2 at every trit holding a digit,
# which keeps it, and the crazy table keeps the two reads apart at trit 0, which
# ``p S`` folds in.  Rotations
# fill the group's two trits.  A group with no free read is rotations only.
# These layouts race the shipped ones; a short layout is kept only if its every
# prefix decodes to its own listed cell (:func:`_decodes`), else the race falls
# back to the other candidates, the shipped layouts among them.
#: No free read in the last group: rotations only (S0).
_ROTATIONS_ONLY = True
#: One free read in the last group: one chain (S1).
_ONE_CHAIN = True
#: Two free reads in the last group: two chains (S2).
_TWO_CHAINS = True
#: No free read in the last group and one or two in the one before (n=5, 6):
#: that group short, the last rotations only (SE).
_EARLY_SHORT = True
#: The finishes a short layout adds to :data:`_FINISHES`: ``p`` from all-2, and
#: none (SF).
_SHORT_FINISHES: tuple[tuple[str, ...], ...] = (("K2",), ())
# The candidates form a fixed finite list, so the race always finishes: the
# short group's base is one of the _SHORT_BASES lowest-celled folds of the group
# before it (40), and its chain cells are drawn from the free words with trit 0
# below 2, lowest cell first: one cell of the first _SHORT_WORDS (94, every word)
# for one read; for two, the first of _SHORT_FIRST (8) and the second of
# _SHORT_WORDS.  At most 40 x 94 x 5 finishes layouts for one read, and
# 40 x 8 x 94 x 5 for two.
_SHORT_BASES, _SHORT_FIRST, _SHORT_WORDS = 40, 8, 94


def _digit_gadget() -> tuple[str, ...]:
    """Factor the two output trits into a read group's gadget tokens."""
    x_cell, y_cell, z_cell = "0", "1", "2"
    # At trit 0 the prefix leaves X = 2(1-x), Y = 2(1-y), Z = 1-z,
    # with A = Z. Here C(a, b) is crazy modulo 3.
    read_x, read_y = ("/", x_cell), ("/", y_cell)
    prepare_xy = ("K2", x_cell, "K2", y_cell)
    read_z = ("/", z_cell)
    prefix = (*read_x, *read_y, *prepare_xy, *read_z)
    # F = C(Z, X) = 2(1-x) + xz. Then U = C(F, Y) = 1+x-y-xyz.
    fold_u = (x_cell, y_cell)
    # Keep F in x_cell so Q = C(U, F) can recover the other digit.
    # If x=0, F=2 and U is 0 or 1, so Q=2. If x=1, F=z and
    # U is 2 for y=0, else 1-z. Thus Q=2 iff x=0 or (z=1 and y=0).
    # C(1, Q) retains 2 and maps 0 and 1 to 0. Applying C to that
    # result and Z gives 2-x for z=0 and xy for z=1.
    return (*prefix, *fold_u, x_cell, "K1", x_cell, z_cell)


_GADGET = _digit_gadget()

#: A trit of ``S`` already holding a digit, in :func:`_fold`.
_DIGIT = -1
#: Leads a short group's cells in ``_Cells.gadget``: the chain cells follow.
_SHORT = -1
#: A group's ``(u, v)`` at trits 1, 2 and 3.
type _Choice = tuple[tuple[int, int], ...]
#: A cell, its word and the rotations that make the word an address.
type _Jumping = tuple[int, int, int]
#: A group's reads: ``None`` takes an input, a character is held.
type _Reads = tuple[int | None, ...]
#: The output of each group that has 1 and 2 swapped, ``u``, ``v`` or none.
type _Swaps = tuple[str, ...]
#: Trits 1..3 of the reads ``'0'`` and ``'1'`` (48, 49), which agree there.
_READ_TRITS = tuple(ord("0") // 3**k % 3 for k in range(1, _ASCII_BIT_TRITS))


def _gadget_trit(read: int, cells: Iterable[int]) -> tuple[int, int]:
    """Return ``(u, v)`` at a trit where every read holds ``read``."""
    values, a = list(cells), 0
    for op in _GADGET:
        if op == "/":
            a = read
        elif op[0] == "K":
            a = int(op[1])
        else:
            a = values[int(op)] = _crazy(a, values[int(op)]) % 3
    return values[1], values[2]


@cache
def _preimages(read: int) -> dict[tuple[int, int], list[tuple[int, ...]]]:
    """Return the cells' trits behind each output where the reads hold ``read``."""
    found: dict[tuple[int, int], list[tuple[int, ...]]] = {}
    for cells in product(range(3), repeat=3):
        found.setdefault(_gadget_trit(read, cells), []).append(cells)
    return found


def _fold(s: tuple[int, ...], choice: _Choice, swap: str) -> tuple[int, ...] | None:
    """Return ``S``'s trits after a group folds in, or ``None`` if it fails.

    ``choice`` is the cells' ``(u, v)`` at trits 1..3; above, every trit
    pattern of 0s and 1s gives the digit constants ``(1, 2)``.  The fold
    needs ``S_0 = 1``, the rotated trit 0 to be 2, ``v_k = 2`` under each
    digit of ``S`` and ``u_k = 1`` under each digit of the rotated ``S``.
    """
    high_trits = _WORD_TRITS - 1 - len(choice)
    u = [0, *(uv[0] for uv in choice), *[1] * high_trits]
    v = [0, *(uv[1] for uv in choice), *[2] * high_trits]
    # The swap is crazy(2, .): A's trits above 0 are 0, which keeps 1s and 2s.
    if swap == "v":
        v = [_crazy(0, x) % 3 for x in v]
    if swap == "u":
        u = [_crazy(0, x) % 3 for x in u]
    if s[0] != 1 or any(x == _DIGIT and v[k] != 2 for k, x in enumerate(s) if k):
        return None
    s1 = [
        _DIGIT,
        *(x if x == _DIGIT else _crazy(v[k], x) % 3 for k, x in enumerate(s) if k),
    ]
    r = s1[1:] + s1[:1]
    if r[0] != 2 or any(x == _DIGIT and u[k] != 1 for k, x in enumerate(r) if k):
        return None
    s2 = [
        _DIGIT,
        *(x if x == _DIGIT else _crazy(x, u[k]) % 3 for k, x in enumerate(r) if k),
    ]
    return tuple(s2[1:] + s2[:1])


def _middles(choice: _Choice) -> Iterator[tuple[int, ...]]:
    """Yield trits 1..3 of three cells, as numbers, whose outputs are ``choice``."""
    options = [
        _preimages(read)[uv] for read, uv in zip(_READ_TRITS, choice, strict=True)
    ]
    for first, second, third in product(*options):
        yield tuple(
            a + 3 * b + 9 * c for a, b, c in zip(first, second, third, strict=True)
        )


def _readout(
    cells: Iterable[tuple[int, ...]], reads: Iterable[int], swaps: _Swaps
) -> int:
    """Return ``S`` after every group folds in, its digits rotated to the bottom."""
    groups, source, s = list(cells), iter(reads), _ALL1
    for group, init in enumerate(groups):
        size = len(init) - 1 if init[0] == _SHORT else _READS
        given = tuple(next(source) for _ in range(size))
        s = _fold_group(s, init, given, swaps[group])
    for _ in range(_WORD_TRITS - _TRITS_PER_DIGIT * len(groups)):
        s = _rot(s)
    return s


@lru_cache(maxsize=1 << 18)
def _fold_group(
    s: int, init: tuple[int, ...], reads: tuple[int, ...], swap: str
) -> int:
    """Return ``S`` once one group, its words ``init``, folds in its reads.

    Layouts share their first groups, so the folds are kept.
    """
    source = iter(reads)
    if init[0] == _SHORT:
        for word in init[1:]:
            s = _rot(_crazy(_crazy(_ALL2, _crazy(next(source), word)), s))
        for _ in range(_TRITS_PER_DIGIT + 1 - len(init)):
            s = _rot(s)
        return s
    values, a = list(init), 0
    for op in _GADGET:
        if op == "/":
            a = next(source)
        elif op[0] == "K":
            a = _CONSTS[int(op[1])]
        else:
            a = values[int(op)] = _crazy(a, values[int(op)])
    u, v = values[1:]
    v = _crazy(2, v) if swap == "v" else v
    u = _crazy(2, u) if swap == "u" else u
    return _rot(_crazy(_rot(_crazy(v, s)), u))


def _held_reads(n: int, groups: int) -> Iterator[tuple[_Reads, ...]]:
    """Yield the ways to hold the reads past the first ``n - 1``, in the last groups.

    Only the last group chooses: its digit is the table's highest.
    """
    free = [min(_READS, max(0, n - 1 - _READS * group)) for group in range(groups)]
    first = [(None,) * count + (_ZERO,) * (_READS - count) for count in free[:-1]]
    for last in product((None, _ZERO, _ONE), repeat=_READS):
        if last.count(None) == free[-1]:
            yield (*first, last)


class _Short(NamedTuple):
    """Where a build's short group goes: after group ``base``, ``free`` reads."""

    base: int
    free: int
    early: bool


def _short(n: int, groups: int) -> _Short | None:
    """Return the short group ``n`` inputs can take, if its piece is on."""
    last = max(0, n - 1 - _READS * (groups - 1))
    before = max(0, n - 1 - _READS * (groups - 2))
    if _EARLY_SHORT and last == 0 and before in (1, 2):
        return _Short(groups - 3, before, early=True)
    if (_ROTATIONS_ONLY, _ONE_CHAIN, _TWO_CHAINS, False)[min(last, _READS)]:
        return _Short(groups - 2, last, early=False)
    return None


def _picks(pool: list[tuple[int, int]], free: int) -> list[tuple[tuple[int, int], ...]]:
    """Return the chain cells a short group of ``free`` reads tries, in order."""
    if free == 1:
        return [(at,) for at in pool[:_SHORT_WORDS]]
    if free == 2:
        return [
            (one, two)
            for one in pool[:_SHORT_FIRST]
            for two in pool[:_SHORT_WORDS]
            if two[0] != one[0]
        ]
    return [()]


def _group_words(cells: _Cells) -> list[tuple[int, ...]]:
    """Return each group's words, a short group's behind its marker."""
    return [
        (_SHORT, *(cells.known[c] for c in trio[1:]))
        if trio[0] == _SHORT
        else tuple(cells.known[c] for c in trio)
        for trio in cells.gadget
    ]


class _Cells(NamedTuple):
    """The working cells, and every word known when the code starts."""

    constants: tuple[int, ...]
    s: int
    gadget: tuple[tuple[int, ...], ...]
    two: int
    copy: int
    negate: int
    known: dict[int, int]
    swaps: _Swaps


@cache
def _copies(value: int) -> bool:
    """Return whether ``p`` over ``value``, then the copy's cell, keeps the input."""
    return all(
        _crazy(_crazy(read, value), _ANSWER_WORDS["01"]) == read
        for read in (_ZERO, _ONE)
    )


@cache
def _negates(value: int) -> bool:
    """Return whether ``p`` from the copy over ``value`` leads to the negation.

    One more over the negation's cell leaves the word that prints it.
    """
    words = [_crazy(_crazy(_ALL2, read), value) for read in (_ONE, _ZERO)]
    return [
        _crazy(_ALL2, _crazy(word, _ANSWER_WORDS["10"])) % 256 for word in words
    ] == [_ZERO, _ONE]


def _jumped(cell: int) -> int:
    """Return the word a ``j`` leaves in ``cell`` once it has run."""
    return ord(_XLAT2[_char_for("j", cell) - _SOURCE_BYTES.start])


@cache
def _free() -> dict[int, set[int]]:
    """Return the words each cell can hold when the code starts.

    A pointer cell set aside holds any instruction character, and past the landing
    the start walk leaves one of two words a cell, as it runs ``o`` or ``j`` there;
    at :data:`_POINTER`, which the start's ``i`` reads first, only ``o``.
    """
    return {
        **{cell: {_char_for(op, cell) for op in _ACTIVE} for cell in _SPARED},
        **{
            cell: {_g(cell)} if cell == _POINTER else {_g(cell), _jumped(cell)}
            for cell in range(_LANDING + 1, _WALKED_STOP)
        },
    }


@cache
def _holders() -> dict[int, list[int]]:
    """Return the cells that can hold each word, in :func:`_free`'s order."""
    found: dict[int, list[int]] = {word: [] for word in _SOURCE_BYTES}
    for cell, words in _free().items():
        for word in words:
            found.setdefault(word, []).append(cell)
    return found


def _allocate(swaps: _Swaps, short: _Short | None = None) -> Iterator[_Cells]:
    """Yield the working cells for each address the last group can give the table.

    Each is the first free cell that can hold its word: a pointer cell set aside
    holds any instruction character, and past the landing the start walk leaves one
    of two words a cell, as it runs ``o`` or ``j`` there.  Of the constants that
    keep ``S`` alive a group takes those whose three cells lie lowest.  With
    ``short``, the short layouts come first (:data:`_SHORT_BASES`).
    """
    groups = len(swaps)
    known = {cell: target - 1 for cell, target in _pointers()[0].items()}
    known |= {_SINKS[label] + _PAST: word for label, word in _ANSWER_WORDS.items()}

    holders = _holders()

    def first(known: dict[int, int]) -> dict[int, int]:
        return {
            word: next(c for c in holders[word] if c not in known)
            for word in _SOURCE_BYTES
        }

    def take(known: dict[int, int], test: Callable[[int], bool]) -> int:
        cell, word = min(
            (next(c for c in holders[w] if c not in known), w)
            for w in _SOURCE_BYTES
            if test(w)
        )
        known[cell] = word
        return cell

    def folds(s: tuple[int, ...], group: int) -> dict[tuple[int, ...], list[_Choice]]:
        found: dict[tuple[int, ...], list[_Choice]] = {}
        for choice in product(*(_preimages(read) for read in _READ_TRITS)):
            if (after := _fold(s, choice, swaps[group])) is not None:
                found.setdefault(after, []).append(choice)
        return found

    def lowest(
        known: dict[int, int], choices: Iterable[_Choice]
    ) -> tuple[int, tuple[int, ...], tuple[int, ...]]:
        # Trit 0 is 0 or 1, since a 2 lets two reads collide, and so is trit 4.
        holding: dict[int, list[tuple[int, int]]] = {}
        for word, cell in sorted(first(known).items(), key=lambda at: at[1]):
            if word % 3 < 2 and word // 81 < 2:
                holding.setdefault(word // 3 % 27, []).append((cell, word))
        found = []
        for middles in {m for choice in choices for m in _middles(choice)}:
            trio: list[tuple[int, int]] = []
            for middle in middles:
                trio += [at for at in holding.get(middle, []) if at not in trio][:1]
            cells, words = zip(*trio, strict=True) if trio else ((), ())
            if len(set(cells)) == _READS:
                found.append((sum(cells), cells, words))
        return min(found)

    constants = tuple(take(known, word.__eq__) for word in _BOOTSTRAP)
    accumulator = take(known, lambda _: True)
    gadget: list[tuple[int, ...]] = []
    s = (1,) * _WORD_TRITS
    bases: list[tuple[tuple[tuple[int, ...], ...], dict[int, int]]] = []
    for group in range(groups):
        ways = {
            after: lowest(known, choices)
            for after, choices in folds(s, group).items()
            if group == groups - 1 or folds(after, group + 1)
        }
        if short and group == short.base:
            # Any fold will do here: no full group follows it.
            relaxed = {
                after: lowest(known, choices)
                for after, choices in folds(s, group).items()
            }
            for after in sorted(relaxed, key=relaxed.__getitem__)[:_SHORT_BASES]:
                _, cells, words = relaxed[after]
                held = known | dict(zip(cells, words, strict=True))
                bases.append(((*gadget, cells), held))
        if group < groups - 1:
            s = min(ways, key=ways.__getitem__)
            _, cells, words = ways[s]
            gadget.append(cells)
            known.update(zip(cells, words, strict=True))
    for base, base_known in bases:
        assert short is not None
        pool = [
            (cell, word)
            for word, cell in sorted(first(base_known).items(), key=lambda at: at[1])
            if word % 3 < 2
        ]
        for pick in _picks(pool, short.free):
            held = base_known | dict(pick)
            two = take(held, (_BOOTSTRAP[2] + 1).__eq__) if any(swaps) else 0
            copy, negate = take(held, _copies), take(held, _negates)
            chain = (_SHORT, *(cell for cell, _ in pick))
            tail = (chain, (_SHORT,)) if short.early else (chain,)
            yield _Cells(
                constants, accumulator, (*base, *tail), two, copy, negate, held, swaps
            )
    for _, cells, words in ways.values():
        held = known | dict(zip(cells, words, strict=True))
        two = take(held, (_BOOTSTRAP[2] + 1).__eq__) if any(swaps) else 0
        copy, negate = take(held, _copies), take(held, _negates)
        yield _Cells(
            constants, accumulator, (*gadget, cells), two, copy, negate, held, swaps
        )


class _Digits(NamedTuple):
    """One arity's build: code, table cell per prefix, words."""

    code: dict[int, int]
    tables: tuple[int, ...]
    words: int


class _Layout(NamedTuple):
    """A way to place one arity's table: its digits, and the address they add to."""

    top: int
    digits: list[list[int]]
    cells: _Cells
    finish: tuple[str, ...]
    held: tuple[_Reads, ...]

    def tables(self) -> list[int]:
        """Return the table's cells, by row pair."""
        tables = [self.top + 1]
        for group, digit in enumerate(self.digits):
            tables = [t + d * _DIGIT_RADIX**group for t in tables for d in digit]
        return tables

    def last(self) -> int:
        """Return the table's last cell."""
        highest = (max(d) * _DIGIT_RADIX**k for k, d in enumerate(self.digits))
        return self.top + 1 + sum(highest)


def _layouts(n: int, swaps: _Swaps) -> Iterator[_Layout]:
    """Yield the tables ``n`` inputs can have with those outputs swapped."""
    groups = len(swaps)
    for cells in _allocate(swaps, _short(n, groups)):
        words = [_known_words(cells, group) for group in range(groups)]
        finishes, helds = _FINISHES, list(_held_reads(n, groups))
        if cells.gadget[-1][0] == _SHORT:
            # A short group's reads are all free; the others hold as before.
            finishes += _SHORT_FINISHES
            helds = [
                tuple(
                    (None,) * (len(trio) - 1) if trio[0] == _SHORT else hold
                    for trio, hold in zip(cells.gadget, helds[0], strict=True)
                )
            ]
        for finish, held in product(finishes, helds):
            digits = [
                [
                    _finish(word, finish) // _DIGIT_RADIX**group % _DIGIT_RADIX
                    for reads, word in at.items()
                    if all(h in (None, r) for h, r in zip(hold, reads, strict=True))
                ]
                for group, (at, hold) in enumerate(zip(words, held, strict=True))
            ]
            top = _finish(next(iter(words[0].values())), finish)
            top -= top % _DIGIT_RADIX**groups
            yield _Layout(top, digits, cells, finish, held)


def _digits(n: int) -> _Digits:
    """Build ``n`` inputs with the shortest program, the code around the table."""
    pieces = (_ROTATIONS_ONLY, _ONE_CHAIN, _TWO_CHAINS, _EARLY_SHORT, _SHORT_FINISHES)
    return _built(n, pieces)


@cache
def _built(n: int, pieces: tuple[object, ...]) -> _Digits:
    """Build ``n`` inputs with the short-group ``pieces`` as they are switched."""
    del pieces  # The cache's key: the switches are read where they apply.
    groups = max(_LEAST_GROUPS, -(-(n - 1) // _READS))
    layouts = [at for swaps in _swaps(n, groups) for at in _layouts(n, swaps)]
    best: _Digits | None = None
    for layout in sorted(layouts, key=_Layout.last):
        if layout.last() + 1 >= (best.words if best else _WORDS):
            break
        tables = layout.tables()
        if layout.cells.gadget[-1][0] == _SHORT and not _decodes(layout, tables):
            continue
        if built := _emit(layout, _gaps(tables)):
            code, end = built
            words = max(end, layout.last() + 1)
            if best is None or words < best.words:
                best = _Digits(code, tuple(tables), words)
    assert best is not None, "no table leaves the code room"
    return best


def _decodes(layout: _Layout, tables: list[int]) -> bool:
    """Say whether every prefix's readout lands on its own listed cell.

    One decode and compare: a short group's digits are read off with the other
    reads held at ``'0'``, which a short group need not keep apart.  The prefixes
    run as a tree, a group at a time, and the first miss ends it.
    """
    if len(set(tables)) != len(tables):
        return False
    values, held, swaps = _group_words(layout.cells), layout.held, layout.cells.swaps
    turns = _WORD_TRITS - _TRITS_PER_DIGIT * len(values)

    def lands(group: int, s: int, prefix: int) -> bool:
        if group == len(values):
            for _ in range(turns):
                s = _rot(s)
            return _finish(s, layout.finish) + 1 == tables[prefix]
        hold = held[group]
        free = hold.count(None)
        for value, bits in enumerate(product((_ZERO, _ONE), repeat=free)):
            given = iter(bits)
            reads = tuple(next(given) if h is None else h for h in hold)
            after = _fold_group(s, values[group], reads, swaps[group])
            if not lands(group + 1, after, prefix << free | value):
                return False
        return True

    return lands(0, _ALL1, 0)


def _swaps(n: int, groups: int) -> list[_Swaps]:
    """Return the outputs to swap: none, or one of the last group with no held read.

    The gadget omits ``(2, 2)``, and a swap makes that a digit of 0, so the table
    leaves the first of every nine blocks to the code.  Below ten inputs it is less
    than one block of 729 cells.  With five groups another swap keeps the readouts
    off all 2s, whose cell is past the store.
    """
    first = {1: "u"} if groups == _D_GROUPS else {}
    if n == _DIGITS_N:
        # The packed decoder builds on these addresses.
        ways = [{groups - 1: "v"}]
    else:
        full = (n - 1) // _READS - 1
        ways = [{}, *({full: output} for output in "uv" if full > 1)]
    return [
        tuple((first | way).get(group, "") for group in range(groups)) for way in ways
    ]


def _gaps(tables: Iterable[int]) -> list[tuple[int, int]]:
    """Return the runs of free cells between the table's, and past it."""
    ordered = [-1, *sorted(tables), _WORDS]
    return [(a + 1, b) for a, b in pairwise(ordered) if b - a > _LEAST_GAP]


def _jump_cell(known: dict[int, int], lo: int, hi: int) -> _Jumping | None:
    """Return a free cell, its word and the turns that lead to ``lo`` or little past.

    The cheapest by the walks back to it, the cells passed over at ``lo`` and those
    it adds to the start.
    """
    top = max(known)
    filled = _filled(known)
    filled |= {c: _g(c) for c in range(max(filled) + 1, _WALKED_STOP + _TAIL)}
    main = _Planner(0, 0, [filled.get(cell) for cell in range(max(filled) + 1)])
    # A walk back is one command at least: price every lead at that first, and
    # walk only those that could still beat the cheapest found.
    leads = []
    for cell, words in _free().items():
        if cell in known or cell >= _WALKED_STOP - 1:
            continue
        for word in words:
            v = word
            for turns in range(1, _WORD_TRITS):
                v = _rot(v)
                if lo <= v < hi - _LEAST_GAP // 2:
                    rest = v - lo + max(0, cell - top)
                    leads.append((2 * turns + rest, cell, word, turns, rest))
    best: tuple[int, int, int, int] | None = None
    backs: dict[int, int] = {}
    for least, cell, word, turns, rest in sorted(leads):
        if best is not None and least > best[0]:
            break
        if cell not in backs:
            main.d = cell + 1
            backs[cell] = len(main.route(cell))
        found = (turns * (backs[cell] + 1) + rest, cell, word, turns)
        best = found if best is None else min(best, found)
    return best[1:] if best else None


def _filled(known: dict[int, int]) -> dict[int, int]:
    """Return ``known`` and the words the start walk leaves in the other cells."""
    walked = range(_LANDING + 1, max(known) + 1 + _TAIL)
    return {cell: _g(cell) for cell in walked} | known


def _known_words(cells: _Cells, group: int) -> dict[tuple[int, ...], int]:
    """Return the readout for each of ``group``'s reads, every other read ``'0'``."""
    values = _group_words(cells)
    sizes = [len(t) - 1 if t[0] == _SHORT else _READS for t in cells.gadget]
    before, after = sum(sizes[:group]), sum(sizes[group + 1 :])
    return {
        reads: _readout(
            values, ((_ZERO,) * before + reads + (_ZERO,) * after), cells.swaps
        )
        for reads in product((_ZERO, _ONE), repeat=sizes[group])
    }


def _finish(word: int, finish: tuple[str, ...]) -> int:
    """Return the table address a readout ends as after ``finish``'s steps."""
    for step in finish:
        word = _crazy(word, _ALL1) if step == "K1" else _crazy(_ALL2, word)
    return word


def _start(
    cells: _Cells, end: int, jumps: list[_Jump]
) -> tuple[dict[int, int], _Pieces]:
    """Return the start's characters and the planner past it.

    ``j`` sends the data pointer to 127, three steps on it reads a ``o``'s 126,
    and ``i`` lands there: the pointer cells are never run.  The walk past them runs
    ``j`` where a working cell needs the word that leaves, and those send the data
    pointer back among the pointer cells, which it only reads.
    """
    seek, walk = _SEEK, _WALK
    start = max(cells.known) + 1
    walked = range(_LANDING + 1, start)
    leaping = [cell for cell in walked if cells.known[cell] != _g(cell)]
    known: list[int | None] = [cells.known.get(c) for c in range(start)]
    d = _LANDING + 1 + walk + 1
    for cell in walked:
        if cell in leaping:
            # Ahead of the walk a cell still holds the character it runs.
            unrun = _char_for("j", d) if d in leaping else _f(d)
            word = unrun if d >= cell else known[d]
            if word is None:
                # A leap lands on a cell nothing has set (short layouts).
                raise _UnplacedError
            d = word
        d += 1
    first = {seek: "j", seek + walk + 1: "i"} | dict.fromkeys(leaping, "j")
    source_words = {c: w for c, w in cells.known.items() if c < _LANDING}
    return source_words | _program(first), _Pieces(start, d, known, end, jumps)


def _emit(
    layout: _Layout, gaps: list[tuple[int, int]]
) -> tuple[dict[int, int], int] | None:
    """Return the program around the table, in the fewest pieces, and its end."""
    known = dict(layout.cells.known)
    jumps: list[_Jump] = []
    (first, end), *others = gaps
    while True:
        cells = layout.cells._replace(known=_filled(known))
        if first or end - _NEAR <= max(cells.known):
            return None
        try:
            program, main = _run(layout, cells, end, jumps.copy())
        except _UnplacedError:
            return None
        if main.close():
            return program | _program(main.code), main.c
        found = None
        while others and not found:
            lo, hi = others.pop(0)
            found = _jump_cell(known, lo, hi)
        if not found:
            return None
        cell, known[cell], turns = found
        jumps.append(_Jump(cell, turns, hi))


def _short_group(main: _Pieces, trio: tuple[int, ...], s: int, twos: int) -> None:
    """Fold a short group's reads into ``S``, one chain each, then rotate."""
    for v in trio[1:]:
        main.step("/")
        for op, cell in (("p", v), ("*", twos), ("p", v), ("p", s), ("*", s)):
            main.step(op, cell)
    for _ in range(_TRITS_PER_DIGIT + 1 - len(trio)):
        main.step("*", s)


def _finished(
    main: _Pieces, finish: tuple[str, ...], s: int, constants: tuple[int, ...]
) -> int:
    """Emit ``finish``'s steps over the readout; return the cell that holds it."""
    twos, ones, *_ = constants
    readout = s
    for step in finish:
        if step == "K2":
            main.step("*", twos)
        else:
            readout = ones
        main.step("p", readout)
    return readout


def _run(
    layout: _Layout, cells: _Cells, end: int, jumps: list[_Jump]
) -> tuple[dict[int, int], _Pieces]:
    """Return the start's characters and the planner past the last command."""
    finish, held = layout.finish, layout.held
    program, main = _start(cells, end, jumps)
    twos, ones, zeros, fill = cells.constants
    answers = {label: sink + _PAST for label, sink in _SINKS.items()}

    def constant(answer: str) -> None:
        # One p from all-2 turns 69 into '0' and 71 into '1', the next turns it back.
        main.step("*", twos)
        main.step("p", answers[answer])

    # A starts at 0, so a cell of 0 and 1 trits becomes all-1 and the next one 0.
    # Two rotation runs fill the middle and high trits of all-2.
    main.step("p", ones)
    main.step("p", zeros)
    main.step("p", twos)
    for turns in _RUNS:
        for _ in range(turns):
            main.step("*", fill)
        main.step("p", twos)
    main.step("*", ones)
    main.step("p", cells.s)
    main.step("p", cells.s)
    s = cells.s
    constants = {"K1": ones, "K2": twos}
    for group, (trio, hold) in enumerate(zip(cells.gadget, held, strict=True)):
        if trio[0] == _SHORT:
            _short_group(main, trio, s, twos)
            continue
        reads = iter(hold)
        for op in _GADGET:
            if op == "/" and (character := next(reads)) is not None:
                answer = "00" if character == _ZERO else "11"
                constant(answer)
                if main.a != character:
                    constant(answer)
            elif op == "/":
                main.step("/")
            elif op[0] == "K":
                main.step("*", constants[op])
            else:
                main.step("p", trio[int(op)])
        # A swap is p with A = 2, made by p over a 0 with units trit 2 from all-1.
        swap = cells.swaps[group]
        if swap == "v":
            for op, cell in (("*", ones), ("p", cells.two), ("p", trio[2])):
                main.step(op, cell)
        main.step("p", s)
        if swap == "u":
            for op, cell in (("*", ones), ("p", cells.two), ("p", trio[1])):
                main.step(op, cell)
        main.step("*", s)
        main.step("p", trio[1])
        main.step("*", trio[1])
        s = trio[1]
    for _ in range(_WORD_TRITS - _TRITS_PER_DIGIT * len(held)):
        main.step("*", s)
    readout = _finished(main, finish, s, cells.constants)
    main.step("/")
    main.step("p", cells.copy)
    main.step("p", answers["01"])
    constant("01")
    main.step("p", cells.negate)
    main.step("p", answers["10"])
    for answer in ("00", "11"):
        if main.mem[answers[answer]] != _ANSWER_WORDS[answer]:
            constant(answer)
    main.step("*", twos)
    main.step("j", readout)
    for op in "j" + "j" * _pointers()[2] + "o" * _PAST + "p<v":
        main.step(op)
    return program, main


def _digits_program(truth_table: str, n: int) -> str:
    """Fill the build's table cells with the characters of the answer pairs."""
    code, tables, words = _digits(n)
    program = dict(code)
    for row, cell in enumerate(tables):
        program[cell] = _table_char(cell, truth_table[2 * row : 2 * row + 2])
    return _render(program, words)


@cache
def _readouts() -> tuple[int, ...]:
    """Return the readout of each fifteen-bit prefix, which the packed decoder uses."""
    return tuple(cell - 1 for cell in _digits(_DIGITS_N).tables)
