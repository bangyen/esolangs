"""Taglate Boolean generator: halve the table in the queue by each input.

The queue is the answers, which are nonzero as characters, then zeros.  A pass
``gyfegz`` drops a cell and rotates the next until a zero, so with an input's
bit ahead of the answers it keeps the even ones, and without it the odd ones;
either way the level ends on the same cell (:func:`_halved`).

Shorter still, a leaf packs eight rows into a cell and the last three inputs
shift it to its answer; one loop halves by the others (:func:`_packed`).
Inputs of at most 16 weighted sums are one leaf, doubled a set input's weight
in times (:func:`_counted`): majority at n=12 675 -> 85 chars (2026-12-26).
Few-state tables are walked by one loop (:mod:`.walk`): two adjacent ones at
n=12 673 -> 140 chars (2026-12-26).
A leaf input's factor is one constant, its digit less ``s``, and the leaves
are stored divided by what it leaves on a 0 (:func:`_factor`).  Past three
inputs, a count of leaves to drop, gathered from the others' digits, races the
halving loop (:func:`_selected`); it wins most tables, but its rows take about
``(T/8)**2`` steps.

Size:
    T/8 cells and O(n) chars; n=10 random 1847: 248 chars, n=10 parity:
    75 chars, n=9 random 1847: 179 chars.  An ignored input costs two
    chars before the first real one and about 24 between two.
"""

import re
from bisect import bisect_left, bisect_right
from collections.abc import Callable
from functools import partial
from math import isqrt

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    SignedSum,
    input_weights,
    read_at,
    readings,
    signed_sums,
)
from esolangs.generation.reflow import wrap_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.taglate.interpreter import _PREFIX, _SUFFIX, percent_encode
from esolangs.languages.taglate.walk import _ZERO, walked_taglate
from esolangs.runtime._program import Program

#: The seed reads ``ord % 65536``, so a cell of value v is any printable
#: character of code v mod 65536: CJK ideographs (plane 2) where they are, the
#: BMP or plane 1 in their gaps, one fixed range a value.  Each range is
#: printable since Unicode 15.0 (Python 3.12); 1,966 values have none, and a
#: construction whose fixed constant is one of them is dropped.
_CELLS = (
    (0x0000, 0xA6DF, 2),
    (0xA6E0, 0xA6F7, 0),
    (0xA700, 0xB739, 2),
    (0xB73A, 0xB73F, 0),
    (0xB740, 0xB81D, 2),
    (0xB81E, 0xB81F, 0),
    (0xB820, 0xCEA1, 2),
    (0xCEA2, 0xCEAF, 0),
    (0xCEB0, 0xEBE0, 2),
    (0xF000, 0xF02B, 1),
    (0xF030, 0xF093, 1),
    (0xF100, 0xF1AD, 1),
    (0xF300, 0xF6D7, 1),
    (0xF700, 0xF776, 1),
    (0xF77B, 0xF7D9, 1),
    (0xF800, 0xFA1D, 2),
    (0xFA1E, 0xFA6D, 0),
    (0xFA70, 0xFAD9, 0),
    (0xFB46, 0xFBC2, 0),
    (0xFBD3, 0xFD8F, 0),
    (0xFD92, 0xFDC7, 0),
    (0xFE76, 0xFEFC, 0),
    (0xFF01, 0xFFBE, 0),
)
_FIRSTS = [first for first, _, _ in _CELLS]


def _cell(value: int) -> str | None:
    """The character of a seed cell of ``value``, or None where none is printable."""
    if value == 48:
        return "0"
    _, last, plane = _CELLS[bisect_right(_FIRSTS, value) - 1]
    return chr(plane << 16 | value) if value <= last else None


#: Rotate to the zero past the leaves.
_HOP = "gyegz"
#: Drop a cell, keep the next, until a zero.
_HALVE = "gyfegz"
#: Halve by the bit ahead of the leaves.  A 1 drops itself and the odd leaves,
#: and ``f`` a zero; a 0 skips that, is dropped, and the even leaves go.  It
#: then drops one zero and rotates one, so both end on the same queue.
_LEVEL = _HALVE + "fgy" + _HALVE + "fegz"
#: Go round the queue from the pairs to the pairs, which :func:`_packed` lays out.
_ROUND = "e" + _HOP + "e" + _HOP + "ee"
#: Halve the packed leaves by the pair ahead, while one is left.  ``b`` leaves the
#: input's bit, and a round brings it to the front.  A 1 passes the pairs and keeps
#: the first leaf of each two, and its own cell is a zero then; the pairs and the
#: constants go by, and nothing else, as a zero is ahead.  A 0 is a zero passed on,
#: and the second leaves stay.  Both end on the same queue.
_LOOP = (
    "gyb"
    + (_HOP + _ROUND)
    + ("gyj" + _HOP + "egyefgzgz")
    + ("e" + _HOP + "egy" + _HALVE + "e" + _HOP + "egz")
    + "fegz"
)
#: The inputs a packed leaf holds: eight rows, the most one character may pack.
_LEAF_INPUTS = 3


def _halved(table: str, used: list[int], n: int) -> str:
    """Halve the answers, a character each, by every essential input.

    The seed is a ``0`` an input, the answers from the last row to the first
    and zeros.  Each input's digit goes behind a ``0`` of its own, which it is
    then taken from; the last input halves first.
    """
    if not used:
        return table[0] + "\n" + "h" * n + "i"
    levels = len(used)
    # Level k takes a zero, and looks two past the answers' own.
    lap = _HOP + "e" * (levels + 2)
    parts = ["he" if i in used else "h" for i in range(n)]
    parts += [lap, *("b" if i in used else "f" for i in range(n)), lap]
    for left in range(levels - 1, -1, -1):
        # The last level leaves one zero, which is dropped before the answer.
        parts += ["e" * left, _LEVEL, "e" * (left + 1) if left else "f"]
    seed = "0" * levels + read_at(table, used, n)[::-1] + _ZERO * (levels + 2)
    return seed + "\n" + "".join(parts) + "i"


#: Cells wrap at 16 bits.
_WRAP = 65536

#: What a trip does to neighbouring cells, by kind: a read digit ``x`` less
#: ``s`` is a factor ``f``.  Factors multiply, the leaf ``v`` comes off its base
#: ``b`` and takes the factor beside it, and ``j`` and ``0`` are dropped.
_STEPS = (
    ("xs", "b", "f"),
    ("ff", "c", "f"),
    ("bv", "b", "v"),
    ("fv", "c", "v"),
    ("[j0]", "f", ""),
)
_Steps = tuple[tuple[str, str, str], ...]


def _pattern(steps: _Steps) -> re.Pattern[str]:
    return re.compile("|".join(f"({pattern})" for pattern, _, _ in steps) + "|.")


_STEP = _pattern(_STEPS)


def _trip(
    cells: str, steps: _Steps = _STEPS, pattern: re.Pattern[str] = _STEP
) -> tuple[str, str]:
    """Pass ``cells`` from front to back: the commands, and what they leave."""
    commands, left = [], []
    for step in pattern.finditer(cells):
        if step.lastindex is None:
            command, kept = "e", step[0]
        else:
            _, command, kept = steps[step.lastindex - 1]
        commands.append(command)
        left.append(kept)
    return "".join(commands), "".join(left)


def _factor(weight: int) -> tuple[int, int]:
    """Return ``s`` and ``u`` where a digit ``x`` less ``s`` is ``u`` or ``2**w u``.

    ``49 - s`` is ``2**w`` times ``48 - s`` when ``u = 48 - s`` is the inverse of
    ``2**w - 1``, so one constant doubles a leaf ``w`` times, and the leaf is
    stored divided by every ``u``; weight 1 is ``s = 47``, ``u = 1``.
    """
    unit = pow((1 << weight) - 1, -1, _WRAP)
    return (48 - unit) % _WRAP, unit


def _tail_cells(
    weights: dict[int, int], first: int, n: int
) -> tuple[list[tuple[str, int]], str, int]:
    """The factors' cells, as kind and seed value, the reads among them and ``U``.

    An input's factor is ``u``, times ``2**weight`` if it is 1 (:func:`_factor`);
    ``U`` is every ``u`` multiplied, which the leaf is divided by.  Inputs from
    ``first`` on are read here, one without a weight into a cell the next trip
    drops.
    """
    cells: list[tuple[str, int]] = [("k", 1 << 15), ("k", 48)]
    reads = ["ee"]
    units = 1
    for stream in range(first, n):
        constants: list[tuple[str, int]] = []
        if weight := weights.get(stream, 0):
            offset, unit = _factor(weight)
            units = units * unit % _WRAP
            constants = [("s", offset)]
        cells += [("x" if constants else "j", 0), *constants]
        reads.append("h" + "e" * len(constants))
    return cells, "".join(reads), units


def _spell(values: list[int]) -> str | None:
    """The cells' characters, or None where one has no printable character."""
    cells = list(map(_cell, values))
    return None if None in cells else "".join(cells)  # type: ignore[arg-type]


def _stored(top: int, spare: int, inverse: int, spell: Callable[[int], int]) -> int:
    """``(top + r) * inverse`` for the least ``r`` below ``spare`` it can spell.

    ``r`` sits below every answer bit a shift reaches, so any serves; where
    none spells, ``r = 0`` and :func:`_spell` drops the construction.
    """
    for low in range(spare):
        value = (top + low) * inverse % _WRAP
        if _cell(spell(value)) is not None:
            return value
    return top * inverse % _WRAP


def _shifted(tail: str) -> str:
    """Trip until the leaf has met every factor, then print its top bit."""
    parts = []
    while tail != "kkv":
        commands, tail = _trip(tail)
        parts.append(commands)
    return "".join(parts) + "eedai"


def _packed(table: str, used: list[int], n: int) -> str | None:
    """Halve to one leaf over all but its last inputs, then shift out its bit.

    A leaf sits in the top half of a 16-bit cell: shifted left, its top bit is
    the answer.  The queue is a pair for each input still to halve by, its digit
    and a ``0``, then a zero, the leaves, a zero, the last inputs' constants and
    two zeros.
    """
    projected = read_at(table, used, n)
    within = min(_LEAF_INPUTS, len(used))
    levels = len(used) - within
    rows = 1 << within
    first = used[levels - 1] + 1 if levels else 0
    weights = {stream: 1 << k for k, stream in enumerate(reversed(used[levels:]))}
    cells, reads, units = _tail_cells(weights, first, n)
    inverse = pow(units, -1, _WRAP)
    tops = [
        int(projected[at : at + rows], 2) << 16 - rows
        for at in range(0, len(projected), rows)
    ]
    # The first input halves first, and a 1 keeps the first of two.
    tops = [
        tops[int(f"{at:b}".zfill(levels)[::-1], 2)] for at in reversed(range(len(tops)))
    ]
    values = [top * inverse % _WRAP for top in tops]
    # Only a leaf of zeros needs a base; it is one that no leaf cancels.
    base = 0
    if levels and 0 in values:
        base = next(b for b in range(1, len(values) + 2) if b not in values)

    def spell(value: int) -> int:
        # A leaf the base cancels would be a zero: 65536 has no character.
        return ((base - value) % _WRAP or _WRAP) if base else value

    spare = 1 << 16 - rows
    values = [
        value if _cell(spell(value)) else _stored(top, spare, inverse, spell)
        for top, value in zip(tops, values, strict=True)
    ]
    data = _spell(list(map(spell, values)))
    if base:
        cells.append(("b", base))
        reads += "e"
    constants = _spell([value for kind, value in cells if kind not in "xj"])
    if data is None or constants is None:
        return None
    tail = "".join(kind for kind, _ in cells)
    if not levels:
        return constants + data + "\n" + reads + "e" + _shifted(tail + "v")
    reached = "".join("he" if i in used else "h" for i in range(first)) + _ROUND
    # An ignored input read first is ahead now; one between two pairs takes a round.
    reached += "f" * used[0]
    if first - used[0] > levels:
        passed = ("ee" if i in used else "f" for i in range(used[0], first))
        reached += "".join(passed) + _ROUND
    seed = "0" * levels + f"{_ZERO}{data}{_ZERO}{constants}{_ZERO}{_ZERO}"
    return f"{seed}\n{reached}{_LOOP}fef{reads}ffe{_shifted(tail + 'v')}"


def _counted(counted: SignedSum, n: int) -> str | None:
    """Shift one leaf of answers by the sum of weights.

    The leaf is the answers, at most 16 in a cell; each set input doubles
    it its weight in times, and the top bit is the answer.
    """
    cells, reads, units = _tail_cells(dict(enumerate(counted.weights)), 0, n)
    inverse = pow(units, -1, _WRAP)
    rows = len(counted.outputs)
    leaf = _stored(int(counted.outputs, 2) << 16 - rows, 1 << 16 - rows, inverse, int)
    seed = _spell([*(value for kind, value in cells if kind not in "xj"), leaf])
    if seed is None:
        return None
    tail = "".join(kind for kind, _ in cells)
    return seed + "\n" + reads + "e" + _shifted(tail + "v")


#: What a trip of the selection's region does, by kind: an index digit ``x``
#: times its weight ``w``, and the last one ``y`` plus ``q``, are terms ``i``
#: that add up; a leaf input's digit ``u`` less ``s`` is a factor ``f``, and
#: factors multiply; an ignored digit ``z`` is dropped.
_GATHERS = (
    ("xw", "c", "i"),
    ("yq", "a", "i"),
    ("ii", "a", "i"),
    ("us", "b", "f"),
    ("ff", "c", "f"),
    ("z", "f", ""),
)
_GATHER = _pattern(_GATHERS)
#: Drop as many leaves as the count ahead: ``j`` takes one off it, the factor
#: and both print constants go by, and ``f`` drops the front leaf.
_DROP = "gyjeeef" + _HOP + "egz"
#: Drop the spent count, keep the chosen leaf and drop the rest, then print
#: the top bit of the leaf times the factor, as :func:`_shifted` does.
_PICK = "feeeegyfgzfeeeceedai"


def _selected(table: str, used: list[int], n: int) -> str | None:
    """Count the leaf to keep, then drop that many and shift out its bit.

    Past the last three inputs, which pack eight rows a leaf, the others are
    one count ``r``: each digit times its weight, the last plus ``q``, which
    takes off every digit's 48.  The last three are one factor, as in
    :func:`_packed`.  Both are gathered in a few trips of a small region ahead
    of the print constants and the leaves, each brought round by one hop.  A
    leaf's low byte is a 1, so none is zero.  Every drop laps the T/8 leaves,
    so a row takes about ``(T/8)**2`` steps.
    """
    within = 3
    count = len(used) - within
    if count < 1:
        return None
    index, low = used[:count], used[count:]
    weights = {stream: 1 << k for k, stream in enumerate(reversed(low))}
    kinds: list[str] = []
    constants: list[int] = []
    units = 1
    for stream in range(n):
        if stream in index:
            at = index.index(stream)
            if at == count - 1:
                kinds += "yq"
                constants.append(-48 * ((1 << count) - 1) % _WRAP)
            else:
                kinds += "xw"
                constants.append(1 << count - 1 - at)
        elif stream in weights:
            offset, unit = _factor(weights[stream])
            units = units * unit % _WRAP
            kinds += "us"
            constants.append(offset)
        else:
            kinds.append("z")
    inverse = pow(units, -1, _WRAP)
    projected = read_at(table, used, n)
    # A low byte of 1 up keeps a leaf nonzero.
    leaves = [
        _stored((int(projected[at : at + 8], 2) << 8) + 1, 255, inverse, int)
        for at in range(0, len(projected), 8)
    ]
    region = "".join(kinds)
    parts = ["".join("e" if kind in "wqs" else "h" for kind in kinds), _HOP, "e"]
    while region != "if":
        commands, region = _trip(region, _GATHERS, _GATHER)
        parts += [commands, _HOP, "e"]
    seed = _spell([*constants, 1 << 15, 48, *leaves])
    if seed is None:
        return None
    return seed + _ZERO + "\n" + "".join(parts) + _DROP + _PICK


#: Characters past ASCII a program may use: a byte a character is 256, and a
#: listing of constants up to eight more (the Boolean contract's cap).  Past
#: it a selection's dozen constants would hide bits; the packed leaves answer.
_MOST_SYMBOLS = 256 + 8


def _symbols(program: str) -> int:
    return len({character for character in program if not character.isascii()})


def _programs(table: str) -> list[str]:
    """Return each construction's program within the symbol cap, the base first."""
    return [p for p in _constructions(table) if _symbols(p) <= _MOST_SYMBOLS]


def _constructions(table: str) -> list[str]:
    """Return each construction's program, the base first."""
    n = _validate_truth_table(table)
    programs: list[str | None] = []
    for used in readings(table, n):
        programs.append(_halved(table, used, n))
        if not used:
            return [p for p in programs if p is not None]
        if _LEAF_INPUTS:
            programs.append(_packed(table, used, n))
        programs += [
            _counted(counted, n)
            for counted in signed_sums(input_weights(table, n, essential=used))
            if len(counted.outputs) <= 16 and min(counted.weights) >= 0
        ]
    if (walked := walked_taglate(table)) is not None:
        programs.append(walked)
    for used in readings(table, n):
        if (selected := _selected(table, used, n)) is not None:
            programs.append(selected)
    return [p for p in programs if p is not None]


#: Pair commands a selection may spend on two adjacent URL characters.
_PAIRS: dict[str, Callable[[int, int], int]] = {
    "a": lambda x, y: x + y,
    "b": lambda x, y: (x - y) % 65536,
    "d": lambda x, y: x // y,
}


def _url_values(layers: int) -> list[int]:
    """The queue after ``layers`` ``t``s from empty: nested URLs."""
    prefixes: list[str] = []
    suffixes: list[str] = []
    prefix, suffix = _PREFIX, _SUFFIX
    for _ in range(layers):
        prefixes.append(prefix)
        suffixes.append(suffix)
        prefix, suffix = percent_encode(prefix), percent_encode(suffix)
    # Encoding distributes over concatenation; nested URLs are these layers.
    return list(map(ord, "".join(prefixes + suffixes[::-1])))


def _select(values: list[int], targets: list[int], cap: int) -> tuple[str, list[int]]:
    """Return the selection commands and kept cells, or empty if one misses.

    Each target keeps the next value, or adjacent pair, within ``cap`` above
    it, as a seven-bit cell; the values between and after are dropped.
    A larger ``cap`` never ends a target later, so never misses more.
    """
    commands: list[str] = []
    kept: list[int] = []
    index = 0
    for target in targets:
        top = min(target + cap, 127)
        command = "f"
        while command == "f":
            if index >= len(values):
                return "", []
            value, *after = values[index : index + 2]
            pairs = [
                (result, name)
                for other in after
                for name, pair in _PAIRS.items()
                if target <= (result := pair(value, other)) <= top
            ]
            if target <= value <= top:
                pairs = [(value, "e")]
            result, command = min(pairs, default=(0, "f"))
            commands.append(command)
            index += 1 + (command in _PAIRS)
        kept.append(result)
    commands.append("f" * (len(values) - index))
    return "".join(commands), kept


#: How far above its target a seed's character may be found.  2 reaches a digit
#: from the ``2`` of ``%2F`` and 13 from any URL's ``=``, and 13 reaches all that
#: any distance does.  Counting down costs a pass a unit, so no third one pays:
#: over 165 seeds these are 0.3% longer than the best of all distances.
_CAPS = (13, 2)


def _seed_commands(seed: str) -> str:
    """Build a generator seed from the empty queue with bounded ASCII passes.

    Each cell is the next URL character, or ``a``/``b``/``d`` of an adjacent
    pair, at most ``cap`` above it, then counted down: one pass a unit of
    ``cap``.  A layer of URL costs a command a character, so each of
    :data:`_CAPS` takes the fewest that serve the seed, and then the least
    ``cap`` they allow.
    """
    targets = [ord(c) % _WRAP for c in seed]
    best = ""
    for cap in _CAPS:
        for layers in range(1, len(targets) + 2):
            values = _url_values(layers)
            # 2 never reaches some characters, and more layers than this lose.
            if best and len(values) >= len(best):
                return best
            if _select(values, targets, cap)[0]:
                break
        else:
            continue
        served = partial(_select, values, targets)
        least = bisect_left(range(cap), 1, key=lambda at: bool(served(at)[0]))
        selection, kept = served(least)
        parts = ["t" * layers, selection]
        # Each j/e rotates once, so a complete pass restores FIFO order.
        while kept != targets:
            for index, target in enumerate(targets):
                decrement = kept[index] > target
                parts.append("j" if decrement else "e")
                kept[index] -= decrement
        built = "".join(parts)
        best = min(best or built, built, key=len)
    return best


def _bootstrapped(program: str) -> str:
    """Return ``program`` with its literal seed rebuilt from the empty queue."""
    seed, _, commands = program.partition("\n")
    return "\n" + _seed_commands(seed) + commands


def _bootstraps(programs: list[str]) -> list[str]:
    """Bootstrap each program that could still be shortest and can be bootstrapped.

    A cell takes a command or more, so a bootstrap is no shorter than its seed:
    a walk's spares the thousands of cells of a wide table's halving.
    """
    built: list[str] = []
    for program in sorted((p for p in programs if not _wide_seed(p)), key=len):
        if not built or len(program) < min(map(len, built)):
            built.append(_bootstrapped(program))
    return built


def _wide_seed(program: str) -> bool:
    """Whether the seed holds packed leaves, which no bootstrap can build.

    URL characters only count down to a seed.
    """
    return any(ord(c) % _WRAP > 127 for c in program.partition("\n")[0])


def taglate(truth_table: str, width: int | None = None) -> str:
    """Return Taglate code; narrow seeds bootstrap an empty queue."""
    programs = _programs(truth_table)
    if width is None:
        return min(programs, key=len)
    fits = [p for p in programs if len(p.partition("\n")[0]) <= width]
    if not fits:
        fits = _bootstraps(programs)
    return min((wrap_program(program, "taglate", width) for program in fits), key=len)


def balance_taglate(table: str) -> str:
    """Compare literal and bootstrapped folds of the queue constructions."""
    programs = _programs(table)
    candidates = list(programs)
    regimes = []
    for program in programs:
        seed, _, commands = program.partition("\n")
        regimes.append((program, len(seed), max(len(seed), len(commands))))
    regimes += [(program, 1, len(program)) for program in _bootstraps(programs)]
    for program, lower, upper in regimes:
        length = len(program.partition("\n")[2])
        # The seed adds one row: W=w, H=1+ceil(length/w); the floor of
        # w*w-A*w=A*length (A=CELL_ASPECT), or one more: XOR is 10 at 8, 9 at 9.
        crossing = (CELL_ASPECT + isqrt(CELL_ASPECT**2 + 4 * CELL_ASPECT * length)) // 2
        candidates += [
            wrap_program(program, "taglate", min(upper, max(lower, width)))
            for width in (crossing, crossing + 1)
        ]
    return min(candidates, key=balance_score)


def taglate_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return taglate(request.table, request.width)


def taglate_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return balance_taglate(request.table)
