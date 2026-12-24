"""The bank witness and the longest decision path answer."""

import pytest

from esolangs.generation.decision import DecisionLayers
from esolangs.languages.brainif.generator import _dag_source, brainif
from esolangs.languages.brainif.interpreter import _Machine
from esolangs.languages.brainif.tests.resource_witnesses import (
    _longest_path,
    size_witness,
)
from esolangs.runtime.io import ScriptedIO


def test_bank_witness_answers(subtests: pytest.Subtests) -> None:
    for n in [8, 9, 12, 13, 16]:
        with subtests.test(n=n):
            table = size_witness(n)
            source = brainif(table)
            lines = source.splitlines()
            for row in (0, len(table) // 3, len(table) - 1):
                stream = ScriptedIO(f"{row:0{n}b}")
                vm = _Machine(lines, stream)
                while not vm.halted:
                    vm.step()
                assert stream.getvalue() == table[row]
                assert stream.progress() == n


def test_longest_dag_from_compact_witness(
    subtests: pytest.Subtests, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Four blocks a layer are few states, which the walk ships.
    monkeypatch.setattr("esolangs.languages.brainif.generator.walk", lambda *_: None)
    for n in [8, 16, 32, 42, 64, 128]:
        with subtests.test(n=n):
            # _longest_path expands four blocks A,B,C,D to AB, CD, AC, CC.
            # Their first-occurrence order stays A,B,C,D at every lower layer.
            layers = (
                {0: (0, 1)},
                {0: (0, 1), 1: (2, 3)},
                *({0: (0, 1), 1: (2, 3), 2: (0, 2), 3: (2, 2)} for _ in range(n - 3)),
                {0: (0, 0), 1: (0, 1), 2: (1, 0), 3: (1, 1)},
            )
            code = _dag_source(
                DecisionLayers(0, layers), [0] * n, or_family=False, trailing=0
            )
            if n <= 16:
                assert code == brainif(_longest_path(n))
            stream = ScriptedIO("1" * n)
            vm = _Machine(code.splitlines(), stream)
            steps = 0
            while not vm.halted:
                vm.step()
                steps += 1
            assert stream.getvalue() == "0"
            assert stream.progress() == n
            assert steps == 4 * n + 49
