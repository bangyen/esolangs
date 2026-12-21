"""Malbolge Boolean program generator for up to seventeen inputs.

``malbolge(truth_table)`` reads one ``0``/``1`` character per input. Through
sixteen inputs, the first ``n - 1`` bits fold positionally into a readout word,
three bits per two-trit digit (:mod:`esolangs.languages.malbolge.generator.digits`), so
every row pair owns a distinct table cell; that cell holds a source
character naming the answer as a function of the last input, which the
answer stub reads. For nonconstants the whole source is the program: constants,
labels and stubs are all source characters, so there is no initializer.
Fewer than sixteen inputs hold the unused reads at ``'0'``, so every
arity's cells are a subset of sixteen's and one placement serves all, but
for seven to nine inputs, whose tables start higher with the second group
from the top held at ``'1'``, leaving lanes 31-34 for the stubs; up to
fifteen the tables sit low enough that the source stops at its highest live
cell.  Up to eleven the hubs sit on walked cells below the code and the
stubs at lane midpoints below the tables.
Seventeen inputs use the packed decoder: a shared spill word supplies the
fourth answer for each triple.

Size:
    n=8 random 1847: 8,497 chars; 9,503 at n=1..3; 8,387 at n=7, 8,742 at n=9.
    n=10 random 1847: 10,200 chars, shared with n=11.
    Nonconstants use 11,997 at n=12, 15,260 at n=13, 21,831 at n=14,
    52,480 at n=15, and 59,049 from n=16. Constants use 88/86 chars for zero/one.
    n=17 random 68002: 59,049 chars. Packed programs take at most 9,075 commands.

Raises:
    GeneratorCapError: past seventeen inputs.

Decisions:
    Constants read every input before building and printing ASCII 48/49.
"""

from __future__ import annotations

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import wrap_chars
from esolangs.languages.malbolge.descriptor import check_arity
from esolangs.runtime._program import Program

from .constant import _constant_program
from .digits import _DIGITS_N, _digits_program


def malbolge(truth_table: str) -> str:
    """Return a Malbolge program computing the table through seventeen inputs."""
    n = _validate_truth_table(truth_table)
    check_arity(n)
    if (constant := constant_output(truth_table)) is not None:
        return _constant_program(n, int(constant))
    if n > _DIGITS_N:
        from .packed import _packed_program

        return _packed_program(truth_table)
    return _digits_program(truth_table, n)


def malbolge_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return malbolge(request.table)
