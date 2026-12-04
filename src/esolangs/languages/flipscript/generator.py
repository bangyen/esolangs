"""Flipscript Boolean program generator: a shared decision diagram or a packed lookup.

Each distinct subtable (the quasi-reduced diagram, ``subtree_ids``) is one
node of two lines, ``num X = input`` then ``jump X*A+B``: the input bit
picks the jump length, landing on the zero or one child's first line.
Nodes are laid out root first, a level at a time, so every child lies below
its parent and every jump runs down.  A constant answer is a run of
``num X = input`` lines ending in its ``output``: a constant child lands as
many lines into the run as inputs remain, so every input is read once.

Packed lookups select a bank of 512 answers and extract one bit from a
48-bit numeric word. The shortest valid layout wins.

Size:
    two lines per diagram node, whose O(T/n) count each carry O(n) digits,
    and at most n reads per answer run: O(T) characters; n=4 parity:
    218 chars, n=10 random 1847: 1,176 chars

Decisions:
    The screening probe's tree (zero child down, one child up through a
    flip) cannot share a subtree: its two entry directions fix one parent
    side.  Downward computed jumps let any parent reach a shared node.
"""

from itertools import islice, pairwise

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def _jump(zero: int, one: int) -> str:
    """Return ``jump`` landing ``zero`` lines on for X=0 and ``one`` for X=1."""
    if one > zero:
        return f"jump X*{one - zero}+{zero}"
    return f"jump 0-{zero - one}*X+{zero}"


def _diagram(truth_table: str, n: int) -> str:
    """Emit shared nodes in first-encounter order at each input."""
    ids = subtree_ids(truth_table)
    # Diagram nodes in layout order: their depth and children; line 0 is start.
    nodes: list[tuple[int, int, int]] = []
    entry: dict[int, int] = {}
    # Reads each constant answer's run must still supply, at most.
    owed = {key: n for key in ids[0] if key < 2}
    for depth in range(n):
        below = ids[depth + 1]
        for block, key in enumerate(ids[depth]):
            if key >= 2 and key not in entry:
                entry[key] = 1 + 2 * len(nodes)
                zero, one = below[2 * block], below[2 * block + 1]
                nodes.append((depth, zero, one))
                for child in (zero, one):
                    if child < 2:
                        owed[child] = max(owed.get(child, 0), n - depth - 1)
    run = {}  # constant -> its run's first line
    line = 1 + 2 * len(nodes)
    for key in sorted(owed):
        run[key] = line
        line += owed[key] + 1 + (key == 0 and 1 in owed)

    def land(child: int, depth: int) -> int:
        if child >= 2:
            return entry[child]
        return run[child] + owed[child] - (n - depth - 1)

    lines = ["start(0)"]
    for ind, (depth, zero, one) in enumerate(nodes):
        at = 2 + 2 * ind
        jump = _jump(land(zero, depth) - at, land(one, depth) - at)
        lines += ["num X = input", jump]
    for key in sorted(owed):
        lines += ["num X = input"] * owed[key] + [f'output("{key}")']
        if key == 0 and 1 in owed:
            lines.append("stop")
    return "\n".join(lines)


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


def _packed(table: str, n: int, kept: list[int]) -> str:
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
        lines.extend((f"num J={1 << high}-H*2", "jump H+1*2", ""))
    for offset in range(0, len(table), bank_size):
        lines.append(_word_line(table[offset : offset + bank_size]))
        if high:
            lines.append("jump J")
    if high:
        lines.append("")
    lines.extend(("num W=W/D", "num X=W%1", "output(W-X%2)"))
    return "\n".join(lines)


def flipscript(truth_table: str) -> str:
    """Build a program consuming every input line and printing the selected bit."""
    n = _validate_truth_table(truth_table)
    diagram = _diagram(truth_table, n)
    if not 6 <= n <= _BANK_BITS + _MAX_HIGH_BITS:
        return diagram
    kept = essential_inputs(truth_table, n)
    if len(kept) < 6:
        # The decoder uses four divisor bits and at least two word-selector bits.
        extra = (i for i in range(n) if i not in kept)
        kept = sorted([*kept, *islice(extra, 6 - len(kept))])
    packed = _packed(read_at(truth_table, kept, n), n, kept)
    if len(diagram) <= len(packed) and (
        len(diagram) < 2**53 or diagram.count("\n") < 2**53
    ):
        return diagram
    return packed


def flipscript_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return flipscript(request.table)
