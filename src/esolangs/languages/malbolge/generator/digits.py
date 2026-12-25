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
from functools import cache
from itertools import product
from typing import Any, NamedTuple

from esolangs.languages.malbolge.descriptor import _DIGITS_N as _DIGITS_N
from esolangs.languages.malbolge.interpreter import _XLAT2, _crazy

from .emitter import _Planner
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
_FINISHES = (("K1",), ("K1", "K2"), ("K2", "K1"))
#: Walked cells past the last working one, for a way back from it.
_TAIL = 15
#: The start walk leaves every word once in 94 cells: room for each three times.
_WALKED_STOP = _LANDING + 1 + 3 * 94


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
#: A group's ``(u, v)`` at trits 1, 2 and 3.
type _Choice = tuple[tuple[int, int], ...]
#: A group's reads: ``None`` takes an input, a character is held.
type _Reads = tuple[int | None, ...]
#: Trits 1..3 of the reads ``'0'`` and ``'1'`` (48, 49), which agree there.
_READ_TRITS = tuple(ord("0") // 3**k % 3 for k in range(1, _ASCII_BIT_TRITS))


def _swap(groups: int, group: int) -> str:
    """Return which output ``group`` swaps 1 and 2 in, if either.

    With five groups every digit is taken.  The gadget omits ``(2, 2)``, so the
    top digit would be 0 for some rows, whose cells the code needs, and some
    readout all 2s, whose cell is past the store.
    """
    return {1: "u", _D_GROUPS - 1: "v"}.get(group, "") if groups == _D_GROUPS else ""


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


def _readout(cells: Iterable[tuple[int, ...]], reads: Iterable[int]) -> int:
    """Return ``S`` after every group folds in, its digits rotated to the bottom."""
    groups, source, s = list(cells), iter(reads), _ALL1
    for group, init in enumerate(groups):
        values, a = list(init), 0
        for op in _GADGET:
            if op == "/":
                a = next(source)
            elif op[0] == "K":
                a = _CONSTS[int(op[1])]
            else:
                a = values[int(op)] = _crazy(a, values[int(op)])
        u, v = values[1:]
        swap = _swap(len(groups), group)
        v = _crazy(2, v) if swap == "v" else v
        u = _crazy(2, u) if swap == "u" else u
        s = _rot(_crazy(_rot(_crazy(v, s)), u))
    for _ in range(_WORD_TRITS - _TRITS_PER_DIGIT * len(groups)):
        s = _rot(s)
    return s


def _held_reads(n: int, groups: int) -> Iterator[tuple[_Reads, ...]]:
    """Yield the ways to hold the reads past the first ``n - 1``, in the last groups.

    Only the last group chooses: its digit is the table's highest.
    """
    free = [min(_READS, max(0, n - 1 - _READS * group)) for group in range(groups)]
    first = [(None,) * count + (_ZERO,) * (_READS - count) for count in free[:-1]]
    for last in product((None, _ZERO, _ONE), repeat=_READS):
        if last.count(None) == free[-1]:
            yield (*first, last)


class _Cells(NamedTuple):
    """The working cells, and every word known when the code starts."""

    constants: tuple[int, ...]
    s: int
    gadget: tuple[tuple[int, ...], ...]
    two: int
    copy: int
    negate: int
    known: dict[int, int]


def _copies(value: int) -> bool:
    """Return whether ``p`` over ``value``, then the copy's cell, keeps the input."""
    return all(
        _crazy(_crazy(read, value), _ANSWER_WORDS["01"]) == read
        for read in (_ZERO, _ONE)
    )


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


def _allocate(groups: int) -> Iterator[_Cells]:
    """Yield the working cells for each address the last group can give the table.

    Each is the first free cell that can hold its word: a pointer cell set aside
    holds any instruction character, and past the landing the start walk leaves one
    of two words a cell, as it runs ``o`` or ``j`` there.  Of the constants that
    keep ``S`` alive a group takes those whose three cells lie lowest.
    """
    free = {
        **{cell: {_char_for(op, cell) for op in _ACTIVE} for cell in _SPARED},
        **{
            cell: {_g(cell), _jumped(cell)}
            for cell in range(_LANDING + 1, _WALKED_STOP)
        },
    }
    known = {cell: target - 1 for cell, target in _pointers()[0].items()}
    known |= {_SINKS[label] + _PAST: word for label, word in _ANSWER_WORDS.items()}

    def first(known: dict[int, int]) -> dict[int, int]:
        return {
            word: next(c for c in free if word in free[c] and c not in known)
            for word in _SOURCE_BYTES
        }

    def take(known: dict[int, int], test: Callable[[int], bool]) -> int:
        cell, word = min((c, w) for w, c in first(known).items() if test(w))
        known[cell] = word
        return cell

    def folds(s: tuple[int, ...], group: int) -> dict[tuple[int, ...], list[_Choice]]:
        found: dict[tuple[int, ...], list[_Choice]] = {}
        for choice in product(*(_preimages(read) for read in _READ_TRITS)):
            if (after := _fold(s, choice, _swap(groups, group))) is not None:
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
    for group in range(groups):
        ways = {
            after: lowest(known, choices)
            for after, choices in folds(s, group).items()
            if group == groups - 1 or folds(after, group + 1)
        }
        if group < groups - 1:
            s = min(ways, key=ways.__getitem__)
            _, cells, words = ways[s]
            gadget.append(cells)
            known.update(zip(cells, words, strict=True))
    for _, cells, words in ways.values():
        held = known | dict(zip(cells, words, strict=True))
        two = take(held, (_BOOTSTRAP[2] + 1).__eq__) if groups == _D_GROUPS else 0
        copy, negate = take(held, _copies), take(held, _negates)
        walked = range(_LANDING + 1, max(held) + 1 + _TAIL)
        held = {c: _g(c) for c in walked} | held
        yield _Cells(constants, accumulator, (*gadget, cells), two, copy, negate, held)


class _Digits(NamedTuple):
    """One arity's build: code, table cell per prefix, words."""

    code: dict[int, int]
    tables: tuple[int, ...]
    words: int


@cache
def _digits(n: int) -> _Digits:
    """Build ``n`` inputs with the lowest table that lies past its code."""
    groups = max(_LEAST_GROUPS, -(-(n - 1) // _READS))
    layouts = []
    for cells in _allocate(groups):
        words = [_known_words(cells, group) for group in range(groups)]
        for finish, held in product(_FINISHES, _held_reads(n, groups)):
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
            layouts.append((top, digits, cells, finish, held))

    def bound(pick: Callable[[list[int]], int], layout: tuple[Any, ...]) -> int:
        return int(layout[0]) + sum(
            pick(digit) * _DIGIT_RADIX**group for group, digit in enumerate(layout[1])
        )

    for layout in sorted(layouts, key=lambda layout: bound(max, layout)):
        top, digits, cells, finish, held = layout
        highest = bound(max, layout) + 1
        if highest >= _WORDS:
            break
        code, end = _emit(cells, held, finish)
        if end <= bound(min, layout) + 1:
            tables = [top + 1]
            for group, digit in enumerate(digits):
                tables = [t + d * _DIGIT_RADIX**group for t in tables for d in digit]
            return _Digits(code, tuple(tables), highest + 1)
    raise AssertionError("no table lies past the code")


def _known_words(cells: _Cells, group: int) -> dict[tuple[int, ...], int]:
    """Return the readout for each of ``group``'s reads, every other read ``'0'``."""
    groups = len(cells.gadget)
    values = [tuple(cells.known[c] for c in trio) for trio in cells.gadget]
    before, after = _READS * group, _READS * (groups - 1 - group)
    return {
        reads: _readout(values, ((_ZERO,) * before + reads + (_ZERO,) * after))
        for reads in product((_ZERO, _ONE), repeat=_READS)
    }


def _finish(word: int, finish: tuple[str, ...]) -> int:
    """Return the table address a readout ends as after ``finish``'s steps."""
    for step in finish:
        word = _crazy(word, _ALL1) if step == "K1" else _crazy(_ALL2, word)
    return word


def _start(cells: _Cells) -> tuple[dict[int, int], _Planner]:
    """Return the start's characters and the planner past it.

    ``j`` sends the data pointer to 127, three steps on it reads a ``o``'s 126,
    and ``i`` lands there: the pointer cells are never run.  The walk past them runs
    ``j`` where a working cell needs the word that leaves, and those send the data
    pointer back among the pointer cells, which it only reads.
    """
    seek, walk = 8, 3
    start = max(cells.known) + 1
    walked = range(_LANDING + 1, start)
    jumps = [cell for cell in walked if cells.known[cell] != _g(cell)]
    known: list[int | None] = [cells.known.get(c) for c in range(start)]
    d = _LANDING + 1 + walk + 1
    for cell in walked:
        if cell in jumps:
            # Ahead of the walk a cell still holds the character it runs.
            unrun = _char_for("j", d) if d in jumps else _f(d)
            word = unrun if d >= cell else known[d]
            assert word is not None
            d = word
        d += 1
    first = {seek: "j", seek + walk + 1: "i"} | dict.fromkeys(jumps, "j")
    source_words = {c: w for c, w in cells.known.items() if c < _LANDING}
    return source_words | _program(first), _Planner(start, d, known)


def _emit(
    cells: _Cells, held: tuple[_Reads, ...], finish: tuple[str, ...]
) -> tuple[dict[int, int], int]:
    """Return the program below the table, and the cell after its last."""
    program, main = _start(cells)
    twos, ones, zeros, fill = cells.constants
    answers = {label: sink + _PAST for label, sink in _SINKS.items()}

    def constant(answer: str) -> None:
        # One p from all-2 turns 69 into '0' and 71 into '1', the next turns it back.
        main.op("*", twos)
        main.op("p", answers[answer])

    # A starts at 0, so a cell of 0 and 1 trits becomes all-1 and the next one 0.
    # Two rotation runs fill the middle and high trits of all-2.
    main.op("p", ones)
    main.op("p", zeros)
    main.op("p", twos)
    for turns in _RUNS:
        for _ in range(turns):
            main.op("*", fill)
        main.op("p", twos)
    main.op("*", ones)
    main.op("p", cells.s)
    main.op("p", cells.s)
    s = cells.s
    constants = {"K1": ones, "K2": twos}
    for group, (trio, hold) in enumerate(zip(cells.gadget, held, strict=True)):
        reads = iter(hold)
        for op in _GADGET:
            if op == "/" and (character := next(reads)) is not None:
                answer = "00" if character == _ZERO else "11"
                constant(answer)
                if main.a != character:
                    constant(answer)
            elif op == "/":
                main.raw("/")
            elif op[0] == "K":
                main.op("*", constants[op])
            else:
                main.op("p", trio[int(op)])
        # A swap is p with A = 2, made by p over a 0 with units trit 2 from all-1.
        swap = _swap(len(held), group)
        if swap == "v":
            for op, cell in (("*", ones), ("p", cells.two), ("p", trio[2])):
                main.op(op, cell)
        main.op("p", s)
        if swap == "u":
            for op, cell in (("*", ones), ("p", cells.two), ("p", trio[1])):
                main.op(op, cell)
        main.op("*", s)
        main.op("p", trio[1])
        main.op("*", trio[1])
        s = trio[1]
    for _ in range(_WORD_TRITS - _TRITS_PER_DIGIT * len(held)):
        main.op("*", s)
    readout = s
    for step in finish:
        if step == "K2":
            main.op("*", twos)
        else:
            readout = ones
        main.op("p", readout)
    main.raw("/")
    main.op("p", cells.copy)
    main.op("p", answers["01"])
    constant("01")
    main.op("p", cells.negate)
    main.op("p", answers["10"])
    for answer in ("00", "11"):
        if main.mem[answers[answer]] != _ANSWER_WORDS[answer]:
            constant(answer)
    main.op("*", twos)
    main.goto(readout)
    for op in "jj" + "j" * _pointers()[2] + "o" * _PAST + "p<v":
        main.raw(op)
    return program | _program(main.code), main.c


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
