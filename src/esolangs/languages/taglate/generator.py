"""Taglate Boolean generator: select a sixteen-row leaf, divide, then keep a bit.

Size:
    O(T) characters; n=10 random 1847: 1,509 chars, n=10 parity: 1,041
    chars, n=9 random 1847: 1,012 chars. Ignored inputs use a smaller table.
    The shared route takes parity from n=9 and mod3_narrow from n=10
    (n=16: 2,808 chars against 50,739).
"""

from itertools import pairwise
from math import isqrt

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.reflow import wrap_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.taglate.interpreter import _PREFIX, _SUFFIX, percent_encode
from esolangs.languages.taglate.shared import shared_taglate
from esolangs.runtime._program import Program


def _half_select(pairs: int, ahead: int, n: int) -> str:
    """Branch on the front input, skip the kept half, drop the rejected one."""
    return (
        "gy"
        + "e" * pairs
        + "gz"
        + "e" * ahead
        + "f" * pairs
        + "gy"
        + "e" * (n + 2)
        + "gz"
    )


def _even_reduce(pairs: int, retired: int, cells: int) -> str:
    """Reduce block: select half the value slots, keep every input cell.

    The queue holds ``2*pairs`` value slots ``[0, s0, 0, s1, ...]``, then
    two nonzero sentinels, then ``cells`` data cells; ``retired`` precede
    the next input.  The rotation brings the next input to the front; ``gy ... gz``
    branches on it so the ``e^pairs`` strides past the half of the value
    slots the input rejects; ``e^ahead`` skips the untouched half and
    ``f^pairs`` drops it.  The stride lands on a 0 slot only if ``ahead``
    is even.
    """
    return "e" * (2 * pairs + 2 + retired) + _half_select(pairs, cells - retired, cells)


def _with_discards(reduced: str, used: list[int], n: int) -> str:
    """Re-expand the program for ``used`` inputs to read all ``n``.

    Each ignored input is read with ``h``, rotated to the front with ``e``
    once per queued cell, and dropped with ``f``, leaving the queue as the
    reduced program expects.  The count is the queue length at that point
    (seed plus the reads so far), computed, not searched.
    """
    seed, commands = reduced.split("\n", 1)
    discard = "h" + "e" * len(seed) + "f"
    reads = commands.split("h")
    parts = [reads[0] + "h"]
    for read, (before, after) in enumerate(pairwise(used), start=1):
        between = "h" + "e" * (len(seed) + read) + "f"
        parts.append(between * (after - before - 1))
        parts.append(reads[read] + "h")
    # Trailing ignored inputs queue behind everything, so they are read just
    # before the closing print, which takes the front.
    parts.append(reads[-1][:-1] + "h" * (n - used[-1] - 1) + reads[-1][-1])
    return seed + "\n" + discard * used[0] + "".join(parts)


def _affine(truth_table: str) -> str:
    """One input: ``base + bit * coeff`` by ``b``/``c``/``a`` queue arithmetic.

    The general layout needs two inputs, so n == 1 cannot share it.
    """
    base = _ASCII_ZERO + int(truth_table[0])
    coeff = (int(truth_table[1]) - int(truth_table[0])) % 65536
    seed = "0" + chr(coeff) + chr(base)
    return seed + "\n" + "h" + "e" * 3 + "b" + "e" * 2 + "ca" + "i"


def _full_layout(truth_table: str, n: int) -> str:
    """Select a printable four-bit leaf, then divide by its two input factors."""
    leaves = 1 << (n - 2)
    packed = [
        sum(int(bit) << offset for offset, bit in enumerate(truth_table[i : i + 4]))
        for i in range(0, len(truth_table), 4)
    ]
    # Input i's group is gaps[i] cells, its input then zeros; the last is
    # [B,1,1,0,48,0].  Level i strides 2^(n-2-i) from input i: the last
    # three tested land on the zero four before B, earlier ones past the
    # data on an even (zero) value slot, so every gap is even and no input
    # is hit.  A two-cell group everywhere fails at 00000001, row 6.
    gaps = ([2] * n + [8, 4, 2, 4, 2])[1 - n :]
    starts = [sum(gaps[:i]) for i in range(n)]
    seed = "".join("0" + "\0" * (gap - 1) for gap in gaps) + "0\1\1" + "\0" + "0\0"
    seed += "".join("\0" + chr(32 + value) for value in reversed(packed))
    seed += " 0\1\3"
    # The first n-2 bits keep the trailing/leading half for 0/1, hence
    # reversed leaves; within each nibble the last two bits index low-first.
    prefix = "".join("h" + "e" * gap for gap in gaps) + "h" + "e" * (2 * leaves + 10)
    prefix += "".join("b" + "e" * (gap - 1) for gap in gaps) + "beeeee"
    cells = starts[-1] + 8
    reductions = "".join(
        _even_reduce(leaves >> level, 2 + starts[level], cells)
        for level in range(n - 2)
    )
    # Keep [x,32,1,3,A,B,1,1,0,48]; discard retired bits and zeros.
    prune = "feefee" + "f" * starts[-2] + "e" + "f" * (gaps[-1] - 1) + "eeeeef"
    # x-=32; D_A=1+3A; x/=D_A; D_B=1+B; x/=D_B.
    divide = "b" + "ec" + "e" * 6 + "a" + "e" * 5 + "dc" + "e" * 4 + "aeedee"
    # [q,0,48]: decrement q, toggle the accumulator, rotate 48. q<=15.
    parity = "gyjjegzfai"
    return seed + "\n" + prefix + reductions + prune + divide + parity


#: Hex leaves are stored as astral characters: the seed reads ``ord % 65536``,
#: so U+10000 + v carries any 16-bit value past every line break and surrogate.
_ASTRAL = 0x10000
#: The last tested input's group: its strides 2..16 land in its own zeros,
#: and from 32 every stride wraps past the data onto an even (zero) slot.
_LAST_GAP = 11


def _hex_layout(truth_table: str, n: int) -> str:
    """Select a sixteen-row leaf, then divide by its four input factors.

    As :func:`_full_layout`, with the last four inputs A, B, C, D dividing by
    (1+255A)(1+15B)(1+3C)(1+D).  A 1-branch drops the leading half, which
    leaves the kept leaves ``cells + 2`` ahead: one rotation lands on the
    first, a zero slot, because the stored values and their ``base`` are
    nonzero -- the smallest base no leaf cancels, which exists among the
    first ``leaves + 1``.
    """
    leaves = 1 << (n - 4)
    packed = [
        sum(int(bit) << offset for offset, bit in enumerate(truth_table[i : i + 16]))
        for i in range(0, len(truth_table), 16)
    ]
    cancelled = {-value % 65536 for value in packed}
    base = next(b for b in range(1, leaves + 2) if b not in cancelled)
    gaps = [2] * (n - 5) + [_LAST_GAP] * (n > 4) + [3, 3, 1]
    starts = [sum(gaps[:i]) for i in range(len(gaps) + 1)]
    groups = ["0" + "\0" * (gap - 1) for gap in gaps[:-3]] + ["0\1\x0f", "0\1\3", "0"]
    seed = "".join(groups) + "0\1\1" + "\u8000\u8000" + "0"
    seed += "".join(
        "\0" + chr(_ASTRAL + (value + base) % 65536) for value in reversed(packed)
    )
    seed += chr(_ASTRAL + base) + "0\1\xff"
    prefix = "".join("h" + "e" * gap for gap in gaps) + "h" + "e" * (2 * leaves + 10)
    prefix += "".join("b" + "e" * (gap - 1) for gap in gaps) + "beeeee"
    cells = starts[-1] + 8
    reductions = "".join(
        "e" * (2 * pairs + 4 + starts[level])
        + "gy"
        + "e" * pairs
        + "gz"
        + "e" * (cells - 2 - starts[level])
        + "f" * pairs
        + "gy"
        + "e" * (cells + 2)
        + "gz"
        for level in range(n - 4)
        for pairs in [leaves >> level]
    )
    # Keep [x,base,1,255,A,1,15,B,1,3,C,D,1,1,K,K,48], K = 2^15.
    prune = "feefee" + "f" * (starts[-1] - 7) + "e" * 13
    # x-=base; D_A=1+255A; D_B=1+15B; D_C=1+3C; D_D=1+D; x/=each.
    divide = "b" + "ec" + "e" * 13 + "a" + "ec" + "e" * 11 + "a" + "ec" + "e" * 9
    divide += "a" + "c" + "e" * 8 + "a" + "eee" + "d" + "e" * 6 + "d" + "e" * 5
    divide += "d" + "eeee" + "d" + "eee"
    # x*K wraps to K times its low bit, so x*K/K is the bit: no parity loop.
    return seed + "\n" + prefix + reductions + prune + divide + "ceedai"


def _lookup(truth_table: str, n: int, *, wide: bool) -> str:
    """The seeded lookup over the essential inputs, ignored ones discarded."""
    used = essential_inputs(truth_table, n)
    kept = len(used)
    table = read_at(truth_table, used, n) if kept < n else truth_table
    if kept == 1:
        program = _affine(table)
    else:
        layouts = [_full_layout(table, kept)]
        if wide and kept >= 4:
            layouts.append(_hex_layout(table, kept))
        program = min(layouts, key=len)
    return _with_discards(program, used, n) if kept < n else program


def _taglate_raw(truth_table: str, *, wide: bool = True) -> str:
    """Build a Taglate program computing the given truth table.

    A table that ignores some inputs is emitted as the smaller table over
    the inputs it uses, with the ignored ones read and discarded. Constants
    use one seed character, n reads and a print.  Where shorter, the shared
    route (:mod:`.shared`) replaces the lookup; ties keep the lookup.
    ``wide=False`` keeps the four-row leaves, whose seed a bootstrap can
    build: URL characters only count down to it.
    """
    n = _validate_truth_table(truth_table)

    if (bit := constant_output(truth_table)) is not None:
        return bit + "\n" + "h" * n + "i"
    lookup = _lookup(truth_table, n, wide=wide)
    shared = shared_taglate(truth_table, len(lookup))
    return shared if shared is not None and len(shared) < len(lookup) else lookup


def _seed_commands(seed: str) -> str:
    """Build a generator seed from the empty queue with bounded ASCII passes."""
    targets = list(map(ord, seed))
    subtract = len(targets) == 3 and targets[1] == 65535
    if subtract:
        targets[1:2] = [0, 1]
    count = len(targets)
    prefixes: list[str] = []
    suffixes: list[str] = []

    prefix, suffix = _PREFIX, _SUFFIX
    enough = 0
    while enough < count:
        prefixes.append(prefix)
        suffixes.append(suffix)
        enough += sum(ord(c) >= 49 for c in prefix + suffix)
        prefix, suffix = percent_encode(prefix), percent_encode(suffix)
    # Encoding distributes over concatenation; nested URLs are these layers.
    values = list(map(ord, "".join(prefixes + suffixes[::-1])))
    parts: list[str] = ["t" * len(prefixes)]
    selected: list[int] = []
    for value in values:
        keep = value >= 49 and len(selected) < count
        parts.append("e" if keep else "f")
        if keep:
            selected.append(value)
    # Each j/e rotates once, so a complete pass restores FIFO order.
    # URL output is ASCII: at most 126 passes reach generator constants.
    for _ in range(
        max(v - target for v, target in zip(selected, targets, strict=True))
    ):
        for index, target in enumerate(targets):
            decrement = selected[index] > target
            parts.append("j" if decrement else "e")
            selected[index] -= decrement
    if subtract:
        parts.append("ebe")  # [48, 0, 1, base] -> [48, 65535, base].
    return "".join(parts)


def _bootstrapped(program: str) -> str:
    """Return ``program`` with its literal seed rebuilt from the empty queue."""
    seed, _, commands = program.partition("\n")
    return "\n" + _seed_commands(seed) + commands


def taglate(truth_table: str, width: int | None = None) -> str:
    """Return Taglate code; narrow seeds bootstrap an empty queue."""
    program = _taglate_raw(truth_table)
    if width is None:
        return program
    if len(program.partition("\n")[0]) > width:
        program = _bootstrapped(_taglate_raw(truth_table, wide=False))
    return wrap_program(program, "taglate", width)


def _wide_seed(seed: str) -> bool:
    """Whether ``seed`` holds hex leaves, which no bootstrap or fold can build."""
    return any(ord(c) >= _ASTRAL for c in seed)


def balance_taglate(default: str, table: str) -> str:
    """Compare literal and bootstrapped folds of one queue construction.

    A sixteen-row seed cannot wrap or bootstrap (URL characters only count
    down to a seed), so balance folds the nibble construction instead.
    """
    if _wide_seed(default.partition("\n")[0]):
        default = _taglate_raw(table, wide=False)
    seed, _, commands = default.partition("\n")
    candidates = [default]
    regimes = [
        (default, len(seed), max(len(seed), len(commands))),
        (_bootstrapped(default), 1, len(seed) - 1),
    ]
    for program, lower, upper in regimes:
        length = len(program.partition("\n")[2])
        # The seed adds one row: W=w, H=1+ceil(length/w); the floor of
        # w*w-A*w=A*length (A=CELL_ASPECT).  Its upper neighbour as a second
        # candidate saved under 1% (seed 4242, n=1..10).
        crossing = (CELL_ASPECT + isqrt(CELL_ASPECT**2 + 4 * CELL_ASPECT * length)) // 2
        candidates.append(
            wrap_program(program, "taglate", min(upper, max(lower, crossing)))
        )
    return min(candidates, key=balance_score)


def taglate_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return taglate(request.table, request.width)


def taglate_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return balance_taglate(request.text_source(), request.table)
