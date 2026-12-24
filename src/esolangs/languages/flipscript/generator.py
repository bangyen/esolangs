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

A table few states answer also races a walk: one line an input looks the
next state up in a table of numbers (:func:`_walk`): n=12 two adjacent ones
428 chars against 754.

Size:
    O(T) characters for the diagram, direct banks (from n=5) or the Gray
    scan; n=5 random tables pack to at most 296 chars.
    n=4 parity: 137 chars, n=10 random 1847: 1,176 chars

Decisions:
    The screening probe's tree (zero child down, one child up through a
    flip) cannot share a subtree: its two entry directions fix one parent
    side.  Downward computed jumps let any parent reach a shared node.
"""

from collections.abc import Iterator, Sequence
from itertools import islice, pairwise

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.machine import Machine, machine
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


_READ = "num X = input"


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
    lines = ["start(0)"]
    rank = 0
    for position in range(n):
        if rank == r or position != kept[rank]:
            lines.append("num X=input")
            continue
        if rank < r - 4:
            name = "H" if rank < high else "Y"
            if rank in (0, high):
                lines.append(f"num {name}=input")
            else:
                lines.extend(("num X=input", f"num {name}={name}*2+X"))
        else:
            if rank == r - 4:
                lines.append("num D=1")
            lines.extend(("num X=input", "num X=X+1", "num D=D*D*X"))
        rank += 1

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


def _divided(lookup: SignedSum) -> str:
    """Divide the answers by two to the sum, which starts at ``-low``."""
    weights, low, counts = lookup
    start = 1 << -low
    lines = ["start(0)"]
    first = True
    for weight in weights:
        if not weight:
            lines.append("num X=input")
            continue
        # A set input multiplies D by 2**weight: exact in binary below 1 too.
        gain = abs(2.0**weight - 1) * (start if first else 1)
        scale = "" if gain == 1 else "/2" if gain == 0.5 else f"*{gain:.17g}"
        # Arithmetic runs left to right and has no negative literal.
        sign = "0-" if weight < 0 else ""
        if first:
            lines += ["num D=input", f"num D={sign}D{scale}+{start}"]
            first = False
        else:
            lines += ["num X=input", f"num D={sign}D*X{scale}+D"]
    lines += [f"num W={int(counts[::-1], 2)}/D", "num X=W%1", "output(W-X%2)"]
    return "\n".join(lines)


def _walk(found: Machine, n: int) -> str:
    """Keep twice the state in ``S``; ``T(S+X)`` is the next, ``A(S)`` its answer."""
    lines = ["start(0)"]
    for bit, moves in enumerate(found.moves):
        lines += [
            f"num T({2 * state + bit})={2 * to}"
            for state, to in enumerate(moves)
            if to is not None
        ]
    lines += [
        f"num A({2 * state})={int(answer)}"
        for state, answer in enumerate(found.answers)
        if answer is not None
    ]
    lines.append(f"num S={2 * found.start}")
    lines += ["num X=input", "num S=T(S+X)"] * n
    lines.append("output(A(S))")
    return "\n".join(lines)


def flipscript(truth_table: str) -> str:
    """Build a program consuming every input line and printing the selected bit."""
    n = _validate_truth_table(truth_table)
    stored = min((_stored(truth_table, n), *_split(truth_table, n)), key=len)
    found = machine(truth_table)
    others = (_counted(truth_table, n), None if found is None else _walk(found, n))
    return min((stored, *filter(None, others)), key=len)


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
