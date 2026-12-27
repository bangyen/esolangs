"""brainfuck Boolean program generator: the inputs move the head to the answer.

Four programs race, and the shortest wins:

- Lookup: a row a cell, an empty one after each; an input moves the head by its
  place.
- Packed: two rows a cell and none empty.  Counts of the inputs move the head in
  strides, each clearing the cell it ends on, and the last input picks the row.
- Weighted sum: the table is indexed by a sum that few values settle, a
  negative weight counting its input's zero.
- Walk: a table few states answer is one loop over the inputs.

Size:
    O(T) characters; n=10 parity: 116 chars, n=12 parity: 118 chars,
    n=10 and: 124 chars, n=10 random 1847: 1,205 chars.
    Constants: n+22+b chars, n+82+b commands and 16+bl(n+22+b)+bl(n) written
    bits, b the answer.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.raw_index import PRINT, add, chain_inputs, place_lookup, read
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import cancelled, walk_answer, walk_passes
from esolangs.languages.brainfuck.ping_pong import ping_pong
from esolangs.runtime._program import Program

__all__ = ["brainfuck"]

#: Most inputs summed at once, so that the index and its start fit a byte.
_SUMMED = 7
#: A cell for two rows, by their bits.
_PAIR = {"00": "", "10": "+", "11": "++", "01": "-"}
#: Turn a pair's cell, less the last input, into the answer one cell right.
_DECODE = "++>+<[->-<[-[->+<[-]]]]>"


def brainfuck(truth_table: str) -> str:
    """Return a compact program, consuming every input unconditionally."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "," * n + ">++++++[>++++++++<-]>" + "+" * (bit == "1") + "."
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    programs = [place_lookup(table, used, n)]
    if len(used) > 1:
        programs.append(_packed(table, used, n))
        if (looped := _ping_pong(truth_table, table, used, n)) is not None:
            programs.append(looped)
    programs += [
        _weighted(summed)
        for summed in signed_sums(input_weights(truth_table, n))
        # The sum fits a byte.
        if len(summed.outputs) < 256
    ]
    if found := machine(table):
        programs.append(_walk(found, set(used), n))
    # An opening move only relabels cells on a uniform two-way tape.
    return min((cancelled(code.lstrip(">")) for code in programs), key=len)


def _move(stride: int) -> str:
    """Spend the cell's count moving that many strides left, clearing where to."""
    left, right = "<" * stride, ">" * stride
    return f"[-{left}[-]{right}[-{left}+{right}]{left}]"


def _packed(table: str, used: Sequence[int], n: int) -> str:
    """Count strides left over a table without an empty cell.

    ``table`` is over the ``used`` inputs, at least two.  A stride clears the cell
    it ends on, whose rows are passed, so the count goes on from there and the row's
    cell ends up left of the head.  The first inputs' digits are chained and count
    the long strides; a later count of them is summed on the cell the last one ended
    on, each read into the passed cell right of it.
    """
    cells = [_PAIR[table[at : at + 2]] for at in range(0, len(table), 2)]
    *gaps, last, trailing = [b - a - 1 for a, b in pairwise([-1, *used, n])]
    first, later = gaps[:_SUMMED], gaps[_SUMMED:]
    # The chain ends whole strides past the table, at least one.
    ahead = -(-(len(first) - 1) >> len(later))
    code = ">".join(reversed(cells))
    code += ">" * ((ahead << len(later)) - len(first) + 2)
    code += chain_inputs(first, ahead) + _move(1 << len(later))
    while later:
        summed, later = later[:_SUMMED], later[_SUMMED:]
        code += ">"
        for at, gap in enumerate(summed, 1):
            code += "," * (gap + 1) + f"[-<{'+' * (1 << (len(summed) - at))}>]"
        code += "<" + add(-_ASCII_ZERO * ((1 << len(summed)) - 1))
        code += _move(1 << len(later))
    code += "," * last + read() + "[-<->]" + ("," * trailing + "[-]") * (trailing > 0)
    return code + "<" + _DECODE + PRINT


def _ping_pong(truth_table: str, table: str, used: Sequence[int], n: int) -> str:
    """Write :func:`_packed`'s program, its first inputs read by one loop.

    Where inputs are ignored the whole table, every input read, races the
    projected one: an ignored input among the first breaks the loop's run of
    reads, and one read and cleared may cost more than its rows.
    """

    def cells(rows: str) -> list[str]:
        return [_PAIR[rows[at : at + 2]] for at in range(0, len(rows), 2)]

    found = [ping_pong(cells(table), used, n, _move, _SUMMED)]
    if len(used) < n:
        found.append(ping_pong(cells(truth_table), range(n), n, _move, _SUMMED))
    codes = (cancelled(code.lstrip(">")) for code in found if code is not None)
    return min(codes, key=len)


def _weighted(summed: SignedSum) -> str:
    """Move an answer a value of the sum, counted from the raw digits."""
    offset, reads = 0, ""
    for weight in summed.weights:
        # A digit is 48 past its bit, and 49 less it is the bit's complement.
        offset += weight * -(_ASCII_ZERO + (weight < 0))
        added = ("+" if weight > 0 else "-") * abs(weight)
        reads += f",[-<{added}>]" if weight else ",[-]"
    code = ">".join("+" * int(bit) for bit in reversed(summed.outputs))
    return f"{code}>{add(offset)}>{reads}<{_move(1)}<{PRINT}"


def _walk(found: Machine, used: set[int], n: int) -> str:
    """Run a state machine, one loop pass an input it moves on.

    The cells are :func:`~esolangs.generation.tape_walk.walk_loop`'s; ``"0"``
    is built from the byte's cell and the counts are written out.
    """
    zero = "++++++[<++++++++>-]>>>"
    return zero + walk_passes(found, used, n) + walk_answer(found) + "."


def brainfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return brainfuck(request.table)
