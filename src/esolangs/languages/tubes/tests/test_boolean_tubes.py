"""Tubes generator: the shared-subtable diagram route."""

import pytest

import esolangs
from esolangs.generation.grid import grid_area
from esolangs.languages.tubes.tests.resource_witnesses import (
    _workspace_attainer,
    sparse_workspace_attainer,
)
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.vm import make_vm
from scripts.benchmark import WrittenState
from tests.proofs.deep.execution import run_to_answer
from tests.proofs.workspace import FORMULAS
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import evaluate_generated
from tests.support.witness_tables import row_bits


def _narrow(n: int) -> str:
    """Two subtables a level, (a, b) -> (a + b, a + a): every input essential."""
    a, b = "01", "11"
    for _ in range(n - 1):
        a, b = a + b, a + a
    return a


def test_the_diagram_shares_subtables() -> None:
    """A narrow table's diagram ships at 192 cells, its lookup 1,284."""
    table = _narrow(8)
    program = esolangs.generate("Tubes", table)
    assert isinstance(program, esolangs.ProgramArtifact)
    assert grid_area(str(program.source)) == 192
    assert evaluate_generated("Tubes", table) == table
    assert_analysis_complement("Tubes", "subtree_ids", "01")
    _check_spatial_tree()


def _check_spatial_tree() -> None:
    from random import Random

    from esolangs.languages.tubes.generator import _spatial_tree
    from esolangs.languages.tubes.interpreter import run
    from esolangs.runtime.io import ScriptedIO

    n = 6
    table = f"{Random(1847).getrandbits(1 << n):0{1 << n}b}"
    source = _spatial_tree(table, n)
    for row, bit in enumerate(table):
        stdin = esolangs.encode_inputs("Tubes", list(map(int, f"{row:0{n}b}")))
        io = ScriptedIO(stdin)
        run(source, io)
        assert io.getvalue() == bit


@pytest.mark.medium
def test_workspace_formula_attained_beyond_the_corpus() -> None:
    """Input 01...1 reaches the workspace formula past the measured arities."""
    formula, _, _ = FORMULAS["Tubes"]
    for n in (11, 12, 13, 14):
        table = _workspace_attainer(n) if n <= 12 else sparse_workspace_attainer(n)
        program = esolangs.generate("Tubes", table)
        row = (1 << (n - 1)) - 1
        bits = esolangs.encode_inputs("Tubes", row_bits(row, n), truth_table=table)
        machine = make_vm("Tubes", program, stdin=bits)
        state = WrittenState(_capture_workspace(machine))
        run_to_answer(machine, sample=state.sample)
        assert state.bits == formula(n, program.source), n
