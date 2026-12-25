"""brainfuck Boolean program generator: the inputs move the head to the answer.

Three programs race, each with an empty cell for the head to land on:

- Lookup: two rows a cell, the last ones first.  The first inputs' raw digits
  are summed into an index that the head spends in strides, each later one moves
  it by its place, and the last picks a row of the cell.  Cells may also share an
  empty one in eights, which three inputs then halve.
- Weighted sum: the table is indexed by a sum that few values settle, a
  negative weight counting its input's zero.
- Walk: a table few states answer is one loop over the inputs.

Size:
    O(T) characters; n=10 parity: 116 chars, n=12 parity: 118 chars,
    n=10 and: 124 chars, n=10 random 1847: 1,608 chars.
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
from esolangs.generation.raw_index import PRINT, add, chain_inputs, read
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import cancelled, walk_answer, walk_passes
from esolangs.runtime._program import Program

__all__ = ["brainfuck"]

#: Table rows a cell holds.
_ROWS = 2
#: Cells between two empty ones, each raced.
_GROUPS = (1, 8)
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
    programs = [
        _lookup(table, used, n, group)
        for group in _GROUPS
        if group == 1 or len(table) > _ROWS * group
    ]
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


def _strides(stride: int) -> str:
    """Spend the cell's count moving that many strides left."""
    return f"[-[-{'<' * stride}+{'>' * stride}]{'<' * stride}]"


def _halve(half: int, stride: int) -> str:
    """Read a bit; on a one, move the group's far ``half`` cells over its near."""
    left, right = "<" * half, ">" * half
    moves = f"<[-]{left}[-{right}+{left}]{right}" * half
    return f"{read(stride)}[-{moves}{right}]"


def _lookup(table: str, used: Sequence[int], n: int, group: int) -> str:
    """Move to the row's group from the empty cell right of the first.

    ``table`` is over the inputs in ``used``, and ``group`` a power of two.
    """
    # One input picks between two cells for less than a pair's decoder.
    width = _ROWS if len(used) > 1 else 1
    rows = [table[at : at + width] for at in range(0, len(table), width)]
    cells = [_PAIR[row] if width == 2 else "+" * int(row) for row in reversed(rows)]
    code = ">>".join(
        ">".join(cells[at : at + group]) for at in range(0, len(cells), group)
    )
    code += ">"
    halvings = group.bit_length() - 1
    indexing = len(used) - halvings - (width == 2)
    # One input moves the head for less than a sum of one.
    summed = min(indexing, _SUMMED) if indexing > 1 else 0
    moves = indexing - summed
    gaps = [b - a - 1 for a, b in pairwise([-1, *used])]
    if summed:
        # The chain ends whole strides past the first empty cell, at least one.
        stride = (group + 1) << moves
        ahead = -(-(summed - 1) // stride)
        code += ">" * (ahead * stride - summed + 1)
        code += chain_inputs(gaps[:summed], ahead) + _strides(stride)
    bit = read(group + 1)
    steps = [f"{bit}[-{'<' * (group + 1 << at)}]" for at in reversed(range(moves))]
    steps += [_halve(group >> at, group + 1) for at in range(1, halvings + 1)]
    if width == 2:
        steps.append(f"{bit}[-<->]")
    for gap, step in zip(gaps[summed:], steps, strict=True):
        code += "," * gap + step
    trailing = n - sum(gaps) - len(gaps)
    code += ("," * trailing + "[-]") * (trailing > 0) + "<"
    return code + (f"{_DECODE}{add(_ASCII_ZERO, group + 1)}." if width == 2 else PRINT)


def _weighted(summed: SignedSum) -> str:
    """Move an answer a value of the sum, counted from the raw digits."""
    offset, reads = 0, ""
    for weight in summed.weights:
        # A digit is 48 past its bit, and 49 less it is the bit's complement.
        offset += weight * -(_ASCII_ZERO + (weight < 0))
        added = ("+" if weight > 0 else "-") * abs(weight)
        reads += f",[-<{added}>]" if weight else ",[-]"
    code = ">>".join("+" * int(bit) for bit in reversed(summed.outputs))
    return f"{code}>{add(offset)}>{reads}<{_strides(2)}<{PRINT}"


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
