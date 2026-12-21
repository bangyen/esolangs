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

Up to fifteen inputs the last group's held reads are chosen so the tables
pack low (``'1','0','1'`` to thirteen: 6562..13113; fourteen ``'1','0'``:
..19674; fifteen ``'0'``: 19684..52479), and each label has one hub and a
stub in the gaps or just past the tables (:func:`_short_layout`): the source
ends at its highest live cell, including any continuation page.

Fewer than sixteen inputs hold ``16 - n`` of the fifteen reads at a
constant, ``'0'`` unless the arity's tables need the ``'1'`` above: three per
group from the last group, a group's leading reads first.  A held read is
``p`` with ``A = all-2`` over a cell holding 69 (``crazy(all-2, 69) == 48``),
which leaves 48 there and 69 again after the next such ``p``, so one cell
serves every held read.  Without the short layout every build's cells are a
subset of sixteen's and the hubs and stubs are placed once for all.

The row's cell ``S + 1`` holds a label character naming one of four answers
as a function of the last input -- ``0``, ``1``, ``x`` or ``not x`` -- and
the answer stub reads that input.  Hubs and stubs sit where a missing
digit keeps every table cell out (:mod:`.core`).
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
    _ENTRY,
    _HUB_LOW_TRITS,
    _IDENTITY_STUB,
    _K_CELL,
    _LANE_CHAIN,
    _LANE_TRITS,
    _LANE_WIDTH,
    _OPERAND_CHAIN,
    _SEED_CHAIN,
    _STUB_GAP_DIGIT,
    _STUB_GAP_WIDTH,
    _STUB_PREFIX_TRITS,
    _T_HELPERS,
    _T_HUB_LABELS,
    _T_LABELS,
    _T_LOW,
    _Build,
    _build_constants,
    _chain,
    _emit_chain,
    _hub_landing,
    _hub_layout,
    _main_planner,
    _merge_code,
    _operand_cells,
    _operand_stub,
    _pointers,
    _prime,
    _render_answers,
    _s01,
    _seed_g,
    _seed_label_chains,
    _stub_builds,
    _walker,
    _write_hubs,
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
    _rot,
)

#: The largest input count the generator builds: fifteen positional reads
#: and the last input read by the stub.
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
# The first fixed hub digit sits above the variable low trits. Its
# three later folds cancel modulo 3. Replacing u=2 by u=1 makes its
# missing upper trit 2 instead of 0, clearing the all-2 hub digit.
_D_SWAP_U = _HUB_LOW_TRITS // _TRITS_PER_DIGIT
#: Stubs, hub characters and the navigation's data cells sit at or above
#: this, the code below: no readout has top digit ``(0, 0)``.
_D_FLOOR = _WORDS // _DIGIT_RADIX
#: The labelled pointer cells.
_D_LABEL = {
    t: lab for t, lab in enumerate(_T_LABELS, _SOURCE_BYTES.start + 1) if lab in "01xn"
}
#: Each label's seed ``g`` (:func:`~.core._seed_g`).
_D_SEEDS = {lab: _seed_g(m) for m, lab in enumerate(_T_HUB_LABELS, 1)}

#: Up to thirteen inputs share one short layout: the last group's three
#: held reads are ``'1','0','1'`` (49, 48, 49), which puts every table in
#: 6562..13113.  Each label has one hub (pointer value ``s01(chain(g))``, all
#: its cells equal) at 13122..13130; its stub sits in the table-free run
#: 11664..12392 or past 13113. Arities up to
#: ``_SHORT_MAX`` get their own layout over their own tables: 14 holds
#: ``'1','0'`` (tables 6562..19674), 15 holds ``'0'`` (tables 19684..52479;
#: ``'1'`` would reach 59,039); 16 fills the store.
_SHORT_MAX = _DIGITS_N - 1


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


_TOP_HELD = _low_top_reads()


class _Layout(NamedTuple):
    """Each label's ``(g, chain)``: its seed (hub) and its stub address."""

    seeds: dict[str, tuple[int, str]]
    stubs: dict[str, tuple[int, str]]


def _lane_mid_stub(lane: int) -> tuple[int, str]:
    """Place a stub at the midpoint of a 243-cell lane."""
    # Five rotations move the five seed trits above five zero trits.
    # The hub swap turns those zeros into the lane's midpoint.
    return _s01(lane) % _LANE_WIDTH, _LANE_CHAIN


def _block_mid_stub(block: int) -> tuple[int, str]:
    """Use three rotations near the middle of a free 729-cell block."""
    # The gap is the middle third of a 3**7 band. Three rotations put
    # the low three seed trits in the band's number. The other seven
    # trits are all ones after swapping, except for the seed quotient.
    # Use the largest printable quotient (4 = 11 ternary) to clear
    # the lowest two ones and leave the most room after the stub.
    band = block // 3
    turns = _STUB_PREFIX_TRITS - 1
    width: int = 3**turns
    prefix = _SOURCE_BYTES[-1] // width
    return prefix * width + _s01(band) % width, " ".join(["rot"] * turns)


@cache
def _short_layout(first_table: int, last_table: int) -> _Layout:
    """Place four hubs and their stubs around the held-read table bands."""
    first_band = (first_table - 1) // _D_FLOOR
    last_band = (last_table - 1) // _D_FLOOR
    base = _T_HELPERS["z1"] + 1
    seed_ops = "K0 rot rot"
    hub_band = _s01(_chain(base, seed_ops)) // _D_FLOOR
    tables_in_hub_band = first_band <= hub_band <= last_band
    if tables_in_hub_band:
        # K0 K2 makes 2 except at input trits set to 2, which make 0.
        # Keep n just below block 21, then vary the low two trits of
        # the three other hubs immediately below 3**9.
        # Rotate the band and its preceding zero into place. A band trit
        # of 2 needs a seed trit of 1, and a band trit of 0 needs a 2.
        turns = _TRITS_PER_DIGIT + 1
        seed = 3 ** (turns + 1) - 1 - 3 * (hub_band // 2)
        seeds = {"n": (seed, "K0 K2" + " rot" * turns)}
        for slot, label in enumerate("01x"):
            g = 3 ** (_HUB_LOW_TRITS + 1) + 2
            for bit in range(_HUB_LOW_TRITS):
                if not slot & (1 << bit):
                    g += 2 * 3 ** (bit + 1)
            seeds[label] = g, "K0 K2 rot"
    else:
        # K0 keeps just the 2s after the hub swap. Rotate trit 0 to
        # position 8, and place the slot's two bits at positions 0, 1.
        seeds = {
            label: (
                base + _DIGIT_RADIX * ((slot & 1) + 3 * (slot >> 1)),
                seed_ops,
            )
            for slot, label in enumerate(_T_HUB_LABELS)
        }

    # The missing readout digit (1, 2) cuts a 729-cell gap out of
    # each top-digit band. Use the first nonzero band for shared stubs.
    missing = _STUB_GAP_DIGIT
    block = _DIGIT_RADIX + missing
    lanes_per_block = _STUB_GAP_WIDTH // _LANE_WIDTH
    lane = block * lanes_per_block
    one = _lane_mid_stub(lane)
    negated = _block_mid_stub(block)
    # The two long stubs and the three-character identity fit at the
    # three lane centers. Reserve another lane or block for zero.
    identity = _lane_mid_stub(lane + lanes_per_block - 1)
    if first_band > 1:
        # The first stub band is table-free, including the next lane.
        zero, identity = identity, _lane_mid_stub(lane + lanes_per_block)
    elif tables_in_hub_band:
        zero = _block_mid_stub(hub_band * _DIGIT_RADIX + missing)
    else:
        # The tables stop before top digit 2. Its low two trits hold
        # the hubs and their return bytes. Use the next binary mask
        # bit (trit 2) for zero. K2 K0 and the hub swap keep only seed
        # ones as twos; two rotations lift trit 0 and lower trit 4.
        zero = (1 + 3 ** (_HUB_LOW_TRITS + 2), "K2 K0 rot rot")
    return _Layout(seeds, {"1": one, "n": negated, "0": zero, "x": identity})


#: Up to twelve inputs the tables end below 10,200, so the hubs move below
#: the code and the stubs into lanes beside the tables.  Twelve's tables
#: start at 6,562 and its code continues on a page past them.
_COMPACT_MAX = 12
#: Hub values hold only 0 and 2 trits (re-swapping a label class under
#: ``A = all-1`` fixes no other), so none lies in 6561..13121.  ``K2 K0``
#: takes seed 2·81 + k to 162 plus k's low trits as 0/2, among the walked
#: cells; a hub uses its next two cells.
_COMPACT_HUBS = {
    lab: (g, "K2 K0") for lab, g in zip("n01x", (83, 88, 92, 97), strict=True)
}
#: Lane-midpoint stubs past the code and below every table cell.  ``0``'s
#: builder must sit below the last landing back to the pointers: lane 31's
#: fails up to five inputs.
_COMPACT_LANES = {"1": 36, "n": 37, "x": 38, "0": 34}
#: Eleven inputs' tables start in lane 36, leaving lanes 32-35, whose seeds
#: 92 and 97 are hub seeds; hubs 216/186 free them.  Of 18,872 layouts
#: building n=11 at 10,200 chars (1 seed 81..113), this one runs the
#: fewest worst-case commands, 7,702.  Every one overlaps the longer code
#: of some n<=10.
_ELEVEN_HUBS = {**_COMPACT_HUBS, "1": (108, "K2 K0"), "x": (95, "K2 K0")}
_ELEVEN_LANES = {"1": 33, "n": 35, "x": 34, "0": 32}
#: Only lanes 33-35 have table-free midpoints at twelve inputs and 42 never
#: builds; of 1,680 layouts over 33-35 and 42-46 with either hub set, this
#: one ends lowest.
_TWELVE_LANES = {"1": 44, "n": 33, "x": 34, "0": 43}
#: Holding the group below the top at ``111`` starts the tables at 8,020, not
#: 6,562, so the stubs fit lanes 31-34 under the eleven hubs: one of these two
#: orders builds at seven inputs, the other at eight and nine, all three 12-14%
#: shorter; neither builds below seven or at ten (notes/gap-reattempt/malbolge).
_ONES_LANES = (
    {"1": 31, "n": 33, "x": 34, "0": 32},
    {"1": 31, "n": 32, "x": 33, "0": 34},
)


def _compact(n: int) -> bool:
    """Return whether ``n`` inputs build the compact layout."""
    return n <= _COMPACT_MAX


def _compact_layouts(n: int) -> list[tuple[bool, _Layout]]:
    """The compact layout, then those holding the second group from the top at 1.

    Each is ``(ones, layout)``; the second-from-top group's reads are held at
    ``'1'`` when ``ones``.
    """
    layouts = [(False, _compact_layout(n))]
    if _held(n, _D_GROUPS - 2) == _READS:
        layouts += [
            (True, _Layout(dict(_ELEVEN_HUBS), _lane_stubs(lanes)))
            for lanes in _ONES_LANES
        ]
    return layouts


def _lane_stubs(lanes: dict[str, int]) -> dict[str, tuple[int, str]]:
    return {lab: _lane_mid_stub(lane) for lab, lane in lanes.items()}


def _compact_layout(n: int) -> _Layout:
    """Hubs below the code, every stub at a lane midpoint below the tables."""
    hubs, lanes = {
        11: (_ELEVEN_HUBS, _ELEVEN_LANES),
        12: (_ELEVEN_HUBS, _TWELVE_LANES),
    }.get(n, (_COMPACT_HUBS, _COMPACT_LANES))
    return _Layout(dict(hubs), _lane_stubs(lanes))


def _full_layout() -> _Layout:
    """Pack the operand stubs in the three lanes of the first free block."""
    seeds = {label: (g, _SEED_CHAIN) for label, g in _D_SEEDS.items()}
    # The first usable top band starts at _D_FLOOR. Invert the
    # half-word rotation by using each free lane number as the seed.
    gap_start = _D_FLOOR + _STUB_GAP_DIGIT * _STUB_GAP_WIDTH
    first_lane = gap_start // _LANE_WIDTH
    operands = "01n"
    return _Layout(
        seeds,
        {
            "x": _IDENTITY_STUB,
            **{
                label: (lane, _LANE_CHAIN)
                for lane, label in enumerate(operands, first_lane)
            },
        },
    )


def _longest_stub(n: int) -> int:
    """Return the commands of the longest short-layout stub at ``n`` inputs.

    A ``1`` or ``n`` stub runs every character; ``0`` and ``x`` run three.
    """
    ones, layout = _choice(n)
    first, last = min(_readouts(n, ones=ones)) + 1, max(_readouts(n, ones=ones)) + 1
    if not _compact(n):
        layout = _short_layout(first, last)
    hubs, cells = _hubs(layout), _operand_cells()
    return max(
        len(_operand_stub(_hub_landing(hubs[lab][0]) + 1, cells[lab])) for lab in "01n"
    )


def _held(n: int, group: int) -> int:
    """Return how many of ``group``'s leading reads are held constant.

    ``16 - n`` reads are held in all, three per group from the last group.
    """
    spare = _DIGITS_N - n - _READS * (_D_GROUPS - 1 - group)
    return max(0, min(_READS, spare))


def _short(n: int) -> bool:
    """Return whether ``n`` inputs build the short layout."""
    return n <= _SHORT_MAX


def _held_read(group: int, held: int, index: int, *, ones: bool = False) -> int:
    """Choose the held bit that keeps the top digit's range low.

    ``ones`` holds a fully held second-from-top group at ``'1'``.
    """
    if ones and group == _D_GROUPS - 2 and held == _READS:
        return ord("1")
    # Holding only x=1 would allow digit 8 at (x,y,z)=(1,1,0).
    # Holding x=0 caps it at 7. Once y can also be held at 0, use
    # the prefix of the lowest digit's preimage.
    if group == _D_GROUPS - 1 and held > 1:
        return _TOP_HELD[index]
    return ord("0")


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
def _readouts(n: int, *, ones: bool = False) -> tuple[int, ...]:
    """Return each ``n - 1``-bit prefix's readout, by prefix.

    Built group by group over the distinct states, so each group's work is
    done once per state rather than once per row; a held read is ``'0'``.
    """
    states = [_ALL1]
    for group, init in enumerate(_d_inits()):
        held = _held(n, group)
        free = _READS - held
        following = []
        for s in states:
            for bits in range(1 << free):
                reads = iter(
                    [_held_read(group, held, k, ones=ones) for k in range(held)]
                    + [ord("0") + ((bits >> k) & 1) for k in reversed(range(free))]
                )
                following.append(_fold_state(init, reads, group, s))
        states = following
    return tuple(_crazy(s, _ALL1) for s in states)


class _Digits(NamedTuple):
    """One arity's build: code, data, table cell per prefix, words."""

    code: dict[int, str]
    data: dict[int, int]
    tables: tuple[int, ...]
    words: int


@cache
def _choice(n: int) -> tuple[bool, _Layout | None]:
    """The shortest compact layout that builds, else ``(False, None)``."""
    if not _compact(n):
        return False, None
    built = []
    for ones, layout in _compact_layouts(n):
        try:
            built.append((_build(n, layout, ones=ones).words, ones, layout))
        except AssertionError:
            continue
    if not built:
        raise AssertionError("no compact layout builds")
    _, ones, layout = min(built, key=lambda b: b[0])
    return ones, layout


@cache
def _digits(n: int) -> _Digits:
    """Return ``(code, data, table cell per prefix, words)`` for ``n`` inputs."""
    ones, layout = _choice(n)
    return _build(n, layout, ones=ones)


def _build(n: int, layout: _Layout | None, *, ones: bool = False) -> _Digits:
    """Build ``n`` inputs over ``layout``, or the short or full one if ``None``.

    Raises if any code, stub, hub or data cell collides with another or
    with a table cell, or if the readouts are not distinct.
    """
    tables = (
        _readouts_cells()
        if n == _DIGITS_N
        else tuple(s + 1 for s in _readouts(n, ones=ones))
    )
    first_table, last_table = min(tables), max(tables)
    if len(set(tables)) != len(tables) or last_table >= _WORDS:
        raise AssertionError("readouts collide or wrap")
    short = _short(n)
    compact = layout is not None
    if layout is None:
        layout = _short_layout(first_table, last_table) if short else _full_layout()
    cells = _allocate_cells(layout)
    occupied = set(tables)
    _, pointer = _pointers(_D_LABEL, _seed_values(layout).items(), single=True)
    claimed: set[int] = set()
    data, stubs = _hub_layout(
        _hubs(layout),
        occupied,
        min(v for vs in _hubs(layout).values() for v in vs) if compact else _D_FLOOR,
        cells.builds,
        packed=not short,
        claimed=claimed,
    )
    main, _ = _main_planner(data)
    _emit_digit_setup(main, cells)
    walked = _continuation_cells(cells)
    _paginate(main, cells, walked, n, first_table, claimed | occupied)
    _emit_digit_groups(main, n, cells, ones=ones)
    swap_cell = None if short else walked()
    _emit_digit_jump(main, cells, pointer, layout, swap_cell=swap_cell)
    code = _merge_code(main.code, stubs, main.data, occupied, claimed)
    # Compact stubs sit below the tables, which would then end the source;
    # two more cells keep the recurrence's seed glyphs off the tables.
    end = last_table + 2 if compact else last_table
    words = max(*code, *main.data, end) + 1 if short else _WORDS
    return _Digits(code, main.data, tables, words)


class _DCells(NamedTuple):
    """The digit build's working cells."""

    helper: dict[str, int]
    gadget: list[list[int]]
    s_cell: int
    z_cell: int
    two: int
    to_48: int
    seeds: dict[str, int]
    builds: list[_Build]
    builders: list[int]
    operand: int
    to_49: int = -1


def _allocate_cells(layout: _Layout) -> _DCells:
    """Allocate the working cells, each the least free one of its ``g`` value.

    Cells dead before the labels are written -- the setup helpers, the
    gadget's, ``s`` and ``two`` -- take pointer cells, where every ``j``
    through an unwritten cell lands, so a back jump is a short walk.  ``g``
    has period 94, so a value has one cell there.  The rest take walked
    cells ``128..``, past the operand cells.  With every cell walked the
    main line would end past the tables.
    """
    operands = _operand_cells()
    used = {*_T_LOW, *(cell for cells in operands.values() for cell in cells)}
    # A hub below the code keeps its two cells from the walker.
    used |= {
        v + k for vs in _hubs(layout).values() for v in vs if v < _ENTRY for k in (1, 2)
    }
    helper = _helper_cells(used)
    low, walked = _walker(used, _SOURCE_BYTES.start + 1), _walker(used)
    gadget = [[low(v) for v in init] for init in _d_inits()]
    s_cell = low()
    # Raising the binary seed's units trit to two makes it the only
    # trit that survives crazy with an all-ones accumulator.
    two = low(_T_HELPERS["z0"] + 1)
    # ``p`` under ``A = all-2`` swaps 69 and 48.
    z_cell, to_48 = walked(), walked(_ZERO_OPERAND)
    seeds = {lab: walked(g) for lab, (g, _) in layout.seeds.items()}
    builds = _stub_builds(_hubs(layout), layout.stubs)
    builders = [walked(g) for g, _, _ in builds]
    # Every operand stub shares the middle cell.
    operand = operands["1"][1]
    to_49 = low(_ONE_OPERAND)
    return _DCells(
        helper,
        gadget,
        s_cell,
        z_cell,
        two,
        to_48,
        seeds,
        builds,
        builders,
        operand,
        to_49,
    )


def _continuation_cells(cells: _DCells) -> Callable[..., int]:
    """Allocate bridge words after reserving the fold's live operands."""
    used = {
        *cells.helper.values(),
        *cells.builders,
        *cells.seeds.values(),
        cells.s_cell,
        cells.z_cell,
        cells.to_48,
        cells.to_49,
        cells.two,
        cells.operand,
        *(v for group in cells.gadget for v in group),
        *(v for group in _operand_cells().values() for v in group),
    }
    return _walker(used)


def _paginate(
    main: _Planner,
    cells: _DCells,
    walked: Callable[..., int],
    n: int,
    limit: int,
    occupied: set[int],
) -> None:
    """Put continuation pages in the held-read tail or in empty radix blocks."""
    if n == _DIGITS_N:
        # Top digits 2 through 8 have a free 729-cell block at digit 7.
        block = 2 * _DIGIT_RADIX + _STUB_GAP_DIGIT
        # The first block number is below the printable range. Move
        # one more seed trit into it and use one more rotation.
        specs = [(3 * block, _STUB_PREFIX_TRITS + 1, _STUB_GAP_WIDTH)] + [
            (_DIGIT_RADIX * top + _STUB_GAP_DIGIT, _STUB_PREFIX_TRITS, _STUB_GAP_WIDTH)
            for top in range(3, _DIGIT_RADIX)
        ]
    elif limit == _D_FLOOR + 1:
        # These held reads put the first table cell against the code
        # floor. Use the aligned tail past the tables, hubs, and stubs.
        # Keep the continuation within one top band.
        lane = _LANE_WIDTH
        seed = max(occupied) // lane + 1
        base = seed * lane
        width = _D_FLOOR - base % _D_FLOOR
        specs = [(seed, _LANE_TRITS, width)]
    else:
        return
    pages = []
    for seed, rotations, width in specs:
        pointer = walked(seed)
        chain = " ".join(["rot"] * rotations)
        _emit_chain(main, pointer, chain, cells.helper)
        base = _chain(seed, chain)
        if main.mem[pointer] != base or any(
            a in occupied for a in range(base, base + width)
        ):
            raise AssertionError("continuation page collides with occupied cells")
        pages.append(_Page(pointer, base + 1, base + width))
    main.paginate(limit, pages)


def _emit_digit_setup(main: _Planner, cells: _DCells) -> None:
    """Emit the setup: the constants, then priming the working cells."""
    helper = cells.helper
    _build_constants(main, helper)
    _prime(
        main,
        helper,
        (helper["all1"], helper["all2"], cells.s_cell, cells.z_cell),
    )


def _emit_labels(
    main: _Planner,
    cells: _DCells,
    pointer: dict[int, int],
    layout: _Layout,
    swap_cell: int | None = None,
) -> None:
    """Emit the label cells, the hubs' stub addresses and the middle operand.

    Run after the gadget, so the pointer region holds walked ``g`` values
    and dead working cells until the last stub needs it.  ``p`` twice under
    ``A = all-1`` sends any cell to all-1.
    """
    helper = cells.helper
    main.op("*", helper["all1"])
    for p in sorted(_D_LABEL):
        main.op("p", p)
        main.op("p", p)
    chains = {lab: chain for lab, (_, chain) in layout.seeds.items()}
    _seed_label_chains(main, helper, chains, cells.seeds, _D_LABEL, single=True)
    _write_hubs(main, helper, pointer, cells.builds, cells.builders, swap_cell)
    _emit_chain(main, cells.operand, _OPERAND_CHAIN, helper)


def _emit_swap12(main: _Planner, target: int, two: int, helper: dict[str, int]) -> None:
    """Emit a ``swap12`` on ``target``: make ``A`` 2 via ``two``, then ``p``."""
    main.op("*", helper["all1"])
    main.op("p", two)
    main.op("p", target)


def _emit_ascii_digit(main: _Planner, cells: _DCells, digit: int) -> None:
    """Load ASCII 0 or 1 into the accumulator.

    One ``p`` while it holds 69 (71), two once it holds 48 (49).
    """
    if digit == ord("1"):
        cell, fresh = cells.to_49, _ONE_OPERAND
    else:
        cell, fresh = cells.to_48, _ZERO_OPERAND
    for _ in range(1 if main.mem[cell] == fresh else 2):
        main.op("*", cells.helper["all2"])
        main.op("p", cell)


def _emit_gadget_reads(
    main: _Planner, n: int, group: int, cell: list[int], cells: _DCells, *, ones: bool
) -> None:
    """Emit one group's gadget ops over its three cells.

    A held read emits its constant digit.
    """
    held, taken = _held(n, group), 0
    for op in _GADGET:
        if op == "/" and taken == held:
            main.read()
        elif op == "/":
            _emit_ascii_digit(main, cells, _held_read(group, held, taken, ones=ones))
            taken += 1
        elif op[0] == "K":
            main.op("*", cells.helper[_K_CELL[op]])
        else:
            main.op("p", cell[int(op)])


def _emit_digit_groups(main: _Planner, n: int, cells: _DCells, *, ones: bool) -> None:
    """Emit the five gadget groups, folding one digit per group into ``S``.

    ``S`` starts in the s cell and each group rotates it through its own
    cell 1, so the accumulator cell alternates per group.
    """
    helper = cells.helper
    s = cells.s_cell
    for group, cell in enumerate(cells.gadget):
        _emit_gadget_reads(main, n, group, cell, cells, ones=ones)
        if group == _D_SWAP_V:
            _emit_swap12(main, cell[2], cells.two, helper)
        main.op("p", s)
        if group == _D_SWAP_U:
            _emit_swap12(main, cell[1], cells.two, helper)
        main.op("*", s)
        main.op("p", cell[1])
        main.op("*", cell[1])
        s = cell[1]


def _emit_digit_jump(
    main: _Planner,
    cells: _DCells,
    pointer: dict[int, int],
    layout: _Layout,
    *,
    swap_cell: int | None = None,
) -> None:
    """Emit the finish: the readout, the labels, then the jump to the row's stub."""
    main.op("p", cells.z_cell)
    _emit_labels(main, cells, pointer, layout, swap_cell)
    _emit_ascii_digit(main, cells, ord("0"))
    main.dispatch(cells.z_cell)


@cache
def _readouts_cells() -> tuple[int, ...]:
    return tuple(s + 1 for s in _readouts(_DIGITS_N))


def _seed_values(layout: _Layout | None = None) -> dict[str, int]:
    """Return each label's seed chain value, the second hub its cells name."""
    if layout:
        return {lab: _chain(g, chain) for lab, (g, chain) in layout.seeds.items()}
    return {lab: _chain(g, _SEED_CHAIN) for lab, g in _D_SEEDS.items()}


def _hubs(layout: _Layout | None = None) -> dict[str, tuple[int, ...]]:
    """Return each label's hubs: its seed value and that value's 0/1 swap.

    The short layout's cells all hold the swap, its one hub.
    """
    if layout:
        return {lab: (_s01(a),) for lab, a in _seed_values(layout).items()}
    return {lab: tuple(sorted((a, _s01(a)))) for lab, a in _seed_values().items()}


def _render_build(truth_table: str, build: _Digits) -> str:
    """Return ``build``'s program with ``truth_table``'s answer cells filled."""
    code, data, tables, words = build
    answers = (
        (cell, truth_table[2 * row : 2 * row + 2]) for row, cell in enumerate(tables)
    )
    return _render_answers(code, data, answers, words)


def _digits_program(truth_table: str, n: int) -> str:
    return _render_build(truth_table, _digits(n))
