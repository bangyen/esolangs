"""Native extrema across counted profiles and at address-width transitions."""

from functools import cache

import pytest

from esolangs.languages.monotonic_boolfuck.generator import monotonic_boolfuck
from esolangs.languages.monotonic_boolfuck.interpreter import _Machine
from esolangs.languages.monotonic_boolfuck.proof_formulas import workspace_terms
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState

from .size_certificate import (
    TWENTY_ONE_SHARED_GROUPS,
    TWENTY_TWO_SHARED_GROUPS,
    check_compiled_shared_budgets,
    check_twenty_one_shared_budget,
    check_twenty_two_shared_budget,
)


def _measure(source: str, n: int, row: int, bit: str) -> tuple[int, int]:
    stream = ScriptedIO(f"{row:0{n}b}")
    machine = _Machine(source, stream)
    written = WrittenState(machine.workspace_snapshot())
    steps = 0
    while not machine.halted:
        machine.step()
        written.sample(machine.workspace_snapshot())
        steps += 1
    assert stream.getvalue() == bit
    assert stream.progress() == n
    return steps, written.bits


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_small_profiles(n: int) -> None:
    rows = 1 << n
    sizes, runs, spaces = [], [], []
    width = rows if n <= 2 else n + 1
    for value in range(1 << width):
        outputs = f"{value:0{width}b}"
        table = (
            outputs
            if n <= 2
            else "".join(outputs[row.bit_count()] for row in range(rows))
        )
        source = monotonic_boolfuck(table)
        sizes.append(len(source))
        for row, bit in enumerate(table):
            steps, bits = _measure(source, n, row, bit)
            runs.append(steps)
            spaces.append(bits)
    if n <= 2:
        assert max(sizes) == (37, 85)[n - 1]
    assert max(runs) == (34, 55, 145, 208)[n - 1]
    assert max(spaces) == (25, 31, 142, 222)[n - 1]


@pytest.mark.parametrize("n", [5, 7, 8, 11, 16])
def test_joint_workspace_and_command_witness(n: int) -> None:
    if n == 11:
        assert _shared_size_ceiling(11, 83) == 54105
        assert _shared_size_ceiling(12, 104) == 107500
    table = "".join("0" if row.bit_count() == n - 1 else "1" for row in range(1 << n))
    source = monotonic_boolfuck(table)
    assert len(source) == 5 * n**2 + 27 * n + 16
    assert _measure(source, n, len(table) - 1, "1") == (
        len(source) + n,
        workspace_terms(n, "")["V"],
    )


@pytest.mark.medium
@pytest.mark.parametrize(
    "n",
    [
        13,
        14,
        pytest.param(15, marks=pytest.mark.slow),
        pytest.param(16, marks=pytest.mark.slow),
        pytest.param(17, marks=pytest.mark.slow),
        pytest.param(18, marks=pytest.mark.slow),
        pytest.param(19, marks=pytest.mark.slow),
        pytest.param(20, marks=pytest.mark.slow),
        21,
        pytest.param(22, marks=pytest.mark.slow),
        pytest.param(23, marks=pytest.mark.slow),
        pytest.param(24, marks=pytest.mark.slow),
    ],
)
def test_large_input_size_bound(n: int) -> None:
    from .resource_witnesses import resource_tables
    from .size_certificate import check_size_bound

    assert len(monotonic_boolfuck(resource_tables(n)[-1])) == check_size_bound(n)


@pytest.mark.slow
@pytest.mark.parametrize(("minimum", "budget"), TWENTY_ONE_SHARED_GROUPS)
def test_twenty_one_shared_size_bound(minimum: int, budget: int) -> None:
    check_twenty_one_shared_budget(minimum, budget)


@pytest.mark.slow
@pytest.mark.parametrize(("minimum", "budget"), TWENTY_TWO_SHARED_GROUPS)
def test_twenty_two_shared_size_bound(minimum: int, budget: int) -> None:
    check_twenty_two_shared_budget(minimum, budget)


@pytest.mark.slow
@pytest.mark.parametrize("n", [23, 24])
def test_compiled_shared_size_bound(n: int) -> None:
    check_compiled_shared_budgets(n)


def _shared_size_ceiling(n: int, loss: int) -> int:
    """Price potentially longer trees without ranging over truth tables."""
    maximum = 0
    for defects in range(loss // 7 + 1):
        width = defects + 2
        padding = width + 3
        sizes = {1: 0}
        for depth in range(1, n + 1):
            cap = {
                n - 2: min(16, 6 + (loss - 7 * defects) // 10),
                n - 1: 4,
                n: 2,
            }.get(depth, 1 << depth)
            next_sizes: dict[int, int] = {}
            for parents, size in sizes.items():
                stride = parents + padding
                fixed = (
                    parents * (stride + 1)
                    + parents * (19 - 2 * parents)
                    + (2 * stride - 1) * parents * (parents + 1) // 2
                )
                for children in range(1, min(2 * parents, cap, width) + 1):
                    if depth < n - 1:
                        targets = _shared_target_sum(parents, children, defects)
                    elif depth == n - 1:
                        targets = children * (children - 1) // 2
                        targets += (2 * parents - children) * (children - 1)
                    else:
                        targets = min(4, 2 * parents)
                    if targets >= 0:
                        charge = fixed + targets * (children + padding)
                        next_sizes[children] = max(
                            next_sizes.get(children, 0), size + charge
                        )
            sizes = next_sizes
        # One extra answer stride, two moves, three set cells and eleven output.
        maximum = max(maximum, sizes[2] + padding + 18)
    return maximum


@cache
def _shared_target_sum(parents: int, children: int, defects: int) -> int:
    """Bound the sum using clean-state introduction and defect multiplicity."""
    maximum = -1
    for clean in range(3):
        if not 0 <= parents - clean <= defects:
            continue
        for next_clean in range(3):
            if not 0 <= children - next_clean <= defects or (clean and next_clean != 2):
                continue
            for targets in range(
                max(parents - clean, children - next_clean),
                min(defects, 2 * (parents - clean)) + 1,
            ):
                repeat_defects = targets - (children - next_clean)
                repeat_clean = 2 * parents - targets - next_clean
                if repeat_clean < 0 or (not next_clean and repeat_clean):
                    continue
                double = targets - (parents - clean)
                first = min(children - 1, 2 * double + 1)
                if next_clean < 2:
                    clean_sum = repeat_clean * first
                else:
                    clean_sum = _two_clean_targets(
                        children, repeat_clean, clean, double
                    )
                    if clean_sum < 0:
                        continue
                maximum = max(maximum, repeat_defects * (children - 1) + clean_sum)
    if maximum < 0:
        return maximum
    return maximum + children * (children - 1) // 2


def _two_clean_targets(children: int, repeats: int, clean: int, double: int) -> int:
    maximum = -1
    for second in range(1, children):
        low = max(0, clean - 1, second - 3 - 2 * double + clean)
        if low <= repeats:
            first = min(second - 1, 2 * double + 1)
            maximum = max(maximum, low * first + (repeats - low) * second)
    return maximum
