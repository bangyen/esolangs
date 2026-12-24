"""Flipscript Boolean program generator: a shared decision diagram or a packed lookup.

Each distinct subtable (the quasi-reduced diagram, ``subtree_ids``) is one
node of two lines, ``num X = input`` then ``jump X*A+B``: the input bit
picks the jump length, landing on the zero or one child's first line.
Nodes are laid out root first, a level at a time, so every child lies below
its parent and every jump runs down.  A constant answer is a run of
``num X = input`` lines ending in its ``output``: a constant child lands as
many lines into the run as inputs remain, so every input is read once.

Packed lookups select a bank of 512 answers and extract one bit from a
48-bit numeric word. Beyond the direct jump range, the Gray scan tracks
exact Boolean match flags and finds the answer in a forward pass.

Where the leading inputs leave only two tables, a diagram over them sets ``Y``
to which and drops into a diagram over the later inputs that reads ``Y`` last,
so it holds one table's nodes, not that table's and its negation's
(:func:`_split`): n=12 random xor halves 1,510 chars against 1,972.

A table symmetric in its essential inputs multiplies ``D`` by ``X+1`` an
input, so ``D`` is two to the count, and divides the answers by count
(:func:`_counted`).

A table few states answer also races a walk (:func:`_walks`): the next state
is looked up in a table of numbers, the inputs in any named order (two 6-bit
numbers sharing a bit: 2,176 -> 275 chars).

Lines repeated an input run in a loop between two flips, counted by the lower
one's ``decay`` (:func:`_rolled`): parity is 122 chars at n=4, 125 at n=12.

Size:
    O(T) characters for the diagram, direct banks (from n=5) or the Gray
    scan; n=5 random tables pack to at most 296 chars.
    n=4 parity: 122 chars, n=10 random 1847: 1,084 chars

Decisions:
    The screening probe's tree (zero child down, one child up through a
    flip) cannot share a subtree: its two entry directions fix one parent
    side.  Downward computed jumps let any parent reach a shared node.
"""

from collections import Counter
from collections.abc import Iterator, Sequence
from itertools import count, islice, pairwise

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.machine import Machine, machines
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

from ._gray import gray_lookup


def _jump(zero: int, one: int) -> str:
    """Return ``jump`` landing ``zero`` lines on for X=0 and ``one`` for X=1."""
    if one > zero:
        return f"jump X*{one - zero}+{zero}"
    return f"jump 0-{zero - one}*X+{zero}"


_EXACT_LINES = 1 << 53


_READ = "num X=input"

# The last flip is met once a pass, and a line met on the way back is guarded.
_TOP = "up flip(0<1)"


def _bottom(times: int) -> str:
    """Return the line under ``_TOP`` that turns back all but the last pass."""
    return f"down decay({times - 1}) flip(0<1)"


def _rolled(lines: list[str]) -> list[str]:
    """Return straight-line code with repeated runs looped where that is shorter.

    A loop is about 40 characters and 5 a line, however many times it runs.
    """
    out: list[str] = []
    at = 0
    while at < len(lines):
        best, saved, end = [lines[at]], 0, at + 1
        for period in range(1, 4):
            body = lines[at : at + period]
            times = 1
            while lines[at + times * period : at + (times + 1) * period] == body:
                times += 1
            if times == 1:
                continue
            loop = [_TOP, *(f"down {line}" for line in body), _bottom(times)]
            gain = times * _length(body) - _length(loop)
            if gain > saved:
                best, saved, end = loop, gain, at + times * period
        out += best
        at = end
    return out


def _length(lines: list[str]) -> int:
    return sum(len(line) + 1 for line in lines)


def _diagram(truth_table: str, n: int) -> str | None:
    """Emit shared nodes in first-encounter order at each input."""
    ends = {0: ['output("0")'], 1: ['output("1")']}
    nodes = _nodes(truth_table, [_READ] * n, ends, after={0: ["stop"]})
    return None if nodes is None else "\n".join(["start(0)", *nodes])


def _nodes(
    truth_table: str,
    reads: list[str],
    ends: dict[int, list[str]],
    after: dict[int, list[str]],
) -> list[str] | None:
    """Lay the diagram out, a node of depth ``d`` reading ``reads[d]``.

    A constant answer is a run of the input reads it skips, then ``ends``,
    then ``after`` where the other answer's run follows.
    """
    n = len(reads)
    ids = subtree_ids(truth_table)
    # Diagram nodes in layout order: their depth and children.
    nodes: list[tuple[int, int, int]] = []
    entry: dict[int, int] = {}
    left = [reads[depth:].count(_READ) for depth in range(n + 1)]
    # Reads each constant answer's run must still supply, at most.
    owed = {key: left[0] for key in ids[0] if key < 2}
    for depth in range(n):
        below = ids[depth + 1]
        for block, key in enumerate(ids[depth]):
            if key >= 2 and key not in entry:
                entry[key] = 1 + 2 * len(nodes)
                zero, one = below[2 * block], below[2 * block + 1]
                nodes.append((depth, zero, one))
                for child in (zero, one):
                    if child < 2:
                        owed[child] = max(owed.get(child, 0), left[depth + 1])
    run = {}  # constant -> its run's first line
    line = 1 + 2 * len(nodes)
    for key in sorted(owed):
        run[key] = line
        line += owed[key] + len(ends[key]) + len(after.get(key, ())) * (1 - key in owed)

    if nodes and line > _EXACT_LINES:
        return None

    def land(child: int, depth: int) -> int:
        if child >= 2:
            return entry[child]
        return run[child] + owed[child] - left[depth + 1]

    lines = []
    for ind, (depth, zero, one) in enumerate(nodes):
        at = 2 + 2 * ind
        jump = _jump(land(zero, depth) - at, land(one, depth) - at)
        lines += [reads[depth], jump]
    for key in sorted(owed):
        lines += [_READ] * owed[key] + ends[key]
        if 1 - key in owed:
            lines += after.get(key, [])
    return lines


def _split(truth_table: str, n: int) -> Iterator[str]:
    """Yield the programs finding one half's bit, then reading it last."""
    for m, bits, joined in split_tables(truth_table, n):
        half = len(joined) // 2
        # The bit becomes the second table's lowest input.
        later = "".join(map("".join, zip(joined[:half], joined[half:], strict=True)))
        found = {0: ["num Y=0"], 1: ["num Y=1"]}
        # The 0 run jumps the 1 run, ``m`` reads at most and its own line.
        skip = _nodes(bits, [_READ] * m, found, {})
        assert skip is not None
        ones = len(skip) - 1 - skip.index("num Y=0")
        first = _nodes(bits, [_READ] * m, found, {0: [f"jump {ones + 1}"]})
        second = _nodes(
            later,
            [_READ] * (n - m) + ["num X=Y"],
            {0: ['output("0")'], 1: ['output("1")']},
            {0: ["stop"]},
        )
        assert first is not None
        assert second is not None
        yield "\n".join(["start(0)", *first, *second])


# H, J, Y, R, D, P, W and X already have roles in the decoder.
_FLAGS = "ABCEFGIKLM"
_BANK_BITS = 9
_MAX_HIGH_BITS = 53


def _word_line(bank: str) -> str:
    """Telescope adjacent word differences after the selected word index."""
    words = [int(bank[i : i + 48][::-1], 2) for i in range(0, len(bank), 48)]
    terms = []
    for name, (left, right) in zip(_FLAGS, pairwise(words), strict=False):
        difference = left - right
        if difference:
            terms.append(f"{difference:+d}*{name}")
    if words[-1] or not terms:
        terms.append(f"+{words[-1]}")
    expr = "".join(terms).removeprefix("+")
    return "num W=" + ("0" if expr.startswith("-") else "") + expr


def _setup(n: int, kept: Sequence[int]) -> list[str]:
    """Read every physical bit, then decode one bank using exact binary64 integers."""
    r = len(kept)
    g = min(r, _BANK_BITS)
    high = r - g
    names = "H" * high + "Y" * (g - 4) + "D" * 4
    # Each name's inputs, an ignored one after the last name read before it.
    parts: dict[str, list[str]] = {name: [] for name in names}
    name = names[0]
    for position in range(n):
        if position not in kept:
            parts[name].append(_READ)
            continue
        name, names = names[0], names[1:]
        step = "num D=D*X+D*D" if name == "D" else f"num {name}={name}*2+X"
        parts[name] += [_READ, step]
    lines = ["start(0)"]
    for name, steps in parts.items():
        lines += _started(name, steps)
    lines.extend(
        (
            "num R=Y%3",
            "num Y=Y-R/3",
            "num P(0)=1",
            "num P(1)=65536",
            "num P(2)=4294967296",
            "num D=D*P(R)",
        )
    )
    bank_size = 1 << g
    flags = _FLAGS[: (bank_size - 1) // 48]
    modulus = 1 << len(flags).bit_length()
    for i, name in enumerate(flags):
        lines.extend(
            (
                f"num {name}=Y+{modulus - 1 - i}",
                f"num X={name}%{modulus}",
                f"num {name}=X-{name}/{modulus}+1",
            )
        )
    if high:
        # Empty lines make both distances even, exact even when H+1 = 2**53.
        lines.append(f"num J={1 << high}-H*2")
    return lines


def _started(name: str, steps: list[str]) -> list[str]:
    """Return the shorter of the steps from a set ``name`` and from its first read."""
    whole = [f"num {name}={int(name == 'D')}", *_rolled(steps)]
    if name == "D":
        return whole
    at = steps.index(f"num {name}={name}*2+X")
    first = [*steps[: at - 1], f"num {name}=input", *steps[at + 1 :]]
    return min(whole, _rolled(first), key=_length)


def _banks(table: str, g: int, high: int) -> Iterator[str]:
    """Lay out the word lines between the entry and return jumps."""
    bank_size = 1 << g
    if high:
        yield "jump H+1*2"
        yield ""
    for offset in range(0, len(table), bank_size):
        yield _word_line(table[offset : offset + bank_size])
        if high:
            yield "jump J"
    if high:
        yield ""


def _packed(table: str, n: int, kept: list[int]) -> str:
    g = min(len(kept), _BANK_BITS)
    lines = _setup(n, kept)
    lines.extend(_banks(table, g, len(kept) - g))
    lines.extend(("num W=W/D", "num X=W%1", "output(W-X%2)"))
    return "\n".join(lines)


def _counted(truth_table: str, n: int) -> str | None:
    """Return the program dividing the answers by count by two to the count.

    Math runs left to right, so ``D*X+D`` is ``D(X+1)``.  The answers are one
    exact integer up to 53 of them (middle band at n=12: 1,596 -> 330
    chars).  Inputs that interchange only within classes share a weight w
    (:func:`counted_lookup`) and multiply by ``1 + (2**w - 1) X``.
    """
    kept = essential_inputs(truth_table, n)
    if not kept:
        return None
    ones = tuple(int(position in kept) for position in range(n))
    counts = symmetric_outputs(read_at(truth_table, kept, n), len(kept))
    summed = (
        signed_sums(input_weights(truth_table, n, essential=kept))
        if counts is None
        else [SignedSum(ones, 0, counts)]
    )
    programs = [_divided(lookup) for lookup in summed if len(lookup.outputs) <= 53]
    return min(programs, key=len, default=None)


def _scale(gain: float) -> str:
    """Return the text multiplying by ``gain``."""
    return "" if gain == 1 else "/2" if gain == 0.5 else f"*{gain:.17g}"


def _divided(lookup: SignedSum) -> str:
    """Divide the answers by two to the sum, which starts at ``-low``."""
    weights, low, counts = lookup
    start = 1 << -low
    steps = []
    # The first weighed input may be read into D itself.
    first: list[str] = []
    skipped = 0
    for weight in weights:
        steps.append(_READ)
        if not weight:
            continue
        # A set input multiplies D by 2**weight: exact in binary below 1 too.
        gain = abs(2.0**weight - 1)
        sign = "0-" if weight < 0 else ""
        if not first:
            scale = _scale(gain * start)
            first = [*steps[:-1], "num D=input", f"num D={sign}D{scale}+{start}"]
            skipped = len(steps) + 1
        steps.append(f"num D={sign}D*X{_scale(gain)}+D")
    whole = [f"num D={start}", *_rolled(steps)]
    # Arithmetic runs left to right and has no negative literal.
    inline = [*_rolled(first), *_rolled(steps[skipped:])]
    lines = ["start(0)", *min(whole, inline, key=_length)]
    lines += [f"num W={int(counts[::-1], 2)}/D", "num X=W%1", "output(W-X%2)"]
    return "\n".join(lines)


def _walks(truth_table: str, n: int) -> Iterator[str]:
    """Yield walks over the inputs in each named order, a state in ``S``.

    An order but the given one reads every input first, input ``p`` into
    ``B(2p)``: ``I`` is met twice a pass, down and up.  Halves in step take
    a move for each bit or for each pair.
    """
    given = list(range(n))
    for order, found in machines(truth_table, n):
        if order == given:
            yield from _tabled(found, _rolled([_READ, "num S=T(S+X)"] * n))
            continue
        paired = order != given[::-1]
        width = 1 + paired
        if n % width or n <= 2 * width:
            continue
        slots = [_slot(order[i], order[i + width] - order[i], n) for i in range(width)]
        ends = ["num I=I+1", _bottom(n // width)]
        reads = ["num I=0", _TOP, "down num B(I)=input", "num I=I+1", _bottom(n)]
        steps = [f"down num S=T(S+{slot})" for slot in slots]
        yield from _tabled(found, [*reads, _TOP, *steps, *ends])
        if paired:
            step = f"down num S=T({slots[0]}*2+{slots[1]}+S)"
            yield from _tabled(_pairs(found), [*reads, _TOP, step, *ends])


def _slot(first: int, step: int, n: int) -> str:
    """Return ``B`` at input ``first + step k`` where ``I`` is ``2n - 1 + 2k``."""
    if step < 0:
        return f"B({2 * (first + n) - 1}-I)"
    return f"B(I-{2 * (n - first) - 1})"


def _pairs(found: Machine) -> Machine:
    """Return ``found`` taking two inputs a move, ``moves[2 * a + b]``."""
    moves = tuple(
        tuple(None if mid is None else second[mid] for mid in first)
        for first in found.moves
        for second in found.moves
    )
    # The list grows as it is read.
    kept = [found.start]
    for state in kept:
        kept += {to for half in moves if (to := half[state]) is not None} - {*kept}
    return Machine(
        tuple(
            tuple(None if (to := half[at]) is None else kept.index(to) for at in kept)
            for half in moves
        ),
        tuple(found.answers[at] for at in kept),
        0,
    )


def _tabled(found: Machine, steps: list[str]) -> Iterator[str]:
    """Yield the walk with its answers in ``A``, and with them in the states.

    ``T(S+X)`` is the next state, so states stand a move's inputs apart.  The
    second numbers a state odd where it answers 1, the most used least.
    """
    apart = len(found.moves)
    uses = Counter(to for half in found.moves for to in half if to is not None)
    used = sorted(range(len(found.answers)), key=lambda state: -uses[state])
    pools = {bit: count(bit, 2) for bit in (0, 1)}
    odd = {state: next(pools[bool(found.answers[state])]) for state in used}
    plain = {state: at for at, state in enumerate(used)}
    answers = [
        f"num A({apart * plain[state]})={int(answer)}"
        for state, answer in enumerate(found.answers)
        if answer is not None
    ]
    for code, stored, last in (
        (plain, answers, "A(S)"),
        (odd, [], f"S%{2 * apart}/{apart}"),
    ):
        moves = [
            f"num T({apart * code[state] + bit})={apart * code[to]}"
            for bit, half in enumerate(found.moves)
            for state, to in enumerate(half)
            if to is not None
        ]
        start = f"num S={apart * code[found.start]}"
        yield "\n".join(["start(0)", *moves, *stored, start, *steps, f"output({last})"])


def flipscript(truth_table: str) -> str:
    """Build a program consuming every input line and printing the selected bit."""
    n = _validate_truth_table(truth_table)
    stored = min((_stored(truth_table, n), *_split(truth_table, n)), key=len)
    counted = _counted(truth_table, n)
    others = [] if counted is None else [counted]
    return min((stored, *others, *_walks(truth_table, n)), key=len)


def _stored(truth_table: str, n: int) -> str:
    """Return the shorter of the diagram and the packed lookup or Gray scan."""
    diagram = _diagram(truth_table, n)
    # The decoder needs four divisor bits and a word-selector bit.
    if n < 5:
        assert diagram is not None
        return diagram
    direct_bits = _BANK_BITS + _MAX_HIGH_BITS
    kept = essential_inputs(truth_table, n)
    if len(kept) > direct_bits:
        # Each scanned row costs at least three lines.
        if diagram is not None and len(diagram) <= 30 * (1 << len(kept)):
            return diagram
        scanned = gray_lookup(read_at(truth_table, kept, n), n, kept)
        return (
            diagram if diagram is not None and len(diagram) <= len(scanned) else scanned
        )
    if len(kept) < 6:
        # Pad to six inputs where there are six; five leave one selector bit.
        extra = (i for i in range(n) if i not in kept)
        kept = sorted([*kept, *islice(extra, 6 - len(kept))])
    packed = _packed(read_at(truth_table, kept, n), n, kept)
    if diagram is not None and len(diagram) <= len(packed):
        return diagram
    return packed


def flipscript_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return flipscript(request.table)
