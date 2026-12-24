"""CreativeScript v2 Boolean program generator: shift the table by the row.

Straight-line code, no jump.  ``set! N`` holds the table, read at its
essential inputs, as one integer with bit ``r`` the answer for row ``r``.
Each essential input ``x``, most significant first, squares a divisor ``p``
and multiplies it by ``1 + x``, so ``p`` ends as ``2**row`` by Horner's rule;
``N // p mod 2`` is the answer.  An ignored input is read and overwritten.
A constant run of 64 or more rows is computed, ``2**L`` by squaring, when
that is shorter than its digits.

Complementing a common prefix can move the contrasting rows to the low end
of the packed integer. The shorter program wins.

A table symmetric in its essential inputs does not square ``p``, which
ends as ``2**count`` under an ``N`` of the ``m + 1`` answers by count;
parity adds the inputs and takes the sum mod 2 (:func:`_counted`).  A
table symmetric only within classes of inputs gives each class one digit
of the row (:func:`_classed`).

Size:
    Theta(T) text for the literal plus 3 lines an essential input past the
    first; n=4 parity: 87 chars, n=10 parity: 189 chars; n=16 zero half:
    10,558 chars against 20,422 random.  Commands: 4n+4, plus O(log T) a
    folded run.
    Constants use 6n+6 chars, n+1 commands and 1+bl(n+1)+bl(2n-1) written bits.
"""

from math import isqrt

from esolangs.generation.helpers import _validate_truth_table, constant_spans
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.projection import (
    background_prefixes,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import align_fields, balance_score
from esolangs.runtime._program import Program
from esolangs.runtime.memory import format_integer

#: Shortest constant run computed rather than written: ``2**64`` by
#: squaring costs about 70 characters against 20 digits a 64 rows.
_LEAST_RUN = 64


def _power(length: int) -> list[str]:
    """Lines leaving ``2**length`` in ``t``, squaring a two once a binary digit."""
    lines = ["set! t 2"]
    for digit in f"{length:b}"[1:]:
        lines.append("mul! t t t")
        if digit == "1":
            lines.append("mul! t two t")
    return lines


def _folded_literal(bits: str) -> list[str] | None:
    """Lines setting ``N`` to the table integer, constant runs computed.

    Rows run from the top by Horner's rule: a dense stretch shifts by its
    length and adds its literal (through ``p``), a zero run shifts by
    ``2**L``, and a one run maps ``x`` to ``(x + 1) 2**L - 1``; a one run at
    the top is ``-1``, whose floored bits are ones all the way up.  ``t`` and ``p``
    are overwritten before the inputs use them.  None when no run is 64
    rows long.
    """
    runs = constant_spans(bits, _LEAST_RUN)
    if not runs:
        return None
    lines = ["set! one 1", "set! two 2"]
    started = False
    done = len(bits)
    for start, stop, bit in [*reversed(runs), (0, 0, "0")]:
        # A block outside every run is not constant, so no stretch is zero.
        if stretch := bits[stop:done]:
            literal = format_integer(int(stretch[::-1], 2))
            if started:
                lines += [*_power(len(stretch)), "mul! N t N"]
                lines += [f"set! p {literal}", "add! N p N"]
            else:
                lines.append(f"set! N {literal}")
                started = True
        if stop > start and not started and bit == "1":
            # -1 only at the top; under a zero top N is 2**L - 1.
            if stop == len(bits):
                lines.append("set! N -1")
            else:
                lines += [*_power(stop - start), "sub! t one N"]
            started = True
        elif stop > start and started:
            power = [*_power(stop - start), "mul! N t N"]
            lines += ["add! N one N", *power, "sub! N one N"] if bit == "1" else power
        done = start
    return lines


def creativescript_v2(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the n input integers."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    table = read_at(truth_table, essential, n)
    if not essential:
        return "\n".join([*(["in! z"] * n), f"say! {table}"])
    best = _lookup(n, essential, table, 0)
    prefix = background_prefixes(table) if len(table) >= 256 else ()
    for mask, _ in prefix:
        shifted = "".join(table[row ^ mask] for row in range(len(table)))
        best = min(best, _lookup(n, essential, shifted, mask), key=len)
    counts = symmetric_outputs(table, len(essential))
    if counts is not None:
        return min(best, _counted(n, essential, counts), key=len)
    summed = signed_sums(input_weights(truth_table, n, essential=essential))
    return min([best, *(_classed(s.weights, s.outputs) for s in summed)], key=len)


def _classed(weights: tuple[int, ...], table: str) -> str:
    """Return the program answering ``table`` at the set inputs' summed weights.

    Interchangeable inputs share a weight w (:func:`counted_lookup`) and
    multiply ``p`` by ``1 + (2**w - 1) x``, so ``p`` is two to the index
    (first half's count above the second's at n=12: 1,763 -> 508 chars).
    """
    lines = [
        f"set! N {format_integer(int(table[::-1], 2))}",
        "set! one 1",
        "set! two 2",
    ]
    lines += [
        f"set! c{weight} {format_integer((1 << weight) - 1)}"
        for weight in sorted(set(weights))
        if weight > 1
    ]
    # A negative weight doubles on a zero: 2**w less 2**w - 1 times the bit.
    for size in sorted({-weight for weight in weights if weight < 0}):
        lines.append(f"set! d{size} {format_integer(1 - (1 << size))}")
        if size > 1:
            lines.append(f"set! e{size} {format_integer(1 << size)}")
    register = "p"
    for weight in weights:
        lines.append(f"in! {register}")
        if not weight:
            continue
        if weight > 1:
            lines.append(f"mul! {register} c{weight} {register}")
        unit = "one"
        if weight < 0:
            lines.append(f"mul! {register} d{-weight} {register}")
            unit = "two" if weight == -1 else f"e{-weight}"
        lines.append(f"add! {register} {unit} {register}")
        if register == "t":
            lines.append("mul! p t p")
        register = "t"
    return "\n".join([*lines, "div! N p N", "mod! N two N", "out! N"])


def _counted(n: int, essential: list[int], counts: str) -> str:
    """Return the program answering ``counts[ones]`` for the essential inputs.

    Parity sums them; any other profile multiplies ``p`` by ``1 + x`` an
    input and shifts the profile integer by it (threshold 2 at n=12:
    1,764 -> 413 chars).
    """
    m = len(essential)
    low = counts[0]
    parity = counts == ((low + counts[1]) * m)[: m + 1]
    step = "add! p t p" if parity else "mul! p t p"
    lines = [f"set! N {format_integer(int(counts[::-1], 2))}"] * (not parity)
    lines += ["set! one 1"] * (not parity or low == "1") + ["set! two 2"]
    for k in range(n):
        if k == essential[0]:
            lines.append("in! p")
            if not parity:
                lines.append("add! p one p")
        elif k in essential:
            lines += ["in! t"] + ["add! t one t"] * (not parity) + [step]
        else:
            lines.append("in! t")
    if parity:
        lines += ["add! p one p"] * (low == "1") + ["mod! p two p", "out! p"]
    else:
        lines += ["div! N p N", "mod! N two N", "out! N"]
    return "\n".join(lines)


def _lookup(n: int, essential: list[int], table: str, mask: int) -> str:
    head = [f"set! N {format_integer(int(table[::-1], 2))}", "set! one 1", "set! two 2"]
    folded = _folded_literal(table)
    if folded is not None and len("\n".join(folded)) < len("\n".join(head)):
        head = folded
    lines = head
    place = {k: len(essential) - 1 - at for at, k in enumerate(essential)}
    for k in range(n):
        lines.append("in! t")
        if k not in place:
            continue
        # 2**x for a bit, 2**(1 - x) for a complemented one.
        factor = "sub! two t t" if mask >> place[k] & 1 else "add! t one t"
        if k == essential[0]:
            lines.append(factor[:-1] + "p")
        else:
            lines += [factor, "mul! p p p", "mul! p t p"]
    return "\n".join([*lines, "div! N p N", "mod! N two N", "out! N"])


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
            piece = literal[at : at + digits].lstrip("0") or "0"
            lines += [
                f"mul! {name} base {name}",
                f"set! piece {piece}",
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
