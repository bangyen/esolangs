"""CreativeScript v2 Boolean program generator: shift the table by the row.

Straight-line code, no jump.  ``set! N`` holds the table, read at its
essential inputs, as one integer with bit ``r`` the answer for row ``r``.
Each essential input ``x``, most significant first, squares a divisor ``p``
and multiplies it by ``1 + x``, so ``p`` ends as ``2**row`` by Horner's rule;
``N // p mod 2`` is the answer.  An ignored input is read and overwritten.

Where a weighted count of the set inputs decides the answer, ``p`` ends as
``2**count`` under a shorter ``N`` instead (:func:`_counted`).

Size:
    Theta(T) text for the literal plus 3 lines an essential input past the
    first; n=4 parity: 171 chars, n=10 parity: 352 chars.  Commands: 4n+4.
    Constants use 6n+6 chars, n+1 commands and 1+bl(n+1)+bl(2n-1) written bits.
"""

from math import isqrt

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookups,
    essential_inputs,
    input_weights,
    read_at,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import align_fields, balance_score
from esolangs.runtime._program import Program
from esolangs.runtime.memory import format_integer


def _program(table: str, constants: list[str], reads: list[str]) -> str:
    """Return the program answering bit ``log2 p`` of ``table`` after the reads."""
    literal = f"set! N {format_integer(int(table[::-1], 2))}"
    head = [literal, "set! one 1", "set! two 2", *constants]
    return "\n".join([*head, *reads, "div! N p N", "mod! N two N", "out! N"])


def creativescript_v2(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the n input integers."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    table = read_at(truth_table, essential, n)
    if not essential:
        return "\n".join([*(["in! z"] * n), f"say! {table}"])
    reads = []
    for k in range(n):
        if k == essential[0]:
            reads += ["in! p", "add! p one p"]
        elif k in essential:
            reads += ["in! t", "add! t one t", "mul! p p p", "mul! p t p"]
        else:
            reads.append("in! t")
    sums = counted_lookups(input_weights(truth_table, n, essential=essential))
    return min([_program(table, [], reads), *map(_counted, sums)], key=len)


def _counted(lookup: WeightedLookup) -> str:
    """Return the program answering at the set inputs' summed weights.

    An input of weight ``w`` multiplies ``p`` by ``1 + (2**w - 1) x``, so ``p``
    is two to the sum (first half's count above the second's at n=12: 1,763 ->
    508 chars, 2026-12-26).
    """
    constants = [
        f"set! c{weight} {format_integer((1 << weight) - 1)}"
        for weight in sorted(set(lookup.weights))
        if weight > 1
    ]
    reads: list[str] = []
    register = "p"
    for weight in lookup.weights:
        reads.append(f"in! {register}")
        if not weight:
            continue
        if weight > 1:
            reads.append(f"mul! {register} c{weight} {register}")
        reads.append(f"add! {register} one {register}")
        if register == "t":
            reads.append("mul! p t p")
        register = "t"
    return _program(lookup.table, constants, reads)


def _split_literals(text: str, digits: int) -> str:
    """Build each ``set!`` literal over ``digits`` digits from pieces that long.

    A command cannot break over lines, so a wide integer is read by Horner's
    rule in base ``10**digits``: three lines a piece, over fresh names.
    """
    lines: list[str] = []
    scaled = False
    for line in text.split("\n"):
        command, _, rest = line.partition(" ")
        name, _, literal = rest.partition(" ")
        if command != "set!" or len(literal) <= digits:
            lines.append(line)
            continue
        if not scaled:
            lines.append(f"set! base 1{'0' * digits}")
            scaled = True
        first = len(literal) % digits or digits
        lines.append(f"set! {name} {literal[:first]}")
        for at in range(first, len(literal), digits):
            piece = literal[at : at + digits].lstrip("0")
            lines += [
                f"mul! {name} base {name}",
                f"set! piece {piece or '0'}",
                f"add! {name} piece {name}",
            ]
    return "\n".join(lines)


def _balanced(text: str) -> str:
    """Return the squarest aligned layout, its wide literals split if that helps."""
    whole = align_fields(text, 1)
    lines = text.split("\n")
    size = sum(len(line) for line in lines if line.startswith("set! "))
    # A piece of c digits costs three rows: c = A * (rows + 3 * size / c).
    rows = CELL_ASPECT * len(lines)
    root = (rows + isqrt(rows * rows + 12 * CELL_ASPECT * size)) // 2
    if max(map(len, lines)) <= root:
        return whole
    pieces = (
        align_fields(_split_literals(text, digits), 1)
        for digits in range(max(1, root - 16), root + 1)
    )
    return min(whole, *pieces, key=balance_score)


def creativescript_v2_request(request: GenerationRequest) -> Program:
    """Emit source; balanced output splits wide literals and aligns arguments."""
    text = creativescript_v2(request.table)
    return _balanced(text) if request.balance else text
