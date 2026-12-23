"""Jump into a truth table's pushes, then trim the front of the deque.

Each nybble holds four consecutive table bits.  The first inputs name the
block of pushes to jump to, so the block holding the answer sits at the
front of the deque; each later input drops half of it on a zero.  The last
two essential bits select the answer by shifting twice or once on zero.
Affine tables XOR selected inputs into X.  A table with a constant subtree
branches on its leading inputs instead, when shorter: a constant subtree
reads the rest and prints its bit, any other runs the plain program over
the rest in brackets.  A table symmetric in its essential inputs, the
answer a function of their sum mod 16,
adds them in X and jumps to the count's label: the labels of the ones sit
before ``!31@`` and the rest before ``!30@``.

Size:
    O(T) characters, n=4 parity: 32 chars, n=8 and: 81 chars,
    n=10 random 1847: 454 chars.
"""

from collections.abc import Iterator, Sequence
from functools import cache, partial
from itertools import count, islice

from esolangs.generation.algebraic import affine_form
from esolangs.generation.helpers import constant_span_test
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def nybbleist_request(request: GenerationRequest) -> Program:
    """Emit the shorter of the plain program and its constant-subtree split."""
    shipped = _program(request.table)
    folded = _folded(request.table)
    return folded if folded is not None and len(folded) < len(shipped) else shipped


def _folded(table: str) -> str | None:
    """Branch on the leading inputs down to constant and dense subtrees.

    A split reads its input and jumps on a one past its zero side's code; a
    constant subtree reads the rest into Y and prints its bit from X, which
    every split leaves zero; any other subtree is the plain program over
    the rest, in brackets so its labels stay local.  A node splits where its
    halves' estimates are shorter.  None for a table with no split.
    """
    arity = len(table).bit_length() - 1
    constant = constant_span_test(table)
    labels = iter(range(2 * arity + 1, 1 << 64))

    def tail(depth: int, bit: str) -> str:
        return "?Y?Y" * (arity - depth) + ("^X1" if bit == "1" else "") + "!3X@"

    @cache
    def plan(start: int, depth: int) -> tuple[int, str | None]:
        span = len(table) >> depth
        if constant(start, start + span):
            return 4 * (arity - depth) + 7, None
        whole = lookup_length(arity - depth) + 2 if span >= 4 else 21
        if span <= 4:
            return whole, ""
        low = plan(start, depth + 1)[0]
        high = plan(start + span // 2, depth + 1)[0]
        if low + high + 10 < whole:
            return low + high + 10, "split"
        return whole, ""

    def emit(start: int, depth: int) -> str:
        span = len(table) >> depth
        sub = table[start : start + span]
        _, kind = plan(start, depth)
        if kind is None:
            return tail(depth, sub[0])
        if not kind:
            return f"[{_program(sub)}]"
        label = f"{next(labels):X}"
        return (
            f"?X?X~X{label}"
            + emit(start, depth + 1)
            + f":{label}"
            + emit(start + span // 2, depth + 1)
        )

    if plan(0, 0)[1] != "split":
        return None
    return emit(0, 0)


def _program(table: str) -> str:
    """Emit one forward branch per essential input."""
    arity = len(table).bit_length() - 1
    if (affine := affine_form(table, arity)) is not None:
        reads = ("?Y?Y^XY" if needed else "?Y?Y" for needed in affine.coefficients)
        return "".join(reads) + ("^X1" if affine.bias else "") + "!3X@"

    essential = essential_inputs(table, arity)
    reduced = read_at(table, essential, arity)

    lookup = _lookup(reduced, essential, arity)
    counts = symmetric_outputs(reduced, len(essential))
    # X counts mod 16, so counts 16 apart must agree.
    if counts is None or counts[16:] != counts[:-16]:
        return lookup
    return min(lookup, _counted(counts[:16], essential, arity), key=len)


def _counted(counts: str, essential: Sequence[int], arity: int) -> str:
    """Return the program jumping to the label of the essential inputs' sum.

    Threshold 3 at n=12: 1,345 -> 117 chars.
    """
    reads = "".join(
        "?X?X" if k == essential[0] else "?Y?Y+XY" if k in essential else "?Y?Y"
        for k in range(arity)
    )
    labels = {
        bit: "".join(f":{k:X}" for k, answer in enumerate(counts) if answer == bit)
        for bit in "10"
    }
    return f"{reads}#X{labels['1']}!31@{labels['0']}!30@"


def _names(jump: int) -> Iterator[str]:
    """Yield the labels the table's blocks leave free."""
    return (f"{k:X}" for k in count(1 << jump if 0 < jump <= 4 else 0))


def _length(width: int, jump: int) -> int:
    """Return the characters of a lookup over ``width`` essential inputs."""
    entries, drops = 1 << (width - 2), width - 2 - jump
    sizes = [len(name) for name in islice(_names(jump), drops + 3)]
    digits = 1 + (jump > 4)
    prefix = 6 * (jump - digits) + (7 if jump > 4 else 2) if jump else 0
    blocks = (digits + 2 << jump) if jump else 1 + (width == 2)
    first, join, last = sizes[drops:]
    return (
        4 * width
        + prefix
        + entries
        + blocks
        + 2 * ((1 << drops) - 1)
        + sum(3 + 2 * size for size in sizes[:drops])
        + 2 * (width > 2)
        + 23
        + 3 * first
        + 2 * join
        + 3 * last
    )


def jump_width(width: int) -> int:
    """Return how many inputs pick the block: two registers name 256."""
    return min(range(min(width - 2, 8) + 1), key=partial(_length, width))


def lookup_length(width: int) -> int:
    """Return the characters of the shortest lookup over ``width`` inputs."""
    return _length(width, jump_width(width))


def _lookup(table: str, essential: Sequence[int], arity: int) -> str:
    """Push a suffix of the table's nybbles, then drop the front half per zero.

    The first inputs form a label, so a computed jump enters the pushes at
    their block; later blocks stay behind it.  A block is in reverse order,
    so a one keeps the front half.
    """
    width = len(essential)
    jump = jump_width(width)
    drops = width - 2 - jump
    nybbles = [f"{int(table[i : i + 4], 2):X}" for i in range(0, len(table), 4)]
    size = 1 << drops
    words = [
        "".join(reversed(nybbles[i : i + size])) for i in range(0, len(nybbles), size)
    ]
    # A four-row projection fits directly in the zeroed register.
    load = f"+Y{words[0]}" if len(nybbles) == 1 else f"*{words[0]}"
    if jump:
        digits = 1 + (jump > 4)
        load = ("<X#XY" if jump > 4 else "#Y") + "".join(
            f":{i:0{digits}X}*{word}" for i, word in enumerate(words)
        )
    names = _names(jump)
    first, join, last = islice(_names(jump), drops, drops + 3)
    parts = [] if jump else [load]
    ranks = {position: rank for rank, position in enumerate(essential)}
    for position in range(arity):
        rank = ranks.get(position)
        if rank is not None and rank < jump:
            if rank in (0, jump - 4):
                parts.append("*Y" * (rank > 0) + "?Y?Y")
            else:
                parts.append("?X?X+YY+YX")
            if rank == jump - 1:
                parts.append(load)
            continue
        parts.append("?X?X")
        if rank is None:
            continue
        if rank < width - 2:
            name = next(names)
            parts.append(f"~X{name}{'<X' * (size >> (rank - jump + 1))}:{name}")
        elif rank == width - 2:
            # Either outcome of the first shift reaches the second.
            pop = "<Y" * (width > 2)
            parts.append(f"{pop}~X{first}~Y{join}:{join}~Y{first}:{first}")
        else:
            parts.append(f"~X{last}~Y{last}:{last}")
    # NAND with 1 followed by inversion isolates the low bit.
    return "".join(parts) + "&Y1^YF!3Y@"
