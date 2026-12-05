"""Reduce a truth table by trimming a deque from either end.

Each nybble holds four consecutive table bits. The high selectors keep
one half of the deque at a time until one nybble remains. The last two
essential bits select its answer by shifting twice or once on zero.
Affine tables XOR selected inputs into X.  A table with a constant subtree
branches on its leading inputs instead, when shorter: a constant subtree
reads the rest and prints its bit, any other runs the plain program over
the rest in brackets.

Size:
    O(T) characters, n=4 parity: 32 chars, n=8 and: 311 chars.
    At n=16 a zero half takes 24,889 chars against 49,405 random.
"""

from functools import cache

from esolangs.generation.algebraic import affine_form
from esolangs.generation.helpers import constant_span_test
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
        whole = span // 4 + 10 * (arity - depth) + 17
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

    packed = "".join(
        f"{int(reduced[start : start + 4], 2):X}" for start in range(0, len(reduced), 4)
    )
    first_shift = essential[-2]
    wanted = set(essential)
    remaining = len(packed)
    parts = []
    for position in range(arity):
        if position == first_shift:
            # A four-row projection fits directly in the zeroed register.
            parts.append(f"+Y{packed}" if len(packed) == 1 else ">Y")
        parts.append("?X?X")
        if position not in wanted:
            continue
        join = f"{2 * position + 1:X}"
        if position >= first_shift:
            parts.append(f"~X{join}")
            if position == first_shift:
                # Either outcome of the first shift reaches the second.
                next_shift = f"{2 * arity:X}"
                parts.append(f"~Y{next_shift}:{next_shift}")
            parts.append(f"~Y{join}:{join}")
            continue

        half = remaining // 2
        if remaining == len(packed):
            zero, one = "*" + packed[:half], "*" + packed[half:]
        else:
            zero, one = ">X" * half, "<X" * half
        odd = f"{2 * position:X}"
        parts.append(f"~X{odd}{zero}#{join}:{odd}{one}:{join}")
        remaining = half
    # NAND with 1 followed by inversion isolates the low bit.
    return "".join(parts) + "&Y1^YF!3Y@"
