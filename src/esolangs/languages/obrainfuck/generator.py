"""oBrainfuck Boolean program generator: walks over a laid-out table.

The table is laid out two rows a cell, an empty cell after each, and raw digit
bytes are summed into an index that walks to one.  Symmetric and one-row tables
walk over counts of ones, or the complement's under a flipped print (NAND 119
to 104 at n=8), and affine ones test whether the inputs' sum is odd.  Inputs
the table cannot tell apart otherwise share a weight, and the walk is over a
count a class ([ablations.class_weights]).  From eight inputs one chunk of
cells rewritten between two counters also races
(:mod:`esolangs.generation.two_counters`), and wins most from ten.  Where the
leading inputs leave only two tables, one lookup finds which and a second, left
of it, reads that bit first, and so on down a chain (three random 5-input
tables xored: 5,198 -> 1,128 chars).  A table that at most 127 states answer
also races a block an input moving a state (:func:`_walked_machine`; two
adjacent ones at n=12: 3,476 -> 831 chars), or over inputs already read, their
halves in step (:mod:`~esolangs.generation.held_walk`; two 6-bit numbers
sharing a bit: 3,757 -> 1,136 chars).

The k-th ``[`` pairs with the k-th ``]``, so in ``[A[B]C]`` a nonzero cell
runs ``A`` and ``B`` in turn, a zero after ``B`` runs ``C``, and a nonzero
after ``C`` goes back to ``B``.  That makes a walk, a loop of reads and a
parity test; all other loops are flat or close together on an empty cell.

Size:
    O(T) for dense tables, O(n) for symmetric and affine ones; n=4 parity:
    59 chars, n=10 random 1847: 1,656 chars.
    Constant tables: n + 22 + b chars, b the answer.
"""

from esolangs.generation.algebraic import affine_form
from esolangs.generation.held_walk import held_walks
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine
from esolangs.generation.projection import essential_inputs, read_at, split_chains
from esolangs.generation.raw_index import PRINT, add, chain_inputs, filled_gaps, read
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import walk_answer, walk_loop, walks
from esolangs.generation.two_counters import two_counter_lookup
from esolangs.languages.brainfuck.generator import joined
from esolangs.languages.brainfuck.lookup import (
    add_each,
    classed_lookup,
    copy_input,
    counted_lookup,
    layout,
    match_offset,
    rest,
)
from esolangs.runtime._program import Program

__all__ = ["obrainfuck"]

#: Most inputs summed at once, so that the index and its start fit a byte.
SUMMED = 7


def obrainfuck(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` after consuming all inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "," * n + ">++++++[>++++++++<-]>" + "+" * (bit == "1") + "."
    kept = essential_inputs(truth_table, n)
    programs = []
    if len(kept) == 1:
        programs.append(copy_input(kept[0], n, truth_table[-1] == "0"))
    form = affine_form(truth_table, n)
    if form is not None:
        programs.append(_parity(kept, n, form.bias))
    code = counted_lookup(read_at(truth_table, kept, n), kept, n, _counted)
    if code is not None:
        programs.append(code)
    programs += classed_lookup(truth_table, n, _counted)
    for places in filled_gaps(kept):
        if len(places) > 1:
            table = read_at(truth_table, places, n)
            programs += [walk_lookup(table, places, n, wrap=w) for w in (False, True)]
    if len(kept) >= 8:
        programs.append(two_counter_lookup(truth_table, n))
    programs += map(split_lookup, split_chains(truth_table, n))
    programs += [
        _walked_machine(found, used, n) for found, used in walks(truth_table, n)
    ]
    zero = ">++++++[<++++++++>-]<."
    held = [min(walks, key=len) for walks in held_walks(truth_table, n, flat=True)]
    programs += [walk + zero for walk in held]
    # An opening move only relabels cells on a uniform two-way tape.
    return min(map(joined, programs), key=len).lstrip("<>")


def _walked_machine(found: Machine, used: set[int], n: int) -> str:
    """Run a state machine, its block written once an input.

    A loop over the inputs would nest, which ordinal pairing breaks; the
    block of :func:`~esolangs.generation.tape_walk.walk_loop` alone
    nests only adjacent closers that all see zero, so k pairs with k as well
    as with its partner by depth.
    """
    block = walk_loop(found, flat=True)[1:-2]
    # From the byte's cell, so no opening move is stripped: "0", then the count's.
    zero = "++++++[<++++++++>-]>>>"
    # An ignored input is read into the byte's cell, three left of the count.
    blocks = (block if at in used else "<<<,>>>" for at in range(n))
    return zero + "".join(blocks) + walk_answer(found, flat=True) + "."


def _walk(stride: int) -> str:
    """Walk one stride left more than the cell holds."""
    return f"[{'<' * stride}+{'>' * stride}[-]{'<' * stride}]"


def walk_lookup(table: str, places: list[int], n: int, *, wrap: bool) -> str:
    """Look up ``table`` over the inputs ``places``.

    The first inputs walk to a gap, each of the next moves to another, and the
    last picks a row of the cell left of it.
    """
    return _walked(table, places, n, wrap=wrap)[3]


def _walked(
    table: str, places: list[int], n: int, *, wrap: bool, carried: bool = False
) -> tuple[int, int, int, str]:
    """Return where the index starts, the last cell, the stride and the text.

    ``carried`` finds input 0's byte already in the index and does not read it.
    """
    moves = max(0, len(places) - 1 - SUMMED)
    lead = len(places) - 1 - moves
    stride = 2 << moves
    pairs = [table[at : at + 2] for at in range(0, len(table), 2)]
    cells, skip, decoder = layout(pairs, wrap=wrap and not moves)
    # The chain ends whole strides past the last gap, at least one.
    strides = max(1, -(-(lead - 1) // stride))
    gaps = [b - a - 1 for a, b in zip([-1, *places], places, strict=False)]
    code = cells + ">" * (strides * stride - lead + 1)
    start = cells.count(">") + strides * stride - lead + 1
    reach = cells.count(">") + strides * stride
    # The chain opens with input 0's read, the only comma before its constant.
    chain = chain_inputs(gaps[:lead], strides - 1 - skip)
    code += chain[carried:] + _walk(stride)
    for rank, gap in zip(reversed(range(moves)), gaps[lead:], strict=False):
        code += "," * gap + read(2) + f"[-{'<' * (2 << rank)}]"
    code += "," * gaps[-1] + read(2) + "[-<->]"
    trailing = n - 1 - places[-1]
    code += ("," * trailing + "[-]") * (trailing > 0)
    return start, reach, stride, f"{code}<{decoder}>{add(48, 2)}."


def split_lookup(tables: tuple[str, ...]) -> str:
    """Look up a bit from the first inputs, then each later table by the last.

    Each lookup is laid out left of all the ones before wrote, and the one
    before's answer, left as its digit, is moved to where it would read its
    first input (:func:`~esolangs.generation.projection.split_chains`).
    """

    def stages(table: str, *, carried: bool) -> list[tuple[int, int, int, str]]:
        return _split_stage(table, len(table).bit_length() - 1, carried=carried)

    # A reach and a stride: all a lookup writes, temporaries in the margin.
    first, *later = tables
    _, reach, _, code = min(
        stages(first, carried=False), key=lambda s: 3 * s[1] + len(s[3])
    )
    for at, table in enumerate(later, 1):
        # A further table's carry crosses this one's reach three times.
        onward = 3 * (at < len(later))
        start, other, stride, text = min(
            stages(table, carried=True),
            key=lambda s: (2 + onward) * s[1] - s[0] + len(s[3]),
        )
        away = reach + other + 2 * stride + 4
        carry = away - start
        move = "<" * carry + "+" + ">" * carry
        code = f"{code[:-1]}[-{move}]{'<' * away}{text}"
        reach = other
    return code


def _split_stage(
    table: str, n: int, *, carried: bool
) -> list[tuple[int, int, int, str]]:
    """Return :func:`_walked` with and without wrapping."""
    kept = essential_inputs(table, n)
    places = kept if len(kept) > 1 else list(range(n))
    values = read_at(table, places, n)
    return [
        _walked(values, places, n, wrap=wrap, carried=carried) for wrap in (False, True)
    ]


def _sum(places: list[int], matches: list[bool]) -> str:
    """Add the raw inputs to the cell, or take them off; two cells right are zero."""
    adjacent = places[-1] - places[0] == len(places) - 1
    if len(set(matches)) > 1 or not adjacent or len(places) < 3:
        return add_each(places, matches)
    # A counter lies right of the digit; the last read ends the loop.
    move = "<+>" if matches[0] else "<->"
    code = ">>" + "+" * (len(places) - 1) + "<" + "," * (places[0] + 1)
    return f"{code}[-{move}>[<],>-]<[-{move}]<"


def _counted(
    outputs: str,
    matches: list[bool],
    places: list[int],
    n: int,
    tail: str,
    weights: list[int] | None = None,
) -> str:
    """Walk to the answer for how many inputs equal their bit of ``matches``."""
    # Empty cells at the far end are on the tape anyway; the walk takes one
    # stride more than the count.
    code = "".join("+" * int(bit) + ">>" for bit in reversed(outputs)).lstrip(">")
    total = (
        _sum(places, matches) if weights is None else add_each(places, matches, weights)
    )
    code += ">" + add(match_offset(matches, weights)) + total
    return f"{code}{rest(places, n)}{_walk(2)}<{tail}"


def _parity(places: list[int], n: int, bias: int) -> str:
    """Count the raw inputs' sum down by two, marking an even one."""
    trailing = n - 1 - places[-1]
    code = _sum(places, [True] * len(places)) + "+" * (1 - bias)
    code += ("<" + "," * trailing + ">") * (trailing > 0)
    return f"{code}[-[-]>+<]>{PRINT}"


def obrainfuck_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return obrainfuck(request.table)
