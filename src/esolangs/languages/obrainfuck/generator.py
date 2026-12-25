"""oBrainfuck Boolean program generator: the inputs move the head to the answer.

The k-th ``[`` pairs with the k-th ``]``, so in ``[A[B]C]`` a nonzero cell
runs ``A`` and ``B`` in turn, a zero after ``B`` runs ``C``, and a nonzero
after ``C`` goes back to ``B``: :func:`_steps` moves a cell's count of strides
that way.  Four programs race:

- Lookup: a row a cell, the last first and an empty cell after each; an input
  moves the head by its place.
- Chunk: a few cells of two rows are rewritten once for each step of the first
  inputs' number, and the later inputs pick a cell and its row.
- Weighted sum: the table is indexed by a sum that few values settle, a
  negative weight counting its input's zero.
- Walk: a table few states answer is one loop over the inputs.

Size:
    O(T) characters; n=4 parity: 76 chars, n=10 random 1847: 1,758 chars.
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
from esolangs.runtime._program import Program

__all__ = ["obrainfuck"]

#: A chunk's cell for two rows: less the last input, it is 1 or 2 for a one.
_LEVEL = {"00": 0, "10": 1, "11": 2, "01": 3}
#: Most inputs that count chunks: either counter then fits a byte.
_CHUNKS = 8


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
    code += "," * gaps[-1] + "[-]" * (gaps[-1] > 0) + "<" + PRINT
    # An opening move only relabels cells on a uniform two-way tape.
    return code.lstrip(">")


def _chunk(truth_table: str, n: int) -> str | None:
    """Rewrite one chunk of cells in place, from three essential inputs.

    The first half of the inputs count chunks, the rest but the last pick a
    cell and the last its row.  The cells stand between two counters that take
    turns: each walk over the cells spends one of the counter it leaves, so
    both hold half the index, and an empty one skips the rest.
    """
    used = essential_inputs(truth_table, n)
    if len(used) < 3:
        return None
    table = read_at(truth_table, used, n)
    gaps = [b - a - 1 for a, b in pairwise([-1, *used, n])]
    reads = ["," * gap + read() for gap in gaps[:-1]]
    counted = min(_CHUNKS, (len(used) + 1) // 2)
    levels = [_LEVEL[table[at : at + 2]] for at in range(0, len(table), 2)]
    cells = len(levels) >> counted

    # All but the last counted input halve into a count, a cell right an input;
    # it is added to the left counter, and to that input on the right.
    code = chain_inputs(gaps[: counted - 1]) + ">" * (cells + 1) + reads[counted - 1]
    code += ">+" + "<" * (cells + 2)
    code += f"[-<+{'>' * (cells + 2)}+{'<' * (cells + 1)}]"
    code += "".join(">" + "+" * level for level in levels[:cells]) + ">"
    walks = []
    for at in range(cells, len(levels), cells):
        pairs = zip(levels[at - cells : at], levels[at : at + cells], strict=True)
        moves = [_units(level - before) for before, level in pairs]
        if at // cells % 2:
            walks += ["[-", *("<" + move for move in reversed(moves)), "<<"]
        else:
            walks += ["[->", *(">" + move for move in moves), ">"]
    code += "".join(walks)
    # Both counters are empty; the marker tells which side the head is on.
    code += "]" * ((1 << counted) - 1) + f">[-{'<' * (cells + 2)}]" + ">" * (cells + 3)

    # A bit moves the head on, to as far past its cell as the last is wide.
    for text in reads[counted:-1]:
        cells //= 2
        code += f"{text}[{'>' * cells}]"
    away = 2 + (len(levels) >> counted)
    code += "<" * away + f"[-{'>' * away}+{'<' * away}]" + ">" * away
    code += f"+>{reads[-1]}[-<->]" + "," * gaps[-1] + "[-]" * (gaps[-1] > 0)
    # One over the level less the last input: 2 and 3 are ones.
    return code + f"<[-[->+<[-[->-<]]]]>{PRINT}"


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
    return f"{code}>>>{add(offset)}>{reads}<{_steps(2)}<{PRINT}".lstrip(">")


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
    programs = [_lookup(truth_table, n)]
    programs += [
        _weighted(summed)
        for summed in signed_sums(input_weights(truth_table, n))
        # The index and its start fit a byte.
        if len(summed.outputs) < 256
    ]
    programs += filter(None, (_chunk(truth_table, n), _constant(truth_table, n)))
    if found := machine(truth_table):
        programs.append(_walk(found, n))
    # Two parts meet on moves that undo each other.
    return min(programs, key=len).replace("<>", "")


def obrainfuck_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return obrainfuck(request.table)
