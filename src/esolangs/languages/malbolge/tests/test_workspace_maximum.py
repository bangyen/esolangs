"""Bound all nonconstant templates below a measured constant footprint."""

import pytest

from esolangs.languages.malbolge.generator import malbolge
from esolangs.languages.malbolge.generator.digits import _digits, _digits_program
from esolangs.languages.malbolge.interpreter import _WORDS, _initial_memory
from esolangs.languages.malbolge.proof_formulas import (
    _main,
    execution_terms,
    workspace_terms,
    worst_execution_terms,
)
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.vm import make_vm
from scripts.benchmark import WrittenState
from tests.proofs.deep.execution import run_to_answer


def _nonconstant_cap(n: int) -> int:
    # Three 16-bit registers, the stop flag and input cursor. Each command
    # encrypts at most one printable glyph (+1 bit); a data write adds <=16.
    registers = 49 + n.bit_length()
    if n == 17:
        return 7 * _WORDS + 17 * worst_execution_terms(n, "")["M"] + registers
    source = _digits_program("10" * (1 << (n - 1)), n)
    size = len(source)
    tail = 16 * (_WORDS - size)
    if n <= 14:
        # All tables share the last two glyphs that seed the recurrence.
        assert max(_digits(n).tables) < size - 2
        tail = sum(word.bit_length() or 1 for word in _initial_memory(source)[size:])
    # The template fixes the prefix and its number of data writes. Charge
    # every remaining stub command both writes, independently of the label.
    prefix, writes, _ = _main(source)
    stub = execution_terms(n, source)["J"]
    return 7 * size + tail + prefix + 16 * writes + 17 * stub + registers


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 2, 8, 17])
def test_workspace_maximum(n: int) -> None:
    """Constant one reaches the ceiling, above every nonconstant template."""
    bound = workspace_terms(n, "")["K"]
    assert _nonconstant_cap(n) < bound
    machine = make_vm("Malbolge", malbolge("1" * (1 << n)), stdin="1" * n)
    written = WrittenState(_capture_workspace(machine))
    assert run_to_answer(machine, sample=written.sample) is not None
    assert machine.output == "1"
    assert written.bits == bound
