"""Machines with a tape of bits in 2D-Reverse: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.two_d_reverse.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.bit_steps import lower
from tests.support.counter_machine import REPORTING, Machine, check_endless
from tests.support.two_stacks import check_stacks


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose tape is the column of memory 2 under its pointer."""
    steps = lower(machine[:-REPORTING], start)
    halt = len(steps)
    targets = [(to,) if kind != "test" else (one, to) for kind, one, to in steps]
    cells: dict[tuple[int, int], str] = {}
    # Each way into a step, as the cell it starts from.
    ways: list[list[tuple[int, int]]] = [[] for _ in range(halt + 1)]
    edges = 1 + sum(map(len, targets))
    counts = [int(step == 0) for step in range(halt + 1)]
    for to in targets:
        for target in to:
            counts[target] += 1
    lanes, code = 1, 2 * edges + 2

    def write(row: int, col: int, text: str) -> tuple[int, int]:
        cells.update({(row, col + i): c for i, c in enumerate(text)})
        return row, col + len(text)

    ways[0].append(write(1, code, "$"))
    row = 5
    rows: list[int] = []
    for step in range(halt + 1):
        row += max(counts[step], 1) - 1
        rows.append(row)
        if step == halt:
            write(row, code, "@")
            break
        kind, arg, _ = steps[step]
        to = targets[step]
        if kind == "write":
            ways[to[0]].append(write(row, code, "s+s" if arg else "sCC+CCs"))
        elif kind == "move":
            # Up or down two rows, as the tape goes the way of the program.
            turn = "/" if arg > 0 else "\\"
            for at, char in enumerate((turn, "2", turn)):
                cells[row - arg * at, code] = char
            ways[to[0]].append((row - 2 * arg, code + 1))
        else:
            write(row, code, "sx")
            for target, side, turn in zip(to, (-1, 1), "/\\", strict=True):
                cells[row + side, code + 1] = turn
                ways[target].append(write(row + side, code + 2, "s"))
        row += 5
    right, low = max(col for _, col in cells) + 2, row + 2
    for step, into in enumerate(ways):
        top = rows[step] - max(len(into), 1) + 1
        for nth, (at, col) in enumerate(into):
            if nth:
                # Mark the fresh cell, so that the join can tell the two apart.
                cells[at, col] = "+"
                cells[top + nth - 1, lanes] = "\\"
                cells[top + nth, lanes] = "x"
                cells[top + nth, lanes + 1] = "1"
            else:
                cells[top, lanes] = "/"
            cells |= {(at, right): "\\", (low, right): "/", (low, lanes): "\\"}
            right, low, lanes = right + 1, low + 1, lanes + 2
    grid = [[" "] * right for _ in range(low)]
    for (at, col), char in cells.items():
        grid[at][col] = char
    return "\n".join("".join(line).rstrip() for line in grid)


def _tape(code: str) -> set[int]:
    """Return which cells of the tape are 1 at the halt, from the head."""
    machine = _Machine(code, ScriptedIO(""))
    while not machine.halted:
        machine.step()
    home = machine.state[4][1]
    return {row - home for (_, row) in machine.memories[1]}


def _stacks(code: str) -> str:
    ones, shown = _tape(code), ""
    for first in (4, 5):
        size = sum(at % 4 == first % 4 and at >= 4 for at in ones)
        size = next(n for n in range(size + 1) if first + 4 * n not in ones)
        shown += "".join(str(int(first + 4 * n + 2 in ones)) for n in range(size))[::-1]
    return shown


@pytest.mark.medium
def test_compiled_machines_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        _stacks,
        count=6,
        long=4,
        final=lambda a, b: a[::-1] + b[::-1],
    )


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("2D-Reverse", compile_machine)
