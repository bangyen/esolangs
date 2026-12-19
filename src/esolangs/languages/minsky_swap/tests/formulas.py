"""Minsky Swap's emitted characters: the commands line, then the jump targets."""

import re
from decimal import Decimal


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Sum decimal widths of the stage targets before the held low bit."""
    rows = 1 << (n - 1)
    skips = (17 + 6 * (i + 1) + rows - (1 << (n - 2 - i)) for i in range(n - 1))
    return {"D": sum(Decimal(skip).adjusted() + 1 for skip in skips)}


def _full_chars(n: int, _: str) -> int:
    """Worst all-essential pair cascade, with every pair but one equal to 10."""
    if n == 1:
        return 51
    rows = 1 << (n - 1)
    end = 2 * rows + 6 * n + 13
    # All but one pair can target 13 while every high input stays essential.
    return (
        5 * rows
        + 8 * n
        + 23
        + 7 * (Decimal(end).adjusted() + 1)
        + 2 * scaling_terms(n, _)["D"]
    )


def witness(n: int) -> str:
    """The first-input projection attains the ignored-tail execution endpoint."""
    return "0" * (1 << (n - 1)) + "1" * (1 << (n - 1))


def source_witness(n: int) -> str:
    """The first-input negation attains the source maximum through n=5."""
    return "1" * (1 << (n - 1)) + "0" * (1 << (n - 1))


def _diagram_commands(program: str) -> int:
    """A diagram template's command count, or 0 for the other routes."""
    commands = program.split("\n", 1)[0]
    return len(commands) if commands.startswith("~~+*~*$") else 0


def execution_terms(_: int, program: str) -> dict[str, int]:
    """K: a diagram's longest path over (line, second register) at each input.

    A ``~`` on 0 jumps, else it decrements; an input's run adds 0 or 2.
    The one leaf swaps to the first register, always 0, for its last jump.
    """
    if not _diagram_commands(program):
        return {"K": 0}
    commands, targets = program.split("\n", 1)
    jumps = iter(map(int, targets.split()))
    target = {at: next(jumps) for at, ch in enumerate(commands, 1) if ch == "~"}
    worst = 0
    # Line 1 jumps the leaves to line 6, whose ``*`` holds the second register.
    paths = {(7, 0): 2}
    while paths:
        reached: dict[tuple[int, int], int] = {}
        for (start, held), taken in paths.items():
            for register in (held, held + 2):
                line, value, steps = start + 2, register, taken + 2
                holds = True
                while line <= len(commands) and commands[line - 1] != "$":
                    steps += 1
                    ch = commands[line - 1]
                    if ch == "*":
                        holds = not holds
                    elif ch == "+":
                        value += holds
                    elif holds and value:
                        value -= 1
                    else:
                        line = target[line]
                        continue
                    line += 1
                if line > len(commands):
                    worst = max(worst, steps)
                else:
                    key = line, value
                    reached[key] = max(reached.get(key, 0), steps)
        paths = reached
    return {"K": worst}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """W: a diagram's line, pointer, registers, dump flag and input cursor.

    The line stays within count + 1; the first register within 1; a level's
    sums fit its ``~`` cascade, so the second within the longest one.
    """
    count = _diagram_commands(program)
    if not count:
        return {"W": 0}
    sums = max(map(len, re.findall("~+", program.split("\n", 1)[0])))
    return {"W": (count + 1).bit_length() + sums.bit_length() + 4}
