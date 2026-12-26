"""Malbolge Boolean program generator for up to seventeen inputs.

``malbolge(truth_table)`` reads one ``0``/``1`` character per input. Through
sixteen inputs, the first ``n - 1`` bits fold positionally into a readout word,
three bits per two-trit digit (:mod:`esolangs.languages.malbolge.generator.digits`), so
every row pair owns a distinct table cell; that cell holds a source
character naming the answer as a function of the last input, and source characters
alone lead from it to one of four answer cells
(:mod:`esolangs.languages.malbolge.generator.pointers`). For nonconstants the whole
source is the program: nothing but the constants and the input's words is written.
The code runs around the table, jumping past it, and each arity takes the table that
gives the shortest program.  Seventeen inputs use the packed decoder: a shared
spill word supplies the fourth answer for each triple.

Size:
    n=8 random 1847: 1,274 chars, shared by every nonconstant table of the arity.
    n=10 random 1847: 1,896 chars, shared too.
    Nonconstants use 2,836 at n=11, 4,375 at n=12, 7,185 at n=13, 13,605 at n=14,
    32,806 at n=15 and 59,041 at n=16. Constants use 88/86 chars for zero/one.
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
