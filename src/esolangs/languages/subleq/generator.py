"""Subleq Boolean program generator: a shared tree or a projected lookup.

Hoisted reads feed direct branches: on a 0 bit the byte is tested as read,
on a 1 bit it is negated first; the shorter tree ships. Equal residuals share
one entry; constant subtrees and ignored tests disappear. O(T/n) distinct
residuals have O(n)-digit addresses. A lookup stores a bit a row or a digit
a row pair; large tables use packed chunks. A table symmetric in its
essential inputs also races a summed read (:mod:`summed_reads`); one
symmetric only within classes of inputs counts each class in its own cell
and tests them class by class (n=12, first half's count above the
second's: 661 -> 376 chars).
Unused byte-I/O branch operands are zero; literal-bearing constant cells stay.

Size:
    O(T) text, the shortest lookup or tree; n=10 random 1847: 1,356
    chars, n=10 parity: 248 chars (6 an essential input, 3 an ignored one
    and 3 a change of output by count, in cells). Constants use 7n+7 chars
    and n+1 commands; written bits are loaded-image bits + 4 + bl(3n+3) + bl(n).
"""

from functools import partial

from esolangs.generation.branch_decoder import hoisted_tree
from esolangs.generation.helpers import _validate_truth_table, in_input_order
from esolangs.generation.lookup import constant_output
from esolangs.generation.packed_decoder import _packed_nonconstant, _sbleq_constant
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.summed_reads import subleq_classed, subleq_summed
from esolangs.runtime._program import Program


def subleq(truth_table: str) -> str:
    """Emit the shortest tree, lookup or summed read; constants read and print."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _sbleq_constant(n, bit, direct=True)
    lookup = _packed_nonconstant(truth_table, n, direct=True, race_bits=True)
    trees = (
        in_input_order(truth_table, partial(_subleq_shared, flip=flip))
        for flip in (False, True)
    )
    summed = subleq_summed(truth_table, n) or subleq_classed(truth_table, n)
    return min(lookup, *trees, *([summed] if summed else []), key=len)


def _subleq_shared(table: str, perm: tuple[int, ...], *, flip: bool = False) -> str:
    """Fold constants and equal halves; emit each residual once."""
    return hoisted_tree(table, perm, direct=True, flip=flip)


def subleq_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return subleq(request.table)
