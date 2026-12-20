"""The full word cycle wins the size race and reaches the bank's resource peaks."""

import pytest

from esolangs.generation.decision import DecisionLayers, saturated_residual_levels
from esolangs.languages.brainif.generator import _dag_source, brainif
from esolangs.languages.brainif.interpreter import _Machine
from esolangs.languages.brainif.proof_formulas import (
    _digits,
    _layout,
    _stride_digits,
    bank_price,
    execution_terms,
    workspace_terms,
)
from esolangs.languages.brainif.tests.resource_witnesses import (
    _longest_path,
    size_witness,
)
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState


def _cycle_dag_lower(n: int) -> int:
    height = saturated_residual_levels(n)
    children = 1 << (1 << height)
    pairs = 1 << (n - height - 1)
    nodes = 2 * pairs - 1 + sum(1 << (1 << j) for j in range(1, height + 1))
    lower = 28 * nodes - 17 + 805
    lower += 12 * (pairs - 1) + _stride_digits(1, 2, pairs - 1)
    lower += 12 * max(pairs, 2 * pairs - children)
    multiplicity = 2 * pairs // children
    if multiplicity == 1:
        lower += _stride_digits(1, 2, pairs)
    else:
        lower += (multiplicity - 1) * _stride_digits(1, 2, children)
    for j in range(1, height + 1):
        halves = 1 << (1 << (j - 1))
        lower += (2 * halves - 2) * (12 * halves + _stride_digits(1, 2, halves))
    return lower


def _bank_upper(n: int) -> int:
    layout = _layout(n)
    q, groups = 1 << layout.selector, layout.groups
    pc = _digits(layout.end)
    target = _digits(layout.select_start)
    # Fixed outputs and selector, prefix forks and leaves, then all suffix blocks.
    fixed = 1000 + 3 * pc + q * (40 + pc + 44 + pc) + 15 * q * (q - 1) // 2
    prefix = groups * (57 + pc) + q * groups * (11 + target)
    words = sum(1 << (1 << j) for j in range(1, layout.suffix + 1))
    return fixed + prefix + words * (24 + 11 * q + 2 * target)


@pytest.mark.medium
def test_cycle_wins_size_race() -> None:
    for n in range(8, 1025):
        upper = bank_price(n) if n < 64 else _bank_upper(n)
        assert _cycle_dag_lower(n) > upper, n


@pytest.mark.parametrize("n", [8, 9, 12, 13, 16])
def test_bank_witness_peaks(n: int) -> None:
    table = size_witness(n)
    source = brainif(table)
    assert len(source) == bank_price(n)
    lines = source.splitlines()
    for row in (0, len(table) // 3, len(table) - 1):
        stream = ScriptedIO(f"{row:0{n}b}")
        vm = _Machine(lines, stream)
        written = WrittenState(vm.workspace_snapshot())
        steps = 0
        while not vm.halted:
            vm.step()
            written.sample(vm.workspace_snapshot())
            steps += 1
        assert stream.getvalue() == table[row]
        assert stream.progress() == n
        if row == len(table) - 1:
            assert steps == execution_terms(n, "")["E"]
            # At 13 inputs the other raced bank, full, has one more cursor bit.
            assert written.bits == workspace_terms(n, "")["V"] - (n == 13)


@pytest.mark.parametrize("n", [8, 16, 32, 42, 64, 128])
def test_longest_dag_from_compact_witness(n: int) -> None:
    # _longest_path expands four blocks A,B,C,D to AB, CD, AC, CC.
    # Their first-occurrence order stays A,B,C,D at every lower layer.
    layers = (
        {0: (0, 1)},
        {0: (0, 1), 1: (2, 3)},
        *({0: (0, 1), 1: (2, 3), 2: (0, 2), 3: (2, 2)} for _ in range(n - 3)),
        {0: (0, 0), 1: (0, 1), 2: (1, 0), 3: (1, 1)},
    )
    code = _dag_source(DecisionLayers(0, layers), [0] * n, or_family=False, trailing=0)
    if n <= 16:
        assert code == brainif(_longest_path(n))
    assert len(code) < 12 * (1 << (n - _layout(n).suffix)) or n == 8
    stream = ScriptedIO("1" * n)
    vm = _Machine(code.splitlines(), stream)
    steps = 0
    while not vm.halted:
        vm.step()
        steps += 1
    assert stream.getvalue() == "0"
    assert stream.progress() == n
    assert steps == 4 * n + 49
    # Wide selectors take longer in between (brainif-banks.md).
    assert (steps == execution_terms(n, "")["E"]) == (n in (42, 128))
