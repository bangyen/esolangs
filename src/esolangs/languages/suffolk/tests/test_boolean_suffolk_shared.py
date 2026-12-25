"""Negation, the halved sweep and the shipped program over ignored inputs."""

import pytest

from esolangs.languages.suffolk import generator as boolean
from esolangs.languages.suffolk.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO


def test_nor_cancels_the_targets_old_value(subtests: pytest.Subtests) -> None:
    for bit in (0, 1):
        for target in (0, 1, 48):
            with subtests.test(bit=bit, target=target):
                code = boolean._nor(1, 0)
                machine = _Machine(code, ScriptedIO(""))
                machine.state = (0, 0, 0, (bit, target))
                for _ in code:
                    machine.step()
                assert machine.tape[1] == 1 - bit
