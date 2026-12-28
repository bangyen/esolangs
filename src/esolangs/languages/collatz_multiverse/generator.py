"""Collatz Multiverse Boolean program generator: a cell a line of answers.

An array subscript may name ``lineNumber``, so ``A[lineNumber]=z x+k1`` marks the
cell its own line numbers: a line an answer, no pointer to advance.  Each input
keeps its register, 0 or 1, so ``w = k x + v`` always multiplies and the
registers chain into the row's line (:func:`_cm_table`).  Inputs that interchange
share a weight, so the lines are the sums and not the rows.

A table few states answer (:mod:`esolangs.generation.machine`) is walked in a
loop (loops.py; n=12 two adjacent ones: 760 chars, 2026-12-26).  From five
essential inputs cells of plain bits, spelled as ``a q + b`` from any constants,
race too (quotients.py); up to eight, one cell whose constants are named after the
setup, so they are worth more a digit (random n=8: 0.868).  A constant table reads
every input and prints one constant, deriving its ASCII byte by signed halving with
odd precursors.  The shortest program wins.

Under a width request the cells have a cursor instead, as an index may not then
spell ``lineNumber`` (:func:`_cm_narrow_table`).

Size:
    O(T).
    n=10 parity: 631 chars, n=10 and: 631 chars,
    n=10 random 1847: 4,280 chars. Constants use 23n+228+20bit chars;
    n=8 zero: 412 chars. n=16 random 1847: 90,079 chars.
"""

import re
from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.languages.collatz_multiverse._constants import _PAD, _cm_constants
from esolangs.languages.collatz_multiverse.loops import looped_walk
from esolangs.languages.collatz_multiverse.quotients import pooled_cell, quotient_cells
from esolangs.runtime._program import Program

__all__ = ["balance_collatz_multiverse", "collatz_multiverse"]

#: Renamable registers in a laid-out program.
_CM_REGISTER = r"k\d+|w\d+|b\d+|\bout\b|\bzero\b"


def _cm_layout(program: str, width: int) -> str:
    """Narrow complete assignments; an even prefix preserves address parity."""
    if grid_width(program) <= width:
        return program
    compact = program.replace(" ", "").replace("x+", " x+")
    compact = compact.replace("NOTPRINT", "NOT PRINT")
    compact = compact.replace("DOPRINT", "DO PRINT")
    if grid_width(compact) <= width:
        return compact
    # Generated names exclude '_'.  Captured lineNumber addresses shift
    # together; two prefix lines keep the odd capture used by weighted sums.
    # Numbered constants cannot shift, including after a bijective rename.
    if "negativeOne" in compact and "x+lineNumber," not in compact:
        aliased = "_=z x+negativeOne,NOT PRINT.\n" + "z=z x+z,NOT PRINT.\n"
        aliased += compact.replace("negativeOne", "_")
        if grid_width(aliased) < grid_width(compact):
            compact = aliased
    if grid_width(compact) <= width:
        return compact
    # A bijective rename changes no lines, so captured addresses and parity stay.
    # The table programs spell no uppercase name but A.
    registers = list(dict.fromkeys(re.findall(_CM_REGISTER, compact)))
    alphabet = "BCEFGHIJKLMNOPQRSTUVWXYZ"
    aliases = {
        name: alphabet[i] if i < len(alphabet) else f"B{i - len(alphabet)}"
        for i, name in enumerate(registers)
    }
    return re.sub(_CM_REGISTER, lambda match: aliases[match.group()], compact)


def _cm_constant_program(n: int, value: int, *, narrow: bool = False) -> str:
    """Read every input and print one constant."""
    if narrow:
        # Constants from line numbers keep the 27-column floor without negativeOne.
        lines = _cm_constants({value})
        lines += ["r=z x+input,NOT PRINT."] * n
        lines.append(f"out=z x+k{value},DO PRINT.")
        return "\n".join(lines)
    # All reads leave r in {0, 1}, so its next assignment takes the affine arm.
    lines = ["r=z x+input,NOT PRINT."] * n
    lines += [
        "a=negativeOne x+negativeOne,NOT PRINT.",
        "a=negativeOne x+z,NOT PRINT.",
        "b=z x+a,NOT PRINT.",
        "c=z x+a,NOT PRINT.",
        "b=a x+a,NOT PRINT.",
    ]
    # Signed halving keeps each precursor odd: m = 2b + d, -1 <= d <= 2.
    # The same accumulator can therefore double at every step, without copies.
    addends = []
    while value > 1:
        delta = -1 if value % 4 == 1 else 1 if value % 4 == 3 else 2 - value % 4
        addends.append({-1: "negativeOne", 0: "z", 1: "c", 2: "b"}[delta])
        value = (value - delta) // 2
    if not addends:
        lines.append(f"o=z x+{'a' if value else 'z'},DO PRINT.")
    for index, addend in enumerate(reversed(addends)):
        flag = "DO" if index == len(addends) - 1 else "NOT"
        lines.append(f"a=b x+{addend},{flag} PRINT.")
    return "\n".join(lines)


def _cm_table(lookup: SignedSum) -> str:
    """Return the program marking the sums that answer 1, a line a sum.

    Line ``L + s`` writes ``A[L + s]`` where sum ``s`` answers 1, and holds a
    read or nothing otherwise; ``b`` captures ``L``.  A negative sum's line is
    above ``L``, and its weight ``k x + z`` of -1.
    """
    weights, least, answers = lookup
    names = {w: f"k{w}" if w > 0 else f"n{-w}" for w in weights}
    names[-1] = "negativeOne"
    lines = _cm_constants({_ASCII_ZERO, *(abs(w) for w in weights if w)})
    for w in sorted({w for w in weights if w < -1}):
        lines.append(f"n{-w}=z x+negativeOne,NOT PRINT.")
        lines.append(f"n{-w}=k{-w} x+z,NOT PRINT.")
    reads = _cm_reads(weights)
    for total, answer in enumerate(answers, least):
        if not total:
            lines.append("b=z x+lineNumber,NOT PRINT.")
        elif answer == "1":
            lines.append("A[lineNumber]=z x+k1,NOT PRINT.")
        else:
            lines.append(reads.pop(0) if reads else f"{_PAD},NOT PRINT.")
    lines += reads
    if answers[-least] == "1":
        lines.append("A[b]=z x+k1,NOT PRINT.")
    return "\n".join([*lines, *_cm_answer([names[w] for w in weights], weights, "b")])


def _cm_reads(weights: Sequence[int]) -> list[str]:
    """Return the reads; ``r`` takes an ignored input."""
    return [
        f"{f'w{at}' if weight else 'r'}=z x+input,NOT PRINT."
        for at, weight in enumerate(weights)
    ]


def _cm_answer(names: Sequence[str], weights: Sequence[int], base: str) -> list[str]:
    """Return the lines adding the inputs to ``base`` and printing that cell."""
    used = [at for at, weight in enumerate(weights) if weight]
    lines = [f"w{used[0]}={names[used[0]]} x+{base},NOT PRINT."]
    lines += [
        f"w{later}={names[later]} x+w{earlier},NOT PRINT."
        for earlier, later in pairwise(used)
    ]
    return [*lines, f"A[w{used[-1]}]=k1 x+k{_ASCII_ZERO},DO PRINT."]


def _cm_narrow_table(weights: Sequence[int], rows: str) -> str:
    """Return the table marked at odd indices, which a cursor steps without halving."""
    doubled = [2 * weight for weight in weights]
    lines = _cm_constants({_ASCII_ZERO, *doubled})
    lines.append("s=z x+k1,NOT PRINT.")
    for answer in rows.rstrip("0"):
        if answer == "1":
            lines.append("A[s]=z x+k1,NOT PRINT.")
        lines.append("s=k1 x+k2,NOT PRINT.")
    lines += _cm_reads(weights)
    return "\n".join([*lines, *_cm_answer([f"k{w}" for w in doubled], weights, "k1")])


def _binary(inputs: Sequence[int], n: int) -> tuple[int, ...]:
    """Return each input's weight in the row over ``inputs``, 0 for the others."""
    ranks = {at: rank for rank, at in enumerate(reversed(inputs))}
    return tuple(1 << ranks[at] if at in ranks else 0 for at in range(n))


def _tables(truth_table: str, n: int) -> list[str]:
    """Return the constant program, or the tables by sum and by row."""
    if (bit := constant_output(truth_table)) is not None:
        return [_cm_constant_program(n, _ASCII_ZERO + int(bit))]
    inputs = essential_inputs(truth_table, n)
    rows = SignedSum(_binary(inputs, n), 0, read_at(truth_table, inputs, n))
    sums = signed_sums(input_weights(truth_table, n, essential=inputs))
    return [_cm_table(lookup) for lookup in (*sums, rows)]


def _narrow(truth_table: str, n: int) -> str:
    """Return the program whose every statement narrows to 29 columns or fewer."""
    if (bit := constant_output(truth_table)) is not None:
        return _cm_constant_program(n, _ASCII_ZERO + int(bit), narrow=True)
    inputs = essential_inputs(truth_table, n)
    return _cm_narrow_table(_binary(inputs, n), read_at(truth_table, inputs, n))


def _numbered(truth_table: str, n: int) -> list[str]:
    """Return the programs whose jumps fix every line: no layout may move one."""
    if constant_output(truth_table) is not None:
        return []
    found = machine(truth_table)
    programs = [] if found is None else [looped_walk(found, n)]
    inputs = essential_inputs(truth_table, n)
    # At four inputs the table by row wins.
    if len(inputs) >= 5:
        rows = read_at(truth_table, inputs, n)
        programs.append(quotient_cells(rows, n, inputs))
        # Under 512 rows the table is one cell: its constants follow the setup.
        if len(inputs) <= 8:
            programs.append(pooled_cell(rows, n, inputs))
    return programs


def collatz_multiverse(truth_table: str, width: int | None = None) -> str:
    """Return a Collatz Multiverse program for ``truth_table`` (MSB first).

    ``width`` picks the shortest program that fits, else the narrowest.
    """
    n = _validate_truth_table(truth_table)
    programs = _tables(truth_table, n)
    if width is not None:
        programs = [_cm_layout(p, width) for p in (*programs, _narrow(truth_table, n))]
    programs += _numbered(truth_table, n)
    if width is None:
        return min(programs, key=len)
    fitting = [program for program in programs if grid_width(program) <= width]
    if fitting:
        return min(fitting, key=len)
    return min(programs, key=lambda program: (grid_width(program), len(program)))


def _cm_layout_versions(program: str) -> tuple[str, ...]:
    """Return reachable original, compact, aliased and renamed spellings."""
    compact = _cm_layout(program, max(1, grid_width(program) - 1))
    aliased = _cm_layout(program, max(1, grid_width(compact) - 1))
    return program, compact, aliased, _cm_layout(program, 1)


def balance_collatz_multiverse(truth_table: str, default: str | None = None) -> str:
    """Return the best-balanced spelling of the default and of the tables."""
    n = _validate_truth_table(truth_table)
    if default is None:
        default = collatz_multiverse(truth_table)
    candidates = [default]
    for program in (*_tables(truth_table, n), _narrow(truth_table, n)):
        candidates.extend(_cm_layout_versions(program))
    return min(candidates, key=balance_score)


def collatz_multiverse_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return balance_collatz_multiverse(request.table)
    return collatz_multiverse(request.table, request.width)
