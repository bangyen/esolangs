"""Attainment and competing path shapes for Bleh's written-state bound."""

import pytest

from checks.certification.resource_evidence import resource_bounds
from esolangs.generation.decision import decision_layers
from esolangs.languages.bleh import generator
from esolangs.languages.bleh.interpreter import _Machine
from esolangs.languages.bleh.tests.formulas import (
    diagram_terms,
    largest_node_ids,
    workspace_witness,
)
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import measure_run


def _retained_path(n: int) -> str:
    """Keep the named all-one path; the machine never evaluates its zero arms."""
    labels = [generator._name(node, depth) for depth, node in largest_node_ids(n)][::-1]
    code = [generator._HEADER, f"main:={labels[0]} 2();"]
    for depth, label in enumerate(labels):
        one = f"{labels[depth + 1]} 2()" if depth + 1 < n else 'a::print"0"'
        code.append(f'{label}:"0"=a::print"1":"1"={one};')
    return "".join(code)


@pytest.mark.medium
@pytest.mark.parametrize("n", [3, 5, 6, 10, 12, 16])
def test_witness_reaches_every_largest_id(n: int) -> None:
    table = workspace_witness(n)
    diagram = decision_layers(table)
    node = diagram.root
    for depth, largest in reversed(list(largest_node_ids(n))):
        layer = diagram.children[depth]
        assert node == max(layer) == largest
        zero, node = layer[node]
        assert zero != node

    source = generator._diagram(table, n)
    full = _Machine(source, ReadFirstIO("1" * n, expected=n))
    part = _Machine(_retained_path(n), ReadFirstIO("1" * n, expected=n))
    while not full.halted:
        assert full.workspace_snapshot() == part.workspace_snapshot()
        full.step()
        part.step()
    assert part.halted
    assert full.workspace_snapshot() == part.workspace_snapshot()
    assert full.io.getvalue() == part.io.getvalue() == table[-1]


@pytest.mark.parametrize("n", [32, 55, 80, 96, 128, 160])
def test_long_alias_workspace(n: int) -> None:
    source = _retained_path(n)
    io = ReadFirstIO("1" * n, expected=n)
    machine = _Machine(source, io)
    _, written = measure_run(machine, limit=17 * n + 5)
    assert machine.halted
    assert io.getvalue() == "0"
    assert io.reads == n
    terms = diagram_terms(n)
    addresses = sum(max(1, a.bit_length()) for a in range(2 * n))
    base = 128 * n + addresses + (2 * n).bit_length() + n.bit_length()
    assert written.bits == base + terms["V"] + terms["K"]
    assert written.bits <= resource_bounds("Bleh")["workspace"].formula(n, source)


def test_skipped_read_pays_for_its_statement_frame() -> None:
    for n in range(1, 128):
        terms = diagram_terms(n)
        control, continuation = terms["V"], terms["K"]
        address = (2 * n).bit_length()
        constant_name = 8 * (1 + len(str(n - 1)))
        extra_control = max(136, control + 8, constant_name + 16) - control
        extra_stack = (
            max(continuation + 16, 146 + 2 * address, constant_name + 26 + 2 * address)
            - continuation
        )
        assert extra_control + extra_stack <= 64 + (2 * n - 1).bit_length()
