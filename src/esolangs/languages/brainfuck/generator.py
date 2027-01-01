"""brainfuck Boolean program generator: the inputs move the head to the answer.

Five programs race, and the shortest wins:

- Lookup: a row a cell, an empty one after each; an input moves the head by its
  place.
- Packed: two rows a cell and none empty.  Counts of the inputs move the head in
  strides, each clearing the cell it ends on, and the last input picks the row
  (:mod:`~esolangs.languages.brainfuck.tail`: the raw digit off the pair cell,
  one shared loop and a fixed list of tests, each asking the pairs for its own
  cells).
- Weighted sum: the table is indexed by a sum that few values settle, a
  negative weight counting its input's zero.
- Walk: a table few states answer is one loop over the inputs.
- Scan, from n = 9: the rows as words of a cell each, counted down to the row
  (:mod:`~esolangs.languages.brainfuck.scan`), while the row fits its index's
  two bytes, sixteen inputs.

Constants are added by the cheaper of units, a counted loop and a loop run until
its helper wraps past 0 (:mod:`~esolangs.languages.brainfuck.wrap`).

Size:
    O(T) characters; n=10 parity: 114 chars, n=12 parity: 116 chars,
    n=10 and: 122 chars, n=10 random 1847: 1,139 chars.
    Constants: n+17+b chars, b the answer.
"""

from collections.abc import Callable, Sequence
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
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import cancelled, walk_answer, walk_passes
from esolangs.languages.brainfuck.ping_pong import loop_chain
from esolangs.languages.brainfuck.scan import scan
from esolangs.languages.brainfuck.tail import tails
from esolangs.languages.brainfuck.wrap import (
    add,
    chain_inputs,
    place_lookup,
    print_bit,
    units,
)
from esolangs.runtime._program import Program

__all__ = ["brainfuck"]

#: Most inputs summed at once, so that the index and its start fit a byte.
_SUMMED = 7
#: A cell for two rows, by their bits, where the packed route keeps its decode.
_PAIR = {"00": "", "10": "+", "11": "++", "01": "-"}
#: Turn a pair's cell, less the last input, into the answer one cell right.
_DECODE = "++>+<[->-<[-[->+<[-]]]]>"
#: Whether the packed route ends with the shared tail too; tests/plain.py
#: switches it off.
_PACKED_TAIL = True
#: The fewest inputs the scanned table is written for.
_SCANNED = 9


def brainfuck(truth_table: str) -> str:
    """Return a compact program, consuming every input unconditionally."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # The 48 is added into cell 2 through the helper cell 1.
        built = add(_ASCII_ZERO).translate(str.maketrans("<>", "><"))
        return "," * n + ">" + built[1:] + "+" * (bit == "1") + "."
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
    if n >= _SCANNED and (scanned := scan(truth_table, n)) is not None:
        programs.append(scanned)
    return min((_trimmed(code) for code in programs), key=len)


def _trimmed(code: str) -> str:
    """Drop moves that go nowhere.

    An opening ``>`` is kept: cells left of the start need not exist (the page),
    and every route is laid from cell 0, the head visiting it on some row.
    """
    return cancelled(code)


def _move(stride: int) -> str:
    """Spend the cell's count moving that many strides left, clearing where to."""
    left, right = "<" * stride, ">" * stride
    return f"[-{left}[-]{right}[-{left}+{right}]{left}]"


def _later(later: list[int]) -> str:
    """Sum the later inputs' digits a group at a time, each counting its strides."""
    code = ""
    while later:
        summed, later = later[:_SUMMED], later[_SUMMED:]
        code += ">"
        for at, gap in enumerate(summed, 1):
            code += "," * (gap + 1) + f"[-<{'+' * (1 << (len(summed) - at))}>]"
        code += "<" + add(-_ASCII_ZERO * ((1 << len(summed)) - 1))
        code += _move(1 << len(later))
    return code


def _last(last: int, trailing: int) -> str:
    """Take the last digit raw off the pair cell, and read the ignored ones after."""
    return "," * last + ",[-<->]" + ("," * trailing + "[-]") * (trailing > 0)


def _tailed(rows: str, body: Callable[[list[str]], str]) -> str:
    """Race :func:`~esolangs.languages.brainfuck.tail.tails` on the rows' cells.

    Each tail asks the pairs for its own cells, so the body is written again for
    each; they are compared as they would ship.
    """
    programs = []
    for tail, cells in tails():
        pairs = [units(cells[rows[at : at + 2]]) for at in range(0, len(rows), 2)]
        programs.append(body(pairs) + tail)
    return min(programs, key=lambda code: len(_trimmed(code)))


def _packed(table: str, used: Sequence[int], n: int) -> str:
    """Count strides left over a table without an empty cell.

    ``table`` is over the ``used`` inputs, at least two.  A stride clears the cell
    it ends on, whose rows are passed, so the count goes on from there and the row's
    cell ends up left of the head.  The first inputs' digits are chained and count
    the long strides; a later count of them is summed on the cell the last one ended
    on, each read into the passed cell right of it.
    """
    *gaps, last, trailing = [b - a - 1 for a, b in pairwise([-1, *used, n])]
    first, later = gaps[:_SUMMED], gaps[_SUMMED:]
    # The chain ends whole strides past the table, at least one.
    ahead = -(-(len(first) - 1) >> len(later))

    def body(cells: list[str]) -> str:
        code = ">".join(reversed(cells))
        code += ">" * ((ahead << len(later)) - len(first) + 2)
        return (
            code + chain_inputs(first, ahead) + _move(1 << len(later)) + _later(later)
        )

    if _PACKED_TAIL:
        return _tailed(table, lambda cells: body(cells) + _last(last, trailing))
    code = body([_PAIR[table[at : at + 2]] for at in range(0, len(table), 2)])
    code += "," * last + "," + add(-_ASCII_ZERO) + "[-<->]"
    code += ("," * trailing + "[-]") * (trailing > 0)
    return code + "<" + _DECODE + print_bit()


def _ping_pong(truth_table: str, table: str, used: Sequence[int], n: int) -> str | None:
    """Write :func:`_packed`'s program, its first inputs read by one loop.

    Where inputs are ignored the whole table, every input read, races the
    projected one: an ignored input among the first breaks the loop's run of
    reads, and one read and cleared may cost more than its rows.
    """
    found = [_looped(table, used, n)]
    if len(used) < n:
        found.append(_looped(truth_table, range(n), n))
    codes = [_trimmed(code) for code in found if code is not None]
    return min(codes, key=len) if codes else None


def _looped(rows: str, used: Sequence[int], n: int) -> str | None:
    """The packed program over ``rows``, its first inputs read by one loop.

    The loop (:func:`~esolangs.languages.brainfuck.ping_pong.loop_chain`) reads
    two inputs a pass, doubling the index from one cell to the other and back.
    ``None`` where an ignored input falls among the first ones.
    """
    *gaps, last, trailing = [b - a - 1 for a, b in pairwise([-1, *used, n])]
    first, later = gaps[:_SUMMED], gaps[_SUMMED:]
    if any(first):
        return None
    chain = loop_chain(len(first)) + _move(1 << len(later)) + _later(later)
    tail = _last(last, trailing)
    return _tailed(rows, lambda cells: ">".join(reversed(cells)) + ">" + chain + tail)


def _weighted(summed: SignedSum) -> str:
    """Move an answer a value of the sum, counted from the raw digits."""
    offset, reads = 0, ""
    for weight in summed.weights:
        # A digit is 48 past its bit, and 49 less it is the bit's complement.
        offset += weight * -(_ASCII_ZERO + (weight < 0))
        added = ("+" if weight > 0 else "-") * abs(weight)
        reads += f",[-<{added}>]" if weight else ",[-]"
    code = ">".join("+" * int(bit) for bit in reversed(summed.outputs))
    return f"{code}>{add(offset)}>{reads}<{_move(1)}<{print_bit()}"


def _walk(found: Machine, used: set[int], n: int) -> str:
    """Run a state machine, one loop pass an input it moves on.

    The cells are :func:`~esolangs.generation.tape_walk.walk_loop`'s; ``"0"``
    is built in the answer cell, at the start, through the byte's cell, and the
    counts are written out.
    """
    zero = add(_ASCII_ZERO) + ">>>>"
    return zero + walk_passes(found, used, n) + walk_answer(found) + "."


def brainfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return brainfuck(request.table)
