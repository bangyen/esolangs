"""Retrograde VM, wrapped serialization and exact step witnesses."""

import pytest

import esolangs
from esolangs.debugger import make_vm
from esolangs.languages.retrograde.tests.test_boolean_retrograde import (
    check_boolean_tables,
)
from esolangs.languages.retrograde.tests.test_retrograde import (
    check_instruction_semantics,
)


@pytest.mark.medium
def test_language_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    """Opcode directions, Boolean rows, serialization and step witnesses."""
    check_instruction_semantics(monkeypatch)
    check_boolean_tables()
    language = esolangs.Language("Retrograde")
    for n in range(1, 9):
        table = "0" * ((1 << n) - 1) + "1"
        template = language.generate(table, width=1)
        template = language.from_json(language.to_json(template))
        source = language.instantiate(template, (1,) * n)
        vm = make_vm(language.name, source)
        steps = 0
        for _ in range(25 * n + 11):
            if vm.halted:
                break
            vm.step()
            steps += 1
        assert vm.halted
        # The shift west, the tree run, back and forward again, then the walk
        # east clearing each cell to the copy on the origin.
        assert steps == 25 * n + 10
        assert vm.ptr == 0
        assert esolangs.read_answer("Retrograde", vm.output) == "1"
