"""ROTfuck through the shared API and machinery."""

import pytest

import esolangs
from esolangs import run
from esolangs.vm import complete_vm, make_vm


@pytest.mark.parametrize(
    "isolated", [False, pytest.param(True, marks=pytest.mark.medium)]
)
def test_rotfuck_rotation_reaches_every_execution_path(isolated) -> None:
    """The wiki cat ``,[`` echoes; the prose's ``,,`` does not."""
    api = esolangs.Language("Rotfuck")
    assert run("ROTfuck", ",[", stdin="x", isolated=isolated).unwrap().output == "x"
    assert complete_vm(make_vm("ROTfuck", ",[", stdin="x"), 100) == "x"
    assert complete_vm(make_vm("ROTfuck", ",,", stdin="x"), 100) == ""
    generated = esolangs.generate("ROTfuck", "01")
    for bit in "01":
        output = run("ROTfuck", generated, stdin=bit, isolated=isolated).unwrap().output
        assert output == bit

    prepared = api.prepare(",[")
    left, right = prepared.make_vm(stdin="A"), prepared.make_vm(stdin="B")
    before = right.snapshot()
    assert complete_vm(left, 100) == "A"
    assert right.snapshot() == before
    assert complete_vm(right, 100) == "B"
    assert prepared.run(stdin="C", isolated=isolated).unwrap().output == "C"
