"""oBrainfuck Boolean program generator: the inputs move the head to the answer.

The k-th ``[`` pairs with the k-th ``]``, so in ``[A[B]C]`` a nonzero cell
runs ``A`` and ``B`` in turn, a zero after ``B`` runs ``C``, and a nonzero
after ``C`` goes back to ``B``: :func:`_steps` moves a cell's count of strides
that way.  Four programs race:

- Lookup: a row a cell, the last first and an empty cell after each; an input
  moves the head by its place.
- Groups: two rows a cell and an empty cell a group of them.  The first inputs
  count strides to a group, the next pick a cell of it and the last its row.
- Weighted sum: the table is indexed by a sum that few values settle, a
  negative weight counting its input's zero.
- Walk: a table few states answer is one loop over the inputs.

Size:
    O(T) characters; n=4 parity: 76 chars, n=10 random 1847: 1,413 chars.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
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
from esolangs.generation.tape_walk import cancelled
from esolangs.runtime._program import Program

__all__ = ["obrainfuck"]

#: A cell for two rows, by their bits.
_PAIR = {"00": "", "10": "+", "11": "++", "01": "-"}
#: Turn 2 past a pair's cell, less the last input, into the answer one cell right.
_DECODE = "+<[->-<[-[->+<[-]]]]>"
#: Most inputs summed at once.  Seven would fit a byte and save 127 chars at n=12,
#: but the count's walk then outgrows the table up to n=11: twice the steps.
_SUMMED = 6


def _steps(stride: int) -> str:
    """Move the head one stride left more than the cell holds."""
    return f"[{'<' * stride}+{'>' * stride}[-]{'<' * stride}]"


def _lookup(truth_table: str, n: int) -> str:
    """Move to the row's cell from an empty one right of the first."""
    used = essential_inputs(truth_table, n)
    rows = read_at(truth_table, used, n)
    code = ">>".join("+" * int(row) for row in reversed(rows)) + ">"
    gaps = [b - a - 1 for a, b in pairwise([-1, *used, n])]
    for at, gap in enumerate(gaps[:-1], 1):
        code += "," * gap + read(2) + f"[-{'<' * (2 << (len(used) - at))}]"
    return code + "," * gaps[-1] + "[-]" * (gaps[-1] > 0) + "<" + PRINT


def _grouped(table: str, used: Sequence[int], n: int) -> str:
    """Move to a group's empty cell, then to one of its cells.

    ``table`` is over the ``used`` inputs, at least two.  The groups stand last
    first, the empty cell at the right end of each.  The first inputs count strides
    to the empty cell right of the group's own, so that the group between is
    cleared on the way there.  In the room it leaves the next inputs move the head
    right, a cell a cell of the group, and the cell one group left is copied there.
    """
    within = max(0, len(used) // 2 - 2)
    size = 1 << within
    left, right = "<" * size, ">" * size
    cells = [_PAIR[table[at : at + 2]] for at in range(0, len(table), 2)]
    groups = [">".join(cells[at : at + size]) for at in range(0, len(cells), size)]
    code = ">>".join(reversed(groups)) + ">"

    *gaps, trailing = [b - a - 1 for a, b in pairwise([-1, *used, n])]
    index = len(used) - 1 - within
    summed = min(index, _SUMMED)
    # The other inputs of the index move the head after the counted strides.
    places = [(size + 1) << at for at in reversed(range(index - summed))]
    stride = (size + 1) << len(places)
    # The chain starts at or right of the first empty cell.
    ahead = max(0, -(-(summed - size - 2) // stride) - 1)
    code += ">" * (size + 1 + stride * (ahead + 1) - summed + 1)
    code += chain_inputs(gaps[:summed], ahead) + _steps(stride)
    reads = ["," * gap for gap in gaps[summed:]]
    for place in places:
        code += f"{reads.pop(0)}{read(size + 1)}[-{'<' * place}]"
    code += "<[-]" * size + "<"
    for at in reversed(range(within)):
        code += f"{reads.pop(0)}{read()}[{'>' * (1 << at)}]"
    code += f"{left}[-{right}+{left}]{right}++>{reads.pop()}{read()}[-<->]"
    return code + ("," * trailing + "[-]") * (trailing > 0) + _DECODE + PRINT


def _constant(truth_table: str, n: int) -> str | None:
    """Read every input into one cell and print from the next, if constant."""
    if len(set(truth_table)) > 1:
        return None
    return f"{',' * n}>++++++[>++++++++<-]>{'+' * int(truth_table[0])}."


def _weighted(summed: SignedSum) -> str:
    """Move an answer a value of the sum, counted from the raw digits."""
    offset, reads = 0, ""
    for weight in summed.weights:
        # A digit is 48 past its bit, and 49 less it is the bit's complement.
        offset += weight * -(_ASCII_ZERO + (weight < 0))
        added = ("+" if weight > 0 else "-") * abs(weight)
        reads += f",[-<{added}>]" if weight else ",[-]"
    code = ">>".join("+" * int(bit) for bit in reversed(summed.outputs))
    return f"{code}>>>{add(offset)}>{reads}<{_steps(2)}<{PRINT}"


def _walk(found: Machine, n: int) -> str:
    """Walk ``found`` over the inputs in one loop, two cells a pass.

    The loop's own ``[`` must be the last, so every other one is before it and
    every other ``]`` in its body: ``[A[B[ C ]D]E]``.  A ``]`` on a nonzero
    cell then goes back to its own part ahead of the loop, and the next ``[``,
    on the cell now zero, comes back after the next ``]``.  That is a branch:
    ``]`` on ``s`` runs ``-A[-B[-C[``, as deep as ``s`` is high, and joins the
    body after the row of ``]``.

    A pass takes the state and then a mark, which the input overwrites.  A 1
    adds the states' count to the state, and each depth of the branch steps the
    next pass's state to the move of the next.
    """
    moves = [to or 0 for half in found.moves for to in half]
    answers = [int(bool(answer)) for answer in found.answers]
    # The way in is a pass right of the first, on an empty byte: past every
    # branch, but not past the step to the first move, which the start leaves out.
    start = f"{'+>>' * (n - 1)}+>{_units(found.start - moves[0])}>"
    ahead = f"[->{'+' * len(answers)}<[{_branch(moves, '<<', '>>')}[["
    body = f",{'-' * _ASCII_ZERO}]]><<{'+' * moves[0]}>>{']' * len(moves)}<<<]"
    # The last byte's cell is zero again, and the last state's once looked up.
    answer = f">>{'+' * answers[0]}<{_branch(answers, '>', '<')}"
    answer += "]" * (len(answers) - 1)
    return f"{start}{ahead}{body}{answer}++++++[>++++++++<-]>."


def _branch(values: Sequence[int], out: str, back: str) -> str:
    """Return a ``[`` an entry past the first, each stepping a cell to its value."""
    text = ""
    for before, value in pairwise(values):
        units = _units(value - before)
        text += f"[-{out}{units}{back}" if units else "[-"
    return text


def _units(amount: int) -> str:
    """Add ``amount`` without a loop, which would shift the pairing."""
    return ("+" if amount > 0 else "-") * abs(amount)


def obrainfuck(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` after consuming all inputs."""
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    programs = [_lookup(truth_table, n)]
    programs += [
        _weighted(summed)
        for summed in signed_sums(input_weights(truth_table, n))
        # The index and its start fit a byte.
        if len(summed.outputs) < 256
    ]
    if len(used) > 1:
        programs.append(_grouped(read_at(truth_table, used, n), used, n))
    if (constant := _constant(truth_table, n)) is not None:
        programs.append(constant)
    if found := machine(truth_table):
        programs.append(_walk(found, n))
    # An opening move only relabels cells on a uniform two-way tape.
    return min((cancelled(code.lstrip(">")) for code in programs), key=len)


def obrainfuck_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return obrainfuck(request.table)
