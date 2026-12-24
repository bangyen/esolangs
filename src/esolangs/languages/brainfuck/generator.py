"""brainfuck Boolean program generator: a walk over the laid-out table.

Most tables are laid out two rows a cell, and a walk spends the input index
to reach one; ignored inputs inside may be indexed too.  Inputs are summed as
raw digit bytes and the excess taken off at once.  Symmetric and one-row
tables walk over counts of ones instead, the complement's counts under a
flipped print racing them (NAND 110 to 95 at n=8), a lone input is printed as read,
and affine ones test whether the inputs' sum is odd (:mod:`.lookup`).  Inputs
the table cannot tell apart otherwise share a weight, and the walk is over a
count a class ([ablations.class_weights]).  Where the
leading inputs leave only two tables, one lookup finds which and a second,
left of it, reads that bit first, and so on down a chain (three random
5-input tables xored: 1,513 -> 1,033 chars).  A table that
at most 127 states answer races a loop over the inputs (:func:`_walked`; two
adjacent ones at n=12: 570 -> 129 chars), and one over inputs already read, their
halves in step (:mod:`~esolangs.generation.held_walk`; two 6-bit numbers
sharing a bit: 1,154 -> 191 chars).  From
eight inputs one chunk of cells rewritten between two counters also races,
for tables whose chunks resemble their neighbours
(:mod:`esolangs.generation.two_counters`).

Few rows may suit a flag tree: input bits sit at cells ``2i`` with flags at
``2i+1``; zero arms omit their flag and body, equal halves merge, and
repeated residuals use one unused flag per level and emit once in depth order.
The tree of the complement with a complementing print races it.

Size:
    O(T) for dense tables, O(n) for symmetric and affine ones; n=10 parity:
    58 chars, n=12 parity: 60 chars, n=10 and: 80 chars,
    n=10 random 1847: 1,414 chars. Constants: n+22+b chars,
    n+82+b commands and 16+bl(n+22+b)+bl(n) written bits, b the answer.
"""

from esolangs.generation.algebraic import affine_form
from esolangs.generation.held_walk import held_walks
from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
    in_input_order,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine
from esolangs.generation.projection import essential_inputs, read_at, split_chains
from esolangs.generation.raw_index import PRINT, add, filled_gaps
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.shared_flag import flag_tree_body, shared_flag_tree
from esolangs.generation.tape_walk import walk_answer, walk_passes, walks
from esolangs.generation.two_counters import two_counter_lookup
from esolangs.languages.brainfuck.lookup import (
    classed_lookup,
    copy_input,
    counted,
    counted_lookup,
    lookups,
    parity_lookup,
    split_lookup,
)
from esolangs.runtime._program import Program

__all__ = ["brainfuck"]

_RIGHT, _LEFT = ">", "<"


def brainfuck(truth_table: str) -> str:
    """Return a compact program, consuming every input unconditionally."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "," * n + ">++++++[>++++++++<-]>" + "+" * (bit == "1") + "."
    programs = [
        in_input_order(truth_table, _bf_ordered),
        in_input_order(truth_table.translate(_COMPLEMENT), _flipped_ordered),
    ]
    kept = essential_inputs(truth_table, n)
    table = read_at(truth_table, kept, n)
    form = affine_form(truth_table, n)
    if len(kept) == 1:
        programs.append(copy_input(kept[0], n, table == "10"))
    if form is not None:
        programs.append(parity_lookup(kept, n, form.bias))
    if (code := counted_lookup(table, kept, n, counted)) is not None:
        programs.append(code)
    programs += classed_lookup(truth_table, n, counted)
    for places in filled_gaps(kept):
        programs += lookups(read_at(truth_table, places, n), places, n)
    if len(kept) >= 8:
        programs.append(two_counter_lookup(truth_table, n))
    programs += map(split_lookup, split_chains(truth_table, n))
    programs += [_walked(found, used, n) for found, used in walks(truth_table, n)]
    # The answer's "0" is built last, past the bytes.
    held = [min(walks, key=len) for walks in held_walks(truth_table, n)]
    programs += [f"{walk}{_ZERO}." for walk in held]
    return min(map(joined, programs), key=len)


#: Add "0" to a cell, by way of the zero cell past it.
_ZERO = ">++++++[<++++++++>-]<"


def _walked(found: Machine, used: set[int], n: int) -> str:
    """Run a state machine, one loop pass an input.

    The cells are :func:`~esolangs.generation.tape_walk.walk_loop`'s; ``"0"``
    is built from the byte's cell and the counts are written out.
    """
    zero = "++++++[<++++++++>-]>>>"
    return zero + walk_passes(found, used, n) + walk_answer(found) + "."


def joined(code: str) -> str:
    """Drop the moves that undo each other where two parts meet."""
    while (shorter := code.replace("<>", "").replace("><", "")) != code:
        code = shorter
    return code


_COMPLEMENT = str.maketrans("01", "10")

#: Print the result bit; the flipped tail prints ``49 - r`` from the cell
#: above, so a tree built for the complement table prints the table.
_FLIPPED = ">" + add(_ASCII_ZERO + 1) + "<[->-<]>."


def _bf_ordered(truth_table: str, perm: tuple[int, ...]) -> str:
    """Emit a permuted table; node i tests cell 2*perm[i], reads stay ordered."""
    return _tree_for(truth_table, perm, PRINT)


def _flipped_ordered(complement: str, perm: tuple[int, ...]) -> str:
    """Emit the tree of a complemented table, whose print restores the polarity."""
    return _tree_for(complement, perm, _FLIPPED)


def bits_forms(n: int) -> list[str]:
    """Every way :func:`_bits` reads: 6, 8, 12 or 16 passes, each dividing 48."""
    back = "<" * (2 * n - 1)
    return [
        ">>".join("," * n)
        + f">{'+' * passes}["
        + "<"
        + "<<".join(["-" * (_ASCII_ZERO // passes)] * n)
        + f"{back.replace('<', '>')}-]<"
        for passes in (6, 8, 12, 16)
    ]


def _bits(n: int) -> str:
    """Read every input to its cell ``2i`` and reduce all to bits in passes.

    The counter is the last flag, left zero; the head ends on the last bit.
    """
    return min(bits_forms(n), key=len)


def _tree_for(truth_table: str, perm: tuple[int, ...], tail: str) -> str:
    """Emit a tree whose result cell ``2n`` is printed by ``tail``."""
    n = _validate_truth_table(truth_table)
    start, result = 2 * n - 2, 2 * n
    # Canonical zero arms share the deferred body's emitter. The byte dialect
    # supplies the inverse guard ([ablations.zero_arms]).
    body, _ = flag_tree_body(truth_table, perm, start, result, fold_zero=True)
    shared = shared_flag_tree(truth_table, perm, start, result)
    if shared is not None:
        body = min(body, shared[0], key=len)
    return _bits(n) + body + tail


def brainfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return brainfuck(request.table)
