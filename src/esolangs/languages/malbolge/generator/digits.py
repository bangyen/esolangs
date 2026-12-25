"""Malbolge's boolean build: a positional address, so no row collides.

A readout word has ten trits, five two-trit *digits*, and three input bits
have eight values, so a digit can hold three bits outright: fifteen address
bits fill the word and every row pair owns its own cell, with no hashing, no
shared cells and no decoder.

A 16-op *gadget* over three fresh walked cells reads three inputs and leaves
them injectively in trit 0 of cells 1 and 2 (``u`` and ``v``); ``crazy`` works
trit by trit, so trits 1..9 of those cells stay constant whatever the input.
The accumulator ``S`` then takes one digit per group: ``p`` over ``S`` with
``A = v`` (bijective in ``v`` because ``S``'s trit 0 is 1), ``*`` rotates ``S``,
``p`` over cell 1 with ``A = S`` (bijective in ``u`` because the rotated trit 0
is 2), ``*`` again.  At trits already holding digits the constants are 2 and
1 -- ``crazy``'s two bijective rows -- so no earlier digit is lost, and the
cells' walked ``g`` values are chosen so that every untouched trit of ``S``
arrives at trit 0 holding exactly the 1 or 2 it needs (:func:`_d_outputs`,
:func:`_d_inits`).  After five groups
``S`` is back in its own alignment: digit ``k`` is input group ``k``.

Each digit misses one of its nine values.  The top digit must miss ``(0, 0)``
to leave room for code, and the first fixed hub digit must miss ``(2, 2)``.
Swapping one gadget trit in each group gives those gaps after the fold.
Every readout lies in 6561..59039, and continuation pages use missing digit blocks.

Fewer than sixteen inputs hold ``16 - n`` of the fifteen reads at a
constant, three per group from the last group, a group's leading reads first:
``'1','0','1'`` in the last group, which starts its tables low, and ``'0'``
in the others.  A held read is ``p`` with ``A = all-2`` over a cell holding 69
(``crazy(all-2, 69) == 48``), which leaves 48 there and 69 again after the
next such ``p``, so one cell serves every held read of a digit.

The hubs sit on walked cells below the code.  Of the 729-cell blocks no table
cell enters, the first holds three stubs and the next two the pages where the
code goes on; the fourth stub has its own place.  The source ends just past
its highest live cell.

The row's cell ``S + 1`` holds a label character naming one of four answers
as a function of the last input -- ``0``, ``1``, ``x`` or ``not x`` -- and
the answer stub reads that input (:mod:`.core`).
Seventeen inputs would need 65,536 cells, more than the store; they use
the packed decoder (:mod:`.packed`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from functools import cache
from typing import NamedTuple

from esolangs.languages.malbolge.descriptor import _DIGITS_N as _DIGITS_N
from esolangs.languages.malbolge.interpreter import _crazy

from .core import (
    _ANSWER,
    _ENTRY,
    _HUB_CHAIN,
    _HUB_SEEDS,
    _K_CELL,
    _OPERAND_CHAIN,
    _T_HELPERS,
    _T_LABELS,
    _T_LOW,
    _build_constants,
    _chain,
    _emit_chain,
    _main_planner,
    _operand_cells,
    _prime,
    _s01,
    _stub,
    _table_char,
    _walker,
)
from .emitter import _Page, _Planner
from .isa import (
    _ALL1,
    _ASCII_BIT_TRITS,
    _CONSTS,
    _DIGIT_RADIX,
    _ONE_OPERAND,
    _SOURCE_BYTES,
    _TRITS_PER_DIGIT,
    _WORD_TRITS,
    _WORDS,
    _ZERO_OPERAND,
    _printable_slot,
    _program,
    _render,
    _rot,
)

#: Reads per gadget group.
_READS = _DIGIT_RADIX.bit_length() - 1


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

#: Gadget groups, one digit each.
_D_GROUPS = _WORD_TRITS // _TRITS_PER_DIGIT
#: Trits 1..3 of the reads ``'0'`` and ``'1'`` (48, 49), which agree there.
_READ_PLACES: tuple[int, ...] = tuple(3**k for k in range(1, _ASCII_BIT_TRITS))
_READ_TRITS = tuple(ord("0") // place % 3 for place in _READ_PLACES)
#: A trit of ``S`` already holding a digit, in :func:`_fold`.
_DIGIT = -1
#: A group's ``(u, v)`` at trits 1, 2 and 3.
type _Choice = tuple[tuple[int, int], ...]
# The gadget omits (v=2, u=2). At the top, the fold and final swap
# send v through crazy(v, 1), so replacing 2 by 1 leaves (0, 0) free.
_D_SWAP_V = _D_GROUPS - 1
# Without a second swap some readout is all 2s, whose cell is past the store.
_D_SWAP_U = 1
#: The labelled pointer cells.
_D_LABEL = {
    lab: [t for t, x in enumerate(_T_LABELS, _SOURCE_BYTES.start + 1) if x == lab]
    for lab in _HUB_SEEDS
}


def _low_top_reads() -> tuple[int, int, int]:
    """Invert the digit gadget at the lowest admissible top digit."""
    # The last fold maps both gadget trits by t -> (t+1) mod 3.
    top = 1
    v = (top % 3 - 1) % 3
    u = (top // 3 - 1) % 3
    # v=0 forces z=1 and xy=0. Then u=1+x-y fixes both other reads.
    difference = u - 1
    return (
        ord("0") + max(difference, 0),
        ord("0") + max(-difference, 0),
        ord("0") + int(v == 0),
    )


#: The last group's held reads.
_TOP_HELD = _low_top_reads()


#: A block no table cell enters is a multiple of this: a stub or page needs one.
_BLOCK = 3**6
#: Five rotations take a seed to 243 times it: a third of a block.
_LANE_CHAIN = "rot rot rot rot rot"
#: The first block past the code.
_FIRST_BLOCK = 11
#: The seed and chain of the ``x`` stub's address, 9,879.
_X_STUB = 125, "rot K2"


def _held(n: int, group: int) -> int:
    """Return how many of ``group``'s leading reads are held constant.

    ``16 - n`` reads are held in all, three per group from the last group.
    """
    spare = _DIGITS_N - n - _READS * (_D_GROUPS - 1 - group)
    return max(0, min(_READS, spare))


def _held_reads(group: int, top: tuple[int, ...]) -> tuple[int, ...]:
    """Return ``group``'s reads when all are held."""
    return top if group == _D_GROUPS - 1 else (ord("0"),) * _READS


def _swap12(value: int) -> int:
    """``p`` with ``A = 2``: trit 0 swaps 1 and 2, constant 1s and 2s stay."""
    return _crazy(2, value)


def _fold(s: tuple[int, ...], choice: _Choice, group: int) -> tuple[int, ...] | None:
    """Return ``S``'s trits after ``group`` folds in, or ``None`` if it fails.

    ``choice`` is the cells' ``(u, v)`` at trits 1..3; above, every trit
    pattern of 0s and 1s gives the digit constants ``(1, 2)``.  The fold
    needs ``S_0 = 1``, the rotated trit 0 to be 2, ``v_k = 2`` under each
    digit of ``S`` and ``u_k = 1`` under each digit of the rotated ``S``.
    """
    high_trits = _WORD_TRITS - 1 - len(choice)
    u = [0, *(uv[0] for uv in choice), *[1] * high_trits]
    v = [0, *(uv[1] for uv in choice), *[2] * high_trits]
    # swap12 is crazy(2, .): A's trits above 0 are 0, which keeps 1s and 2s.
    if group == _D_SWAP_V:
        v = [_crazy(0, x) % 3 for x in v]
    if group == _D_SWAP_U:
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


def _d_choice(s: tuple[int, ...], group: int) -> _Choice:
    """Return ``group``'s ``(u, v)`` at trits 1..3, solving each trit's equation.

    The fold maps ``S_k`` to ``crazy(crazy(v_{k+2}, S_{k+2}), u_{k+1})`` at
    ``k - 2``.  Trit 3 keeps the digit constants.  Trit 1 turns ``S_1`` to 2
    (``v_1 = 1`` under a 2, else 2) and takes ``u_1 = 2`` only when ``S_2 = 2``,
    which no ``v_2`` sends to 0.  Trit 2 makes the next ``S_0`` 1 and the next
    ``S_1`` 1, or 2 when ``S_3 = 2``, from which 1 is out of reach.  Digits of
    ``S`` need ``v = 2`` above them and ``u = 1`` one trit lower.
    """
    _, s1, s2, s3 = s[:4]
    trit1 = (0, 1) if s1 == 2 else (2, 2) if s2 == 2 else (1, 2)
    if s2 == _DIGIT:
        v2 = 2
    elif s2 == 2:
        v2 = 0
    else:
        v2 = int(group != _D_SWAP_V)
    u2 = int(group != _D_SWAP_U) if s3 == _DIGIT else 2 * int(s3 != 0)
    return trit1, (u2, v2), (1, 2)


@cache
def _d_outputs() -> tuple[_Choice, ...]:
    """Return each group's ``(u, v)`` at trits 1..3 (:func:`_d_choice`).

    ``S`` starts all-1 (29524) and must end all digits; the test checks the
    result is one of the 2,464 sequences that complete.
    """
    s: tuple[int, ...] | None = (1,) * _WORD_TRITS
    outputs: list[_Choice] = []
    for group in range(_D_GROUPS):
        assert s is not None, group
        outputs.append(_d_choice(s, group))
        s = _fold(s, outputs[-1], group)
    assert s is not None
    assert all(x == _DIGIT for x in s), s
    return tuple(outputs)


def _helper_cells(used: set[int]) -> dict[str, int]:
    """Allocate the helper cells, each the least free one of its ``g`` value."""
    low, walked = _walker(used, _SOURCE_BYTES.start + 1), _walker(used)
    helper = {"all1": _T_LOW[0], "all2": _T_LOW[1]}
    for name, value in _T_HELPERS.items():
        helper[name] = (walked if name == "z0" else low)(value)
    return helper


def _gadget_preimage(
    read: int, output: tuple[int, int], occurrence: int
) -> tuple[int, int, int]:
    """Invert the gadget on the output pairs used by the positional fold."""
    u, v = output
    if read == 1:
        if u == 1:
            # Cell 2 must be 2; cells 0 and 1 give six free choices.
            outer, inner = divmod(occurrence, 3)
            return 1 - outer % 2, 2 - inner, 2
        return 2, 2, v

    if u == 0:
        return 1, 1, 0
    if u == 1:
        return 2, 2, 2
    if v == 0:
        return 1, 2, 0
    # The two occurrences of (2, 1) swap the last two cells.
    return 2, 2 - occurrence, 1 + occurrence


@cache
def _d_inits() -> tuple[tuple[int, ...], ...]:
    """Return per group the ``g`` values of its three gadget cells.

    Trits 1..3 give :func:`_d_outputs`: the ``j``-th group to need an output
    at a read trit takes that output's ``j``-th preimage, cycling, so few
    cells share trits 1..3.  Trit 0 is 0 or 1, since a 2 lets two reads
    collide, and any such triple misses ``(2, 2)`` as the swaps need.  A
    cell's slot, the count of earlier cells sharing its trits 1..3, picks
    trit 0 and then trit 4 inside 33..126.
    """
    uses: dict[tuple[int, tuple[int, int]], int] = {}
    slots: dict[int, int] = {}
    inits = []
    for outputs in _d_outputs():
        trits = []
        for read, uv in zip(_READ_TRITS, outputs, strict=True):
            j = uses.get((read, uv), 0)
            trits.append(_gadget_preimage(read, uv, j))
            uses[read, uv] = j + 1
        group = tuple(
            _printable_slot(
                sum(
                    t * place for t, place in zip(cell_trits, _READ_PLACES, strict=True)
                ),
                slots,
            )
            for cell_trits in zip(*trits, strict=True)
        )
        inits.append(group)
    return tuple(inits)


def _fold_state(
    init: tuple[int, ...],
    reads: Iterator[int],
    group: int,
    s: int,
) -> int:
    """Return the readout state after one gadget group folds into ``s``.

    The gadget runs over a copy of the group's init cells: ``/`` takes
    the next read, ``K<n>`` a constant, a digit a ``crazy`` over that
    cell.  Cells 1 and 2 leave ``u`` and ``v`` -- the group's swap
    applied -- and the state advances through ``crazy``'s two
    bijective rows.
    """
    cells, a = list(init), 0
    for op in _GADGET:
        if op == "/":
            a = next(reads)
        elif op[0] == "K":
            a = _CONSTS[int(op[1])]
        else:
            a = cells[int(op)] = _crazy(a, cells[int(op)])
    u, v = cells[1], cells[2]
    if group == _D_SWAP_V:
        v = _swap12(v)
    if group == _D_SWAP_U:
        u = _swap12(u)
    return _rot(_crazy(_rot(_crazy(v, s)), u))


@cache
def _readouts(n: int, top: tuple[int, ...] = _TOP_HELD) -> tuple[int, ...]:
    """Return each ``n - 1``-bit prefix's readout, by prefix.

    Built group by group over the distinct states, so each group's work is
    done once per state rather than once per row.  ``top`` is the last group's
    held reads.
    """
    states = [_ALL1]
    for group, init in enumerate(_d_inits()):
        held = _held(n, group)
        free = _READS - held
        following = []
        for s in states:
            for bits in range(1 << free):
                reads = iter(
                    list(_held_reads(group, top)[:held])
                    + [ord("0") + ((bits >> k) & 1) for k in reversed(range(free))]
                )
                following.append(_fold_state(init, reads, group, s))
        states = following
    return tuple(_crazy(s, _ALL1) for s in states)


class _Digits(NamedTuple):
    """One arity's build: code, table cell per prefix, words."""

    code: dict[int, str]
    tables: tuple[int, ...]
    words: int


@cache
def _digits(n: int, top: tuple[int, ...] = _TOP_HELD) -> _Digits:
    """Build ``n`` inputs, the last group's held reads being ``top``.

    Raises if two of the code, stub and table cells are the same.
    """
    tables = tuple(s + 1 for s in _readouts(n, top))
    if len(set(tables)) != len(tables) or max(tables) >= _WORDS:
        raise AssertionError("readouts collide or wrap")
    used = {t // _BLOCK for t in (*tables, _s01(_chain(*_X_STUB)))}
    stub_block, *pages = [
        b for b in range(_FIRST_BLOCK, _WORDS // _BLOCK) if b not in used
    ][:3]
    # The hub write swaps 0s and 1s, so it turns a lane's number into its seed.
    # Its five low zeros become ones: the middle of the lane.
    lane = _BLOCK // 3
    builds = {
        lab: (_s01(3 * stub_block + k) % lane, _LANE_CHAIN)
        for k, lab in enumerate("n01")
    } | {"x": _X_STUB}
    hubs = {lab: _s01(_chain(g, _HUB_CHAIN)) for lab, g in _HUB_SEEDS.items()}

    cells = _allocate_cells(hubs, builds)
    main = _main_planner(min(*tables, stub_block * _BLOCK))
    _build_constants(main, cells.helper)
    _prime(
        main,
        cells.helper,
        (cells.helper["all1"], cells.helper["all2"], cells.s_cell, cells.z_cell),
    )
    for block in pages:
        pointer = cells.walked(3 * block)
        _emit_chain(main, pointer, _LANE_CHAIN, cells.helper)
        start = block * _BLOCK
        main.pages.append(_Page(pointer, start + 1, start + _BLOCK))
    _emit_digit_groups(main, n, cells, top)
    main.op("p", cells.z_cell)
    _emit_labels(main, cells, hubs, builds)
    _emit_ascii_digit(main, cells, ord("0"))
    main.dispatch(cells.z_cell)

    stubs = [
        cell
        for lab, build in builds.items()
        for cell in enumerate("o" + _stub(lab, hubs[lab]), _s01(_chain(*build)))
    ]
    placed = [*range(_ENTRY), *main.code, *(a for a, _ in stubs), *tables]
    if len(set(placed)) != len(placed):
        raise AssertionError("code, stubs or tables collide")
    code = main.code | dict(stubs)
    # Two more cells keep the seeds of the memory past the source off the tables.
    return _Digits(code, tables, max(*code, max(tables) + 2) + 1)


class _DCells(NamedTuple):
    """The digit build's working cells and the allocator of more."""

    helper: dict[str, int]
    gadget: list[list[int]]
    s_cell: int
    z_cell: int
    two: int
    ascii: dict[int, int]
    seeds: dict[str, int]
    builders: dict[str, int]
    walked: Callable[..., int]


def _allocate_cells(
    hubs: dict[str, int], builds: dict[str, tuple[int, str]]
) -> _DCells:
    """Allocate the working cells, each the least free one of its ``g`` value.

    Cells dead before the labels are written -- the setup helpers, the
    gadget's, ``s`` and ``two`` -- take pointer cells, where every ``j``
    through an unwritten cell lands, so a back jump is a short walk.  ``g``
    has period 94, so a value has one cell there.  The rest take walked
    cells ``128..``, past the operand cells.
    """
    used = {*_T_LOW, *(cell for cells in _operand_cells().values() for cell in cells)}
    used |= {v + k for v in hubs.values() for k in (1, 2)}
    helper = _helper_cells(used)
    low, walked = _walker(used, _SOURCE_BYTES.start + 1), _walker(used)
    gadget = [[low(v) for v in init] for init in _d_inits()]
    s_cell = low()
    # Raising the binary seed's units trit to two makes it the only
    # trit that survives crazy with an all-ones accumulator.
    two = low(_T_HELPERS["z0"] + 1)
    # ``p`` under ``A = all-2`` swaps 69 and 48.
    z_cell, zero = walked(), walked(_ZERO_OPERAND)
    seeds = {lab: walked(g) for lab, g in _HUB_SEEDS.items()}
    builders = {lab: walked(g) for lab, (g, _) in builds.items()}
    digits = {ord("0"): zero, ord("1"): low(_ONE_OPERAND)}
    return _DCells(helper, gadget, s_cell, z_cell, two, digits, seeds, builders, walked)


def _emit_labels(
    main: _Planner,
    cells: _DCells,
    hubs: dict[str, int],
    builds: dict[str, tuple[int, str]],
) -> None:
    """Emit the label cells, the hubs' stub addresses and the middle operand.

    Run after the gadget, so the pointer region holds walked ``g`` values
    and dead working cells until the last stub needs it.  ``p`` twice under
    ``A = all-1`` sends any cell to all-1.  A seed ``p``d over a label's cells
    leaves the hub's value and its 0/1 swap by turns, so every second cell is
    swapped again.
    """
    ones = cells.helper["all1"]
    main.op("*", ones)
    for p in sorted(p for label in _D_LABEL.values() for p in label):
        main.op("p", p)
        main.op("p", p)
    for lab, label in _D_LABEL.items():
        _emit_chain(main, cells.seeds[lab], _HUB_CHAIN, cells.helper)
        for p in label:
            main.op("p", p)
        for p in label[1::2]:
            main.op("*", ones)
            main.op("p", p)
    main.op("*", ones)
    for lab, hub in hubs.items():
        for _ in range(2):
            main.hub(_D_LABEL[lab][0], hub)
            main.raw("p")
    for lab, (_, chain) in builds.items():
        _emit_chain(main, cells.builders[lab], chain, cells.helper)
        main.hub(_D_LABEL[lab][0], hubs[lab])
        main.raw("p")
    _emit_chain(main, _operand_cells()["1"][1], _OPERAND_CHAIN, cells.helper)


def _emit_swap12(main: _Planner, target: int, two: int, helper: dict[str, int]) -> None:
    """Emit a ``swap12`` on ``target``: make ``A`` 2 via ``two``, then ``p``."""
    main.op("*", helper["all1"])
    main.op("p", two)
    main.op("p", target)


def _emit_ascii_digit(main: _Planner, cells: _DCells, digit: int) -> None:
    """Load ASCII 0 or 1 into the accumulator.

    One ``p`` while it holds 69 (71), two once it holds 48 (49).
    """
    cell = cells.ascii[digit]
    fresh = _ONE_OPERAND if digit == ord("1") else _ZERO_OPERAND
    for _ in range(1 if main.mem[cell] == fresh else 2):
        main.op("*", cells.helper["all2"])
        main.op("p", cell)


def _emit_gadget_reads(
    main: _Planner, held: tuple[int, ...], cell: list[int], cells: _DCells
) -> None:
    """Emit one group's gadget ops over its three cells.

    The leading reads take the constant digits ``held``.
    """
    digits = iter(held)
    for op in _GADGET:
        if op == "/" and (digit := next(digits, None)) is not None:
            _emit_ascii_digit(main, cells, digit)
        elif op == "/":
            main.raw(op)
        elif op[0] == "K":
            main.op("*", cells.helper[_K_CELL[op]])
        else:
            main.op("p", cell[int(op)])


def _emit_digit_groups(
    main: _Planner, n: int, cells: _DCells, top: tuple[int, ...]
) -> None:
    """Emit the five gadget groups, folding one digit per group into ``S``.

    ``S`` starts in the s cell and each group rotates it through its own
    cell 1, so the accumulator cell alternates per group.
    """
    helper = cells.helper
    s = cells.s_cell
    for group, cell in enumerate(cells.gadget):
        held = _held_reads(group, top)[: _held(n, group)]
        _emit_gadget_reads(main, held, cell, cells)
        if group == _D_SWAP_V:
            _emit_swap12(main, cell[2], cells.two, helper)
        main.op("p", s)
        if group == _D_SWAP_U:
            _emit_swap12(main, cell[1], cells.two, helper)
        main.op("*", s)
        main.op("p", cell[1])
        main.op("*", cell[1])
        s = cell[1]


def _digits_program(truth_table: str, n: int) -> str:
    """Fill the build's table cells with the characters of the answer pairs."""
    code, tables, words = _digits(n, _TOP_HELD)
    program = _program(code)
    for row, cell in enumerate(tables):
        program[cell] = _table_char(cell, _ANSWER[truth_table[2 * row : 2 * row + 2]])
    return _render(program, words)
