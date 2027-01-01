"""Declared completion and debugging: a silent halt, or a repeated state."""

import subprocess
import sys
from types import SimpleNamespace

import pytest

import esolangs
from esolangs import run, vm
from esolangs.debugger import make_debugger
from esolangs.languages.cyclic_tag import interpreter
from esolangs.results import Completion, CompletionReport


@pytest.mark.medium
def test_declared_metadata_and_completion_routes(monkeypatch):
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import sys
from esolangs.vm import machine_traits
module = 'esolangs.languages.cyclic_tag.interpreter'
assert module not in sys.modules
assert not machine_traits('Cyclic tag')['dumps_on_the_post_halt_step']
assert module not in sys.modules
from esolangs.vm import make_vm
make_vm('Cyclic tag', ',1')
assert module in sys.modules, 'loading control did not fire'
""",
        ],
        check=True,
        timeout=10,
    )
    # A step count is reported only under a step limit.
    limits = esolangs.ExecutionLimits(max_steps=100)
    for source, steps in ((",", 0), (",1", 1), (";,10", 2)):
        native = run("Cyclic tag", source, stdin="unused", limits=limits).unwrap()
        isolated = run(
            "Cyclic tag", source, stdin="unused", limits=limits, isolated=True
        ).unwrap()
        assert native == isolated
        assert native.output == ""
        assert native.completion == CompletionReport(Completion.HALTED)
        assert native.steps == steps
        debug = make_debugger("Cyclic tag", source, stdin="unused")
        for _ in range(steps):
            assert not debug.halted
            debug.step()
        assert debug.halted
        assert debug.output == ""
    machine = vm.make_vm("Cyclic tag", "1,1")
    assert not vm.run_until_halt_or_cycle(machine, limit=100)
    monkeypatch.setattr(
        interpreter,
        "_execute",
        lambda _source, _io: CompletionReport(Completion.POST_HALT),
    )
    with pytest.raises(esolangs.InterpreterLimitError, match="declared policy"):
        run("Cyclic tag", ",1").unwrap()


def test_declared_debug_surface_ignores_incidental_machine_attributes(monkeypatch):
    monkeypatch.setattr(interpreter._Machine, "ip_shape", "opaque", raising=False)
    monkeypatch.setattr(interpreter._Machine, "ptr", 17, raising=False)
    monkeypatch.setattr(interpreter._Machine, "stack", [999], raising=False)
    monkeypatch.setattr(
        interpreter._Machine,
        "surprise",
        property(lambda _self: "incidental"),
        raising=False,
    )
    monkeypatch.setattr(
        vm,
        "interpreter_module",
        lambda _name, **_options: SimpleNamespace(
            prepare_machine=interpreter.prepare_machine
        ),
    )
    machine = vm.make_vm("Cyclic tag", ",10")
    assert not machine.dumps_on_the_post_halt_step
    assert machine.self_halts
    assert not machine.eof_is_a_value
    assert machine.ip_shape == "offset"
    assert machine.ip == 0
    assert machine.ptr is None
    assert machine.stack == []
    cells = machine.memory
    cells.clear()
    assert machine.memory == [1, 0]
    assert machine.views == (("head", "0"), ("live", "'10'"))
    assert vm.complete_vm(machine, max_steps=2) == ""
    assert machine.halted
