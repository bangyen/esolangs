"""Complex-coordinate model of the ant and its visited rectangle."""

from itertools import product

import pytest

from esolangs.languages.a_painter_ant.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.workspace_oracle import (
    WorkspaceWitness,
    check_erasures,
    workspace_model,
)

_WORKSPACE = workspace_model("a-painter-ant-v2", "grid x y instruction extent")

_DIRECTIONS = dict(zip("eswn", (1, 1j, -1, -1j), strict=True))


def _check(factory, source, *, passes=4, cycle=None, output=None):
    commands = "".join(source.split())
    io = ScriptedIO("unused")
    machine = factory(source, io)
    ant = 0j
    white = set()
    painted = {}
    visited = {ant}

    def snapshot(instruction):
        cells = frozenset(
            ((int(cell.real), int(cell.imag)), colour)
            for cell, colour in painted.items()
        )
        return (cells, int(ant.real), int(ant.imag), instruction)

    def resources(instruction):
        xs, ys = [int(c.real) for c in visited], [int(c.imag) for c in visited]
        return (*snapshot(instruction), (min(xs), max(xs), min(ys), max(ys)))

    witness = WorkspaceWitness(_WORKSPACE)
    witness.sample(machine.workspace_snapshot(), resources(0))
    saved = machine.workspace_snapshot()
    retained = {saved}
    first = snapshot(0) if cycle is not None and cycle.first_pass == 0 else None
    if cycle is not None:
        assert cycle.commands_per_pass == len(commands)
        assert passes == cycle.repeat_pass
    for step, command in enumerate(commands * passes, 1):
        if command == "P":
            white.add(ant)
            painted[ant] = 1
        elif command == "p":
            white.discard(ant)
            painted[ant] = 0
        else:
            destination = ant + _DIRECTIONS[command.lower()]
            if (destination in white) == command.isupper():
                ant = destination
            visited.add(ant)
        machine.step()
        assert complex(machine.x, machine.y) == ant
        assert {
            complex(*cell) for cell, value in machine.grid.items() if value
        } == white
        assert {complex(*cell) for cell in machine.visited} == visited
        expected = snapshot(step % len(commands))
        assert machine.snapshot() == expected
        witness.sample(machine.workspace_snapshot(), resources(step % len(commands)))
        assert saved in retained
        if cycle is not None and step == cycle.first_pass * len(commands):
            first = expected
        assert not machine.halted
        assert io.position() == 0
        assert io.getvalue() == ""

    xs = [int(cell.real) for cell in visited]
    ys = [int(cell.imag) for cell in visited]
    picture = []
    for y in range(min(ys), max(ys) + 1):
        row = ""
        for x in range(min(xs), max(xs) + 1):
            cell = complex(x, y)
            colour = "01"[cell in white]
            if cell == ant:
                row += f"[{colour}]"
            elif row.endswith("]"):
                row += colour
            else:
                row += f" {colour}"
        picture.append(row)
    if cycle is not None:
        assert snapshot(0) == first == cycle.state
    rendered = "Grid:\n" + "\n".join(picture) + "\nPointer: 0"
    if output is not None:
        assert rendered == output
    before_dump = machine.workspace_snapshot()
    machine.interrupt()
    for _ in range(3):
        machine.step()
        assert io.getvalue() == rendered
        assert machine.workspace_snapshot() == before_dump
        witness.sample(machine.workspace_snapshot(), resources(0))


def check_raw_a_painter_ant():
    for commands in product("nsewNSEWpP", repeat=3):
        _check(_Machine, " ".join(commands))
    for source in ("", "P e W p n S", "P e P s P n W"):
        _check(_Machine, source)
    with pytest.raises(ValueError, match="unknown instruction"):
        _check(_Machine, "n ?")

    class ReversedColours(_Machine):
        def __init__(self, code, io):
            super().__init__(code.swapcase(), io)

    with pytest.raises(AssertionError):
        _check(ReversedColours, "P e W")
    check_erasures(_WORKSPACE, _check, _Machine, "P e p s")
