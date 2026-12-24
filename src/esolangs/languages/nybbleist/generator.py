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
before ``!31@`` and the rest before ``!30@``.  Inputs the table cannot tell
apart otherwise add a weight a class, wherever some choice of them leaves
each sum mod 16 one answer ([ablations.class_weights]).  So do signed weights,
taken mod 16.  Where the leading inputs leave only two tables, a bracketed
lookup finds which, for a second to read first.
A rest that splits again takes another.

State walk (:mod:`.walk`).  A table that a machine of at most 127 states
answers races a block a state, a token an input in the deque
([ablations.state_machine]).  Two numbers' bits are also walked in step:
``a < b`` on six bits each takes 99 chars against 1,106.

Size:
    O(T) characters, n=4 parity: 32 chars, n=8 and: 46 chars,
    n=10 random 1847: 454 chars.
"""

from collections.abc import Iterator, Sequence
from functools import cache, partial
from itertools import count, islice, product
from operator import mul

from esolangs.generation.algebraic import affine_form
from esolangs.generation.helpers import constant_span_test
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.nybbleist.walk import paired, walked
from esolangs.runtime._program import Program


def nybbleist_request(request: GenerationRequest) -> Program:
    """Emit the shorter of the plain program and its constant-subtree split."""
    table = request.table
    forms = [_program(table), _folded(table)]
    n = len(table).bit_length() - 1
    forms += [_split(tables) for tables in split_chains(table, n)]
    return min(filter(None, forms), key=len)


def _split(tables: Sequence[str]) -> str | None:
    """Let each table's lookup, in brackets, stand for the next one's first read.

    It leaves the answer in Y, which the next reads its first input into or
    adds from there to a cleared X
    (:func:`~esolangs.generation.projection.split_chains`).
    """
    first = ""
    for table in tables[:-1]:
        m = len(table).bit_length() - 1
        used = essential_inputs(table, m)
        if first and len(used) == 2:
            return None  # Such a lookup keeps its table in Y.
        found = _lookup(read_at(table, used, m), used, m).removesuffix(_PRINT)
        if first:
            found = first + _given(found)
        first = f"[{found}]"
    rest = tables[-1]
    n = len(rest).bit_length() - 1
    kept = essential_inputs(rest, n)
    forms = [_counted(sums, weights) for weights, sums in _sums(rest, n)]
    if len(kept) > 2:
        forms.append(_lookup(read_at(rest, kept, n), kept, n))
    return min((first + _given(form) for form in forms), key=len, default=None)


def _given(form: str) -> str:
    """Take the first input from Y instead of reading it."""
    if form.startswith("?Y?Y"):
        return "^XX" + form[4:]
    return form.replace("?X?X", "^XX+XY", 1)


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
    counts = [_counted(sums, weights) for weights, sums in _sums(table, arity)]
    walk = walked(reduced, essential, arity)
    forms = [lookup, *counts, *([walk] if walk else []), *paired(table, arity)]
    return min(forms, key=len)


def _sums(table: str, arity: int) -> list[tuple[list[int], dict[int, str]]]:
    """Return the weights whose sum mod 16 fixes the answer, and the answers."""
    weighted = input_weights(table, arity)
    # A lone essential input is its own count.
    lone = sum(map(bool, weighted.weights)) == 1
    classed = weighted if lone else counted_lookup(weighted)
    indexes = [*_residues(classed)] if classed is not None else []
    indexes += filter(None, map(_wrapped, signed_lookups(weighted)))
    return [(weights, sums) for weights, sums in indexes if len(sums) > 1]


def _residues(classed: WeightedLookup) -> Iterator[tuple[list[int], dict[int, str]]]:
    """Yield weights a class whose sum mod 16 fixes the answer, and its answers.

    X counts mod 16, so sums 16 apart must agree.  The first class adds 1,
    1 and -1 being mirror images; at most two more try every weight.
    """
    spans = sorted({*classed.weights} - {0})
    if len(spans) > 3:
        return
    ends = [*spans[1:], len(classed.table)]
    sizes = [end // span for span, end in zip(spans, ends, strict=True)]
    for rest in product(range(1, 16), repeat=len(spans) - 1):
        steps = (1, *rest)
        sums: dict[int, str] = {}
        for index, answer in enumerate(classed.table):
            digits = (
                index // span % size for span, size in zip(spans, sizes, strict=True)
            )
            total = sum(map(mul, digits, steps)) % 16
            if sums.setdefault(total, answer) != answer:
                break
        else:
            weight = dict(zip(spans, steps, strict=True))
            yield [weight.get(old, 0) for old in classed.weights], sums


def _wrapped(signed: WeightedLookup) -> tuple[list[int], dict[int, str]] | None:
    """Return the weights and answers mod 16, or None where sums 16 apart differ."""
    low = sum(weight for weight in signed.weights if weight < 0)
    sums: dict[int, str] = {}
    for total, answer in enumerate(signed.table, start=low):
        if sums.setdefault(total % 16, answer) != answer:
            return None
    return [weight % 16 for weight in signed.weights], sums


def _add(weight: int) -> str:
    """Add Y to X ``weight`` times: a copy a set bit, Y doubled between."""
    places = f"{weight:b}"[::-1]
    return "+YY".join("+XY" * (bit == "1") for bit in places)


def _counted(answers: dict[int, str], weights: Sequence[int]) -> str:
    """Return the program jumping to the label of the inputs' weighted sum.

    Threshold 3 at n=12: 1,345 -> 117 chars.
    """
    # A first weight of 1 is X itself.
    first = next(k for k, weight in enumerate(weights) if weight)
    reads = "".join(
        "?X?X"
        if weight == 1 and k == first
        else "?Y?Y" + (_add(weight) if weight else "")
        for k, weight in enumerate(weights)
    )
    labels = {
        bit: "".join(f":{k:X}" for k in sorted(answers) if answers[k] == bit)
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
    return "".join(parts) + "&Y1^YF" + _PRINT


#: Print the answer in Y and halt.
_PRINT = "!3Y@"
