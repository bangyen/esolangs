"""Taglate Boolean generator: halve the table a pass, scale one leaf, keep its bit.

A leaf packs the rows of the last inputs.  The queue is the leaves, which are
nonzero, then zeros, constants and the other inputs as bits.  A pass ``gyfegz``
drops a cell and rotates the next until a zero, so with the bit ahead of the
leaves it keeps the even ones, and without it the odd ones; either way the
level ends on the same cell.  Each trip around the queue also folds constants:
an input becomes ``2**weight`` if it is 1, and their product shifts the leaf.

Interchangeable inputs with at most 16 sums are one leaf, doubled a set
input's weight in times (:func:`_counted`): majority at n=12 919 -> 85 chars.
Two classes side by side count one down over leaves of the other
(:func:`_crossed`).
Where the leading inputs leave only two tables, a pass over them finds the
bit a second pass halves by first, its seed carried through the first
(:func:`_split`): n=12 random xor halves 651 chars against 904.

Size:
    T/8 cells and O(n^2) chars; n=10 random 1847: 430 chars, n=10 parity:
    75 chars, n=9 random 1847: 324 chars.  An ignored input costs two.
    Few-state tables are walked by one loop (:mod:`.walk`): two adjacent ones
    at n=12 904 -> 140 chars, two numbers compared 919 -> 217, their bits in
    step.
"""

import re
from collections.abc import Callable
from itertools import groupby
from math import isqrt

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.reflow import wrap_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.taglate.interpreter import _PREFIX, _SUFFIX, percent_encode
from esolangs.languages.taglate.walk import walked_taglate
from esolangs.runtime._program import Program

#: Constants and wide leaves are stored as astral characters: the seed reads
#: ``ord % 65536``, so U+10000 + v carries any 16-bit value past every line
#: break and surrogate.
_ASTRAL = 0x10000
#: Rotate to the zero past the leaves.
_HOP = "gyegz"
#: Drop a cell, keep the next, until a zero.
_HALVE = "gyfegz"
#: Halve by the bit ahead of the leaves.  A 1 drops itself and the odd leaves,
#: and ``f`` a zero; a 0 skips that, is dropped, and the even leaves go.  It
#: then drops one zero and rotates one, so both end on the same queue.
_LEVEL = _HALVE + "fgy" + _HALVE + "fegz"

#: What a trip does to neighbouring cells, by kind: a read digit ``x`` times
#: ``m``, less ``s``, is a factor ``f``; with printable constants it loses ``z``
#: first and gains ``p`` last.  Factors multiply, the leaf ``v`` comes off its
#: base ``b`` and takes the factor beside it, and ``j`` and ``0`` are dropped.
#: Of a class only counted (:func:`_crossed`), a digit ``r`` less ``n`` is a bit
#: ``q``, and bits add up.
_STEPS = (
    ("xm", "c", "y"),
    ("[xy]s", "b", "f"),
    ("xz", "b", "w"),
    ("wm", "c", "u"),
    ("up", "a", "f"),
    ("ff", "c", "f"),
    ("bv", "b", "v"),
    ("fv", "c", "v"),
    ("[j0]", "f", ""),
    ("rn", "b", "q"),
    ("qq", "a", "q"),
    ("gx|ty", "b", "f"),
)
_STEP = re.compile("|".join(f"({pattern})" for pattern, _, _ in _STEPS) + "|.")


def _trip(cells: str) -> tuple[str, str]:
    """Pass ``cells`` from front to back: the commands, and what they leave."""
    commands, left = [], []
    for step in _STEP.finditer(cells):
        if step.lastindex is None:
            command, kept = "e", step[0]
        else:
            _, command, kept = _STEPS[step.lastindex - 1]
        commands.append(command)
        left.append(kept)
    return "".join(commands), "".join(left)


def _one_input(used: int, n: int, *, inverted: bool) -> str:
    """Print the one essential input, or 97 less it: ``0`` and ``1`` sum to 97."""
    late = "h" * (n - 1 - used)
    if inverted:
        early = "h" * used + "e" + "f" * used if used else ""
        return f"a\n{early}hb{late}i"
    return f"\n{'h' * used}{'f' * used}h{late}i"


def _tail_cells(
    used: list[int],
    first: int,
    n: int,
    *,
    wide: bool,
    weights: dict[int, int] | None = None,
) -> tuple[list[tuple[str, int]], str]:
    """The factors' cells, as kind and seed value, and the reads among them.

    ``used`` are the leaf's inputs, most significant first; inputs from
    ``first`` on are read here, an ignored one into a cell the next trip drops.
    ``weights`` replace the binary ones; a negative one's factor counts the
    input's zero, taken from a cell before it.
    """
    cells: list[tuple[str, int]] = []
    reads = []
    weights = weights or {stream: 1 << k for k, stream in enumerate(reversed(used))}
    for stream in range(first, n):
        constants: list[tuple[str, int]] = []
        weight = weights.get(stream, 0)
        if weight < 0:
            scale = (1 << -weight) - 1
            cells += [("g" if scale == 1 else "t", 49 * scale + 1), ("x", 0)]
            cells += [("m", scale)] * (scale > 1)
            reads.append("eh" + "e" * (scale > 1))
            continue
        if weight:
            scale = (1 << weight) - 1
            constants = [("s", 48 * scale - 1)]
            if weight > 1:
                constants = [("m", scale), *constants]
                if not wide:
                    constants = [("z", 48), ("m", scale), ("p", 1)]
        cells += [("x" if constants else "j", 0), *constants]
        reads.append("h" + "e" * len(constants))
    return cells, "".join(reads)


def _crossed(truth_table: str, n: int) -> str | None:
    """Drop a leaf for each one of a class and shift the next by the other's.

    A leaf is the answers at one count of the first class, by the second's
    count from the top bit, over a 1 that keeps it nonzero.  The first
    count, just ahead of the leaves, runs down to zero, dropping one a lap;
    the rest go once the leaf it stops at is past them, beside the second
    class's factor.  None unless two classes stand one after the other.  Two
    classes of six at n=12: 919 -> 155 chars.
    """
    counted = counted_lookup(WeightedLookup(*input_weights(truth_table, n)))
    if counted is None:
        return None
    weights, table = counted
    classes = [weight for weight, _ in groupby(filter(None, weights))]
    if len(classes) != 2:
        return None
    low, high = sorted(classes)
    rows = [table[i : i + high] for i in range(0, len(table), high)]
    columns = ["".join(column) for column in zip(*rows, strict=True)]
    programs = []
    for dropped, leaves in ((high, rows), (low, columns)):
        if len(leaves[0]) > 15:
            continue
        store = [("l", int(leaf, 2) << 16 - len(leaf) | 1) for leaf in leaves]
        store.append(("o", 0))
        # An input's cell comes from ``h``, so it seeds nothing.
        cells: list[tuple[str, int | None]] = [("k", 1 << 15), ("k", 48)]
        reads = "ee"
        last = max(i for i, weight in enumerate(weights) if weight == dropped)
        for i, weight in enumerate(weights):
            if not weight:
                cells.append(("j", None))
                reads += "h"
                continue
            cells += (
                [("r", None), ("n", 48)]
                if weight == dropped
                else [("x", None), ("s", 47)]
            )
            reads += "he"
            if i == last:
                cells += store
                reads += "e" * len(store)
        parts, tail = [reads], "".join(kind for kind, _ in cells)
        kept = "l" * len(leaves) + "o"
        while tail not in (f"kkq{kept}f", f"kkfq{kept}"):
            commands, tail = _trip(tail)
            parts.append(commands)
        ahead = tail[2] == "q"
        parts += [
            "ee" if ahead else "eee",
            "gyjfgyegzeeeegz",
            "fegyfgzf",
            "eee" if ahead else "ee",
            "ceedai",
        ]
        seed = (value for _, value in cells if value is not None)
        programs.append(
            "".join(chr(v if v == 48 else _ASTRAL + v) for v in seed)
            + "\n"
            + "".join(parts)
        )
    return min(programs, key=len, default=None)


def _halving(used: list[int], table: str, n: int, *, wide: bool) -> str:
    """Halve to one leaf over all but its last inputs, then shift out its bit.

    A wide leaf is eight rows, the most one character may pack, in the top
    half of a 16-bit cell: shifted left, its top bit is the answer.  A
    printable one is four, shifted right, and a loop keeps the low bit.
    """
    seed, commands = _passes(used, table, n, wide=wide, held="")
    return seed + "\n" + commands + ("eedai" if wide else "eeedeegyjjegzfai")


def _passes(
    used: list[int], table: str, n: int, *, wide: bool, held: str
) -> tuple[str, str]:
    """Return :func:`_halving`'s seed, and its commands short of the finish.

    ``held`` is a second program's seed, carried among the constants and
    passed over by every trip.
    """
    within = min(3 if wide else 2, len(used))
    levels = len(used) - within
    rows = 1 << within
    leaves = [table[i : i + rows] for i in range(0, len(table), rows)]
    # Every pass keeps the odd leaves for a 0, hence the reversed order.
    if wide:
        values = [int(leaf, 2) << 16 - rows for leaf in reversed(leaves)]
        # Only a leaf of zeros needs a base; it is one that no leaf cancels.
        base = 0
        if levels and 0 in values:
            base = next(b for b in range(1, len(values) + 2) if b not in values)
    else:
        values = [int(leaf[::-1], 2) for leaf in reversed(leaves)]
        base = 48
    stored = [(base - value) % 65536 if base else value for value in values]

    first = used[levels - 1] + 1 if levels else 0
    factors, reads = _tail_cells(used[levels:], first, n, wide=wide)
    if wide:
        cells = [("k", 1 << 15), ("k", 48), *factors]
        reads = "ee" + reads
    else:
        cells = [*factors, ("o", 0), ("k", 48)]
        reads += "ee"
    if base:
        cells.append(("b", base))
        reads += "e"

    def spell(value: int) -> str:
        return chr(value if value in (0, 48) or not wide else _ASTRAL + value)

    data = "".join(map(spell, stored))
    constants = "".join(spell(value) for kind, value in cells if kind not in "xj")
    tail = "".join(kind for kind, _ in cells)
    if held:
        # Between the two constants: the leaf still meets its factors, and
        # ``0`` still follows the leaf's bit.
        skip = "e" * len(held)
        constants = constants[0] + held + constants[1:]
        tail = tail[0] + "." * len(held) + tail[1:]
        reads = "e" + skip + reads[1:]
    if levels:
        # Level k takes a zero, and looks two past the leaves' own.
        seed = "0" * levels + data + "\0" * (levels + 2) + constants
        inner = set(used[:levels])
        lead = "".join("he" if i in inner else "h" for i in range(first))
        digits = "".join("xs" if i in inner else "j" for i in range(first))
        lap = _HOP + "e" * (levels + 2)
        parts = [lead, lap, reads, _trip(digits)[0], lap]
        for left in range(levels - 1, -1, -1):
            commands, tail = _trip(tail)
            parts += [commands, "e" * left, _LEVEL]
            # The last level leaves one zero, which the next trip drops.
            parts.append("e" * (left + 1) if left else "")
        tail = f"0{tail}v0"
    else:
        seed = constants + data
        parts = [reads + "e"]
        tail += "v"
    done = "k" + "." * len(held) + "kv" if wide else "fokv"
    while tail != done:
        commands, tail = _trip(tail)
        parts.append(commands)
    return seed, "".join(parts)


def _split(truth_table: str, n: int) -> str | None:
    """Halve a leading table, then another with its bit as the top input.

    The first pass carries the second's seed behind its constants, so it
    ends on the bit as a character ahead of that seed: where the second's
    read of its top input would have left it.  None unless each pass reads
    all its inputs and halves at least once.
    """
    programs = []
    for m, bits, joined in split_tables(truth_table, n):
        k = n - m + 1
        halves = ((bits, m), (joined, k))
        if any(x < 4 or len(essential_inputs(t, x)) < x for t, x in halves):
            continue
        second, later = _passes(list(range(k)), joined, k, wide=True, held="")
        first, early = _passes(list(range(m)), bits, m, wide=True, held=second)
        skip = "e" * len(second)
        # The queue is ``k`` seed ``0`` leaf: divide the leaf by ``k``, add
        # ``0``, and turn until the character follows all but the seed's first.
        handed = "e" + skip + "ed" + skip + "a" + skip + "ee"
        programs.append(first + "\n" + early + handed + later[2:] + "eedai")
    return min(programs, key=len, default=None)


def _counted(counted: SignedSum, n: int) -> str:
    """Shift one leaf of answers by the sum of weights.

    The leaf is the answers, at most 16 in a cell; each set input doubles
    it its weight in times, a negative one's zero does, and the top bit is
    the answer.
    """
    weights = {i: weight for i, weight in enumerate(counted.weights) if weight}
    factors, reads = _tail_cells([], 0, n, wide=True, weights=weights)
    cells = [("k", 1 << 15), ("k", 48), *factors]
    leaf = int(counted.outputs, 2) << 16 - len(counted.outputs)
    seed = "".join(
        chr(value if value == 48 else _ASTRAL + value)
        for value in (*(value for kind, value in cells if kind not in "xj"), leaf)
    )
    parts = ["ee" + reads + "e"]
    tail = "".join(kind for kind, _ in cells) + "v"
    while tail != "kkv":
        commands, tail = _trip(tail)
        parts.append(commands)
    return seed + "\n" + "".join(parts) + "eedai"


def _taglate_raw(truth_table: str, *, wide: bool = True) -> str:
    """Build a Taglate program computing the given truth table.

    Constants use one seed character, n reads and a print.
    ``wide=False`` keeps the four-row leaves, whose seed a bootstrap can
    build: URL characters only count down to it.
    """
    n = _validate_truth_table(truth_table)

    if (bit := constant_output(truth_table)) is not None:
        return bit + "\n" + "h" * n + "i"
    used = essential_inputs(truth_table, n)
    if len(used) == 1:
        return _one_input(used[0], n, inverted=truth_table[0] == "1")
    halving = _halving(used, read_at(truth_table, used, n), n, wide=wide)
    if wide:
        summed = signed_sums(WeightedLookup(*input_weights(truth_table, n)))
        routes = [_counted(s, n) for s in summed if len(s.outputs) <= 16]
        rest = (_crossed(truth_table, n), _split(truth_table, n))
        routes += [route for route in rest if route is not None]
        halving = min([halving, *routes], key=len)
    return halving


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
        while True:
            if index >= len(values):
                return "", []
            value = values[index]
            if target <= value <= top:
                commands.append("e")
                kept.append(value)
                index += 1
                break
            if index + 1 < len(values):
                pairs = [
                    (result, command)
                    for command, pair in _PAIRS.items()
                    if target <= (result := pair(value, values[index + 1])) <= top
                ]
                if pairs:
                    result, command = min(pairs)
                    commands.append(command)
                    kept.append(result)
                    index += 2
                    break
            commands.append("f")
            index += 1
    commands.append("f" * (len(values) - index))
    return "".join(commands), kept


def _seed_commands(seed: str) -> str:
    """Build a generator seed from the empty queue with bounded ASCII passes.

    Each cell is the next URL character, or ``a``/``b``/``d`` of an adjacent
    pair, at most ``cap`` above it, then counted down: one pass a unit of
    ``cap``.  More layers offer more characters but each costs one command,
    so the layer count stops once the characters alone outweigh the best.
    One selection at the most passes that could still win rules most layers
    out: 6.6 -> 1.6 s on a 14-input table of 26 states.
    """
    targets = list(map(ord, seed))
    best = ""
    for layers in range(1, len(targets) + 2):
        values = _url_values(layers)
        if best and len(values) >= len(best):
            break
        # A selection is at least a command a value, less one a target.
        room = len(best) - 1 - layers - len(values) + len(targets)
        low, high = 0, min(127, room // len(targets)) if best else 127
        if high < 0 or not _select(values, targets, high)[0]:
            continue
        while low < high:
            middle = (low + high) // 2
            low, high = (
                (low, middle)
                if _select(values, targets, middle)[0]
                else (middle + 1, high)
            )
        selection, kept = _select(values, targets, low)
        passes = max(k - t for k, t in zip(kept, targets, strict=True))
        if best and layers + len(selection) + passes * len(targets) >= len(best):
            continue
        parts = ["t" * layers, selection]
        # Each j/e rotates once, so a complete pass restores FIFO order.
        for _ in range(passes):
            for index, target in enumerate(targets):
                decrement = kept[index] > target
                parts.append("j" if decrement else "e")
                kept[index] -= decrement
        best = "".join(parts)
    return best


def _bootstrapped(program: str) -> str:
    """Return ``program`` with its literal seed rebuilt from the empty queue."""
    seed, _, commands = program.partition("\n")
    return "\n" + _seed_commands(seed) + commands


def _bootstraps(programs: list[str]) -> list[str]:
    """Bootstrap each program that could still be shortest.

    A cell takes a command or more, so a bootstrap is no shorter than its seed:
    a walk's spares the thousands of cells of a wide table's halving.
    """
    built: list[str] = []
    for program in sorted(programs, key=len):
        if not built or len(program) < min(map(len, built)):
            built.append(_bootstrapped(program))
    return built


def _programs(table: str, *, wide: bool = True) -> list[str]:
    """The halving, and the walk (:mod:`.walk`) before it where shorter."""
    program = _taglate_raw(table, wide=wide)
    found = walked_taglate(table)
    best = program if found is None else min(program, found, key=len)
    # For two numbers, their bits in step.
    if (n := len(table).bit_length() - 1) % 2 == 0:
        _, order, *_ = named_orders(range(n))
        found = walked_taglate(read_at(table, order, n), halves=True)
        best = best if found is None else min(best, found, key=len)
    return [best, program] if len(best) < len(program) else [program]


def taglate(truth_table: str, width: int | None = None) -> str:
    """Return Taglate code; narrow seeds bootstrap an empty queue."""
    programs = _programs(truth_table)
    if width is None:
        return programs[0]
    if any(len(program.partition("\n")[0]) > width for program in programs):
        fits = [p for p in programs if len(p.partition("\n")[0]) <= width]
        programs = fits or _bootstraps(_programs(truth_table, wide=False))
    return min(
        (wrap_program(program, "taglate", width) for program in programs), key=len
    )


def _wide_seed(seed: str) -> bool:
    """Whether ``seed`` holds wide leaves, which no bootstrap can build."""
    return any(ord(c) >= _ASTRAL for c in seed)


def balance_taglate(table: str) -> str:
    """Compare literal and bootstrapped folds of the queue constructions.

    A wide seed cannot bootstrap (URL characters only count down to a
    seed), so the nibble construction is folded beside it.
    """
    programs = _programs(table)
    if _wide_seed(programs[-1].partition("\n")[0]):
        programs = [*dict.fromkeys(programs + _programs(table, wide=False))]
    candidates = list(programs)
    regimes = []
    for program in programs:
        seed, _, commands = program.partition("\n")
        regimes.append((program, len(seed), max(len(seed), len(commands))))
    # A one-input table may need no seed.
    seeded = [p for p in programs if p[0] != "\n" and not _wide_seed(p)]
    regimes += [(program, 1, len(program)) for program in _bootstraps(seeded)]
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
