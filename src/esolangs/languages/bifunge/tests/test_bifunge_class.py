"""Bifunge runs one-stack machines and no more: docs/proofs/weaker-classes.md."""

from __future__ import annotations

import random

import pytest

from esolangs.languages.bifunge._commands import Command
from esolangs.languages.bifunge.interpreter import _Machine, _parse
from esolangs.runtime.io import ScriptedIO
from tests.support.gate_circuit import check_stack_circuits
from tests.support.lasso import Lasso
from tests.support.stack_machine import StackState, check_stack_compiler


def _halts(rows: list[str]) -> bool:
    """Decide a program that has a command to turn back at no edge.

    Once outside the source, the pointer runs in a straight line forever.
    """
    grid = _parse(rows)
    machine = _Machine(grid, ScriptedIO(""))
    lasso = Lasso()
    while not machine.halted:
        stack = machine.stack
        inside = 0 <= machine.y < len(grid) and 0 <= machine.x < len(grid[0])
        key = machine.ip, machine.output_bits, tuple(stack[-2:])
        if not inside or lasso.closes(key, len(stack)):
            return False
        machine.step()
    return True


def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    turns = {"across": 0, "halts": 0}
    for _ in range(3000):
        width, height = rng.randint(2, 4), rng.randint(2, 4)
        # All commands but input, with the turns and pushes more often.
        commands = rng.choices(
            [c for c in range(16) if c != 7],
            [1, 1, 1, 3, 1, 3, 3, 1, 3, 3, 1, 3, 1, 3, 3],
            k=width * height,
        )
        rows = []
        for start in range(0, width * height, width):
            row = commands[start : start + width]
            rows.append("".join(f"{c >> 2:02b}" for c in row))
            rows.append("".join(f"{c & 3:02b}" for c in row))
        turns["halts" if _halts(rows) else "across"] += 1
    assert min(turns.values()) > 100, turns


def test_a_stack_that_grows_forever_is_a_repeat() -> None:
    # Push 1 and turn, four times around.
    one, right, down = "1111", "0101", "0011"
    left, up = "1010", "1100"
    cells = [[right, one, down], [one, "0000", one], [up, one, left]]
    rows = []
    for row in cells:
        rows += ["".join(c[:2] for c in row), "".join(c[2:] for c in row)]
    assert not _halts(rows)


#: Commands, then the block to go to, or the two for a popped 0 and 1.
type _Block = tuple[list[int], int | tuple[int, int]]


def compile_stack(states: list[StackState], symbols: int) -> list[str]:
    """Return a program for ``states``: a symbol is its bits with a 1 on top.

    An empty stack pops 0, so that 1 tells a symbol from the bottom.
    """
    width = max(1, (symbols - 1).bit_length())
    halt = len(states)
    later: list[_Block] = []

    def block(commands: list[int], to: int | tuple[int, int]) -> int:
        later.append((commands, to))
        return halt + len(later)

    def bit(value: int) -> int:
        return Command.ONE if value else Command.ZERO

    def choose(targets: list[int], level: int, low: int) -> int:
        if level == width:
            return targets[low] if low < len(targets) else halt
        zero, one = (choose(targets, level + 1, low | b << level) for b in (0, 1))
        return block([], (zero, one))

    blocks: list[_Block] = []
    for state in states:
        if state[0] == "push":
            bits = [bit(state[1] >> k & 1) for k in reversed(range(width))]
            blocks.append(([*bits, Command.ONE], state[2]))
        elif state[0] == "print":
            byte = [int(b) for b in f"{ord('0') + state[1]:08b}"]
            blocks.append(
                ([c for b in byte for c in (bit(b), Command.OUTPUT)], state[2])
            )
        elif state[0] == "pop":
            *targets, empty = state[1]
            blocks.append(([], (empty, choose(targets, 0, 0))))
        else:
            # The last bit tells; each of the others is made 0 and popped eastward.
            drop = [Command.ZERO, Command.AND, Command.HORIZONTAL] * 7
            zero, one = (block([*drop], to) for to in state[1])
            blocks.append(([Command.INPUT] * 8, (zero, one)))
    blocks += [([Command.HALT], halt), *later]
    return _lay_out(blocks)


def _lay_out(blocks: list[_Block]) -> list[str]:
    """Give each block four rows, and a column on the right that leads to it."""
    edge = max(len(commands) for commands, _ in blocks) + 2
    grid = [[int(Command.NOP)] * (edge + len(blocks)) for _ in range(4 * len(blocks))]

    def leave(row: int, to: int) -> None:
        grid[row][edge + to] = Command.DOWN if row < 4 * to else Command.UP

    for i, (commands, to) in enumerate(blocks):
        top = 4 * i
        grid[top][edge + i] = Command.LEFT
        grid[top][0] = Command.DOWN
        grid[top + 2][: 1 + len(commands)] = [Command.RIGHT, *commands]
        if isinstance(to, int):
            leave(top + 2, to)
            continue
        turn = 1 + len(commands)
        grid[top + 2][turn] = Command.VERTICAL
        for row, target in ((top + 3, to[0]), (top + 1, to[1])):
            grid[row][turn] = Command.RIGHT
            leave(row, target)
    rows = []
    for line in grid:
        rows.append("".join(f"{c >> 2:02b}" for c in line))
        rows.append("".join(f"{c & 3:02b}" for c in line))
    return rows


@pytest.mark.medium
def test_every_one_stack_machine_compiles() -> None:
    check_stack_compiler(
        compile_stack, lambda rows, io: _Machine(_parse(rows), io), count=300
    )


@pytest.mark.medium
def test_it_evaluates_circuits() -> None:
    check_stack_circuits(compile_stack, lambda rows, io: _Machine(_parse(rows), io))
