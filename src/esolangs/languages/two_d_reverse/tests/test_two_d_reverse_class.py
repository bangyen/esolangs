"""Two-counter machines in 2D-Reverse: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.two_d_reverse.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which ends with the counters under memory pointer 2."""
    machine = machine[:-REPORTING]
    halt = len(machine)
    cells: dict[tuple[int, int], str] = {}
    # Each way into a state, as the cell it starts from.
    ways: list[list[tuple[int, int]]] = [[] for _ in range(halt + 1)]
    edges = 1 + sum(len(to) for _, _, *to in machine)
    counts = [int(state == 0) for state in range(halt + 1)]
    for _, _, *to in machine:
        for target in to:
            counts[target] += 1
    lanes, code = 1, 2 * edges + 2

    def write(row: int, col: int, text: str) -> int:
        cells.update({(row, col + i): c for i, c in enumerate(text)})
        return col + len(text)

    setup = "$s" + "+" * start[0] + "C" + "+" * start[1] + "CCCs"
    ways[0].append((1, write(1, code, setup)))
    row = 4
    rows: list[int] = []
    for state in range(halt + 1):
        row += max(counts[state], 1) - 1
        rows.append(row)
        if state == halt:
            write(row, code, "@")
            break
        op, arg, *to = machine[state]
        if op == "inc":
            text = ("s+s", "sC+CCCs")[arg]
            ways[to[0]].append((row, write(row, code, text)))
        else:
            col = write(row, code, ("s", "sC")[arg])
            cells[row, col] = "x"
            cells[row - 1, col], cells[row + 1, col] = "/", "\\"
            more = write(row - 1, col + 1, ("CC+CCs", "CC+Cs")[arg])
            none = write(row + 1, col + 1, ("s", "CCCs")[arg])
            ways[to[0]].append((row - 1, more))
            ways[to[1]].append((row + 1, none))
        row += 4
    right, low = max(col for _, col in cells) + 2, row + 2
    for state, into in enumerate(ways):
        top = rows[state] - max(len(into), 1) + 1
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
    width = max(col for _, col in cells) + 1
    return "\n".join(
        "".join(cells.get((r, c), " ") for c in range(width)).rstrip()
        for r in range(low)
    )


def _run(code: str) -> str:
    """Return the cell under memory pointer 2 as the simulator prints it."""
    ones, twos = native_runner(run)(code).splitlines()[1].split()
    return "1" * int(ones) + "0" + "1" * int(twos)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("2D-Reverse", compile_machine)
