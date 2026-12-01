"""pd.NA Boolean program generator: a tree of packed bytes, or a parity sum.

Every input is read first, ``,-30`` into a cell as a bit.  The last
``m = min(3, n)`` inputs index a byte, so a tree of ``( one | zero )``
tests on the others leaves the byte whose bit ``j`` is row
``8k+j`` of its chunk ``k``: ``:hh``, or ``:`` for zero, written over the
last tree input once it is tested.  Equal halves fold, and a node's arms
both end at that byte.  Each set low input of weight
``2**w`` then divides the byte by ``2**2**w`` (``^:hh^/``), and ``^:02^%``
leaves bit ``j``, printed by ``+30.``.  Affine tables instead sum their
selected bits on the stack (``,-30^=^``) and print the sum modulo 2.
Ignored inputs are read into a cell a later read overwrites, and the
tree is built on the others.  Constants read every input and print.

Size:
    O(T): a leaf and a node a chunk of eight rows; n=4 parity: 38 chars,
    n=10 random 1847: 995 chars.

Decisions:
    The byte over the last tree input puts a deepest leaf zero moves from
    it: n=10 random 1847 takes 1,499 chars with the byte after every input,
    1,123 between the tree's inputs and the low ones, and 995 over
    ([ablations.byte_cell_20261129]).  Brainfuck's flag tree, which runs
    unchanged here, takes 9,648.
"""

from esolangs.generation.algebraic import affine_form
from esolangs.generation.helpers import _validate_truth_table, move_text
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

__all__ = ["pd_na"]

#: Low inputs packed into a byte: eight rows.
_PACKED = 3


def _move(here: int, there: int) -> str:
    return move_text(here, there, ">", "<")


def _byte(bits: str) -> str:
    """Set the cell to the chunk's rows, row ``j`` at bit ``j``."""
    value = int(bits[::-1], 2)
    return f":{value:02x}" if value else ":"


def _packed(table: str, n: int, used: list[bool] | None = None) -> str:
    """The packed tree over ``table``'s ``n`` inputs, the ``used`` ones of all.

    An ignored input is read into the next used input's cell, or into a
    scratch cell past the layout when none follows.
    """
    m = min(_PACKED, n)
    high = n - m
    # Leaves write the byte over the last tree input, already tested, so
    # a deepest leaf needs no move; without a tree it takes its own cell.
    byte = high - 1 if high else 0
    shift = 0 if high else 1
    out, pos, waiting, cell = [], 0, 0, shift
    for use in used if used is not None else [True] * n:
        if not use:
            waiting += 1
            continue
        out.append(_move(pos, cell) + "," * waiting + ",-30")
        pos, waiting, cell = cell, 0, cell + 1
    if waiting:
        out.append(_move(pos, cell) + "," * waiting)
        pos = cell
    chunks = [table[i : i + (1 << m)] for i in range(0, len(table), 1 << m)]

    def emit(cell: int, here: int, rows: list[str]) -> None:
        """The subtree on input ``cell``, pointer at ``here``; ends at the byte."""
        if len(set(rows)) == 1:
            out.append(_move(here, byte) + _byte(rows[0]))
            return
        half = len(rows) // 2
        zero, one = rows[:half], rows[half:]
        if zero == one:
            emit(cell + 1, here, zero)
            return
        out.append(_move(here, cell) + "(")
        emit(cell + 1, cell, one)
        out.append("|")
        emit(cell + 1, cell, zero)
        out.append(")")

    if high:
        emit(0, pos, chunks)
    else:
        out.append(_move(pos, byte) + _byte(chunks[0]))
    for index in range(high, n):
        cell = index + shift
        divisor = 1 << (1 << (n - 1 - index))
        out.append(
            f"{_move(byte, cell)}({_move(cell, byte)}^:{divisor:02x}^/"
            f"{_move(byte, cell)}){_move(cell, byte)}"
        )
    out.append("^:02^%+30.")
    return "".join(out)


def _affine(table: str, n: int) -> str | None:
    form = affine_form(table, n)
    if form is None:
        return None
    parts = ["+^" if form.bias else "^"]
    parts += [",-30^=^" if c else "," for c in form.coefficients]
    parts.append(":02^%+30.")
    return "".join(parts)


def pd_na(truth_table: str) -> str:
    """Build a pd.NA program printing ``truth_table[row]`` for the input bits."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "," * n + f":3{bit}."
    essential = essential_inputs(truth_table, n)
    used = [i in essential for i in range(n)]
    packed = _packed(read_at(truth_table, essential, n), len(essential), used)
    affine = _affine(truth_table, n)
    return packed if affine is None else min(packed, affine, key=len)


def pd_na_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return pd_na(request.table)
