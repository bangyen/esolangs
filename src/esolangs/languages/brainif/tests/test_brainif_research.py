"""Executed controls for BrainIf's research track: residual DAG and selection."""

import random
from unittest.mock import patch

import pytest

from esolangs.generation.decision import decision_layers
from esolangs.languages.brainif import generator
from esolangs.languages.brainif.generator import _shared_tree, brainif
from esolangs.languages.brainif.interpreter import _Machine as BrainIf
from esolangs.runtime.io import ScriptedIO
from tests.support.event_io import count_steps
from tests.support.generator_support import evaluate_generated


def test_residual_dag_worst_case_width_and_size() -> None:
    for n in range(4, 17):
        r = 0
        while 2 ** (r + 1) + r + 1 <= n:
            r += 1
        width = 2 ** (r + 1)
        table = "".join(format(i, f"0{width}b") for i in range(2**n // width))
        layers = decision_layers(table).children[::-1]
        assert len(layers[r]) == 2**n // width
        assert 2**n / (2 * n) <= len(layers[r])
        assert sum(map(len, layers)) <= 12 * 2**n / n


@pytest.mark.medium
def test_three_input_sizes_and_steps_are_pinned() -> None:
    rng = random.Random(20261002)
    size = steps = 0
    for n in range(1, 7):
        tables = (
            [format(i, f"0{1 << n}b") for i in range(1 << (1 << n))]
            if n <= 3
            else [
                "0" * (1 << n),
                "1" * (1 << n),
                "".join(str(i.bit_count() % 2) for i in range(1 << n)),
                *("".join(rng.choice("01") for _ in range(1 << n)) for _ in range(4)),
            ]
        )
        for table in tables:
            code = brainif(table)
            total = 0
            for row in range(1 << n):
                io = ScriptedIO("".join(format(row, f"0{n}b")))
                machine = BrainIf(code.splitlines(), io)
                total += count_steps(machine, 10000)
                assert io.getvalue() == table[row]
                assert io.reads == n
            if n == 3:
                size += len(code)
                steps += total
    assert (size, steps) == (193_079, 66_106)


@pytest.mark.medium
def test_shared_tree_forgets_the_previous_input_before_reuse() -> None:
    code = _shared_tree("00011011").splitlines()
    for row in range(8):
        io = ScriptedIO("".join(format(row, "03b")))
        machine = BrainIf(code, io)
        boundaries = []
        steps = 0
        while not machine.halted:
            if code[machine.ip] == "if 49 input":
                boundaries.append((machine.ptr, machine.tape))
            machine.step()
            steps += 1
        assert boundaries == [(0, (49,)), (0, (49,))]
        assert steps <= 4 * 3 + 50

    assert generator.decision_layers is decision_layers
    with patch.object(
        generator,
        "decision_layers",
        side_effect=lambda table: decision_layers(
            table.translate(str.maketrans("01", "10"))
        ),
    ) as corrupted:
        # Parity answers 0 to all ones, so it keeps the diagram.
        assert evaluate_generated("BrainIf", "0110") == "1001"
        assert corrupted.called
