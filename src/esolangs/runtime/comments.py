"""Comments take no step: the position table a comment-skipping machine reads.

docs/limitations.md: a character outside a language's commands is a comment
in the languages that have them, and passing one costs no step.  A machine
keeps its instruction pointer a source position and, after each command (and
at the start), moves it on to the next command with :func:`next_commands`.
"""

from __future__ import annotations

from collections.abc import Container, Sequence


def next_commands(
    code: Sequence[str], commands: Container[str]
) -> tuple[int, ...] | None:
    """Map each position ``0..len(code)`` to the first command at or after it.

    ``len(code)`` stands for "no command left", so a table lookup past the
    last command halts.  ``None`` when every character is a command (every
    generated program): the machine then skips the lookup, and its step rate
    is unchanged.
    """
    if all(char in commands for char in code):
        return None
    size = len(code)
    table = [size] * (size + 1)
    following = size
    for i in range(size - 1, -1, -1):
        if code[i] in commands:
            following = i
        table[i] = following
    return tuple(table)


def past_comments(code: str, ind: int, commands: Container[str]) -> int:
    """Return the first command position at or after ``ind``, ``len(code)`` if none.

    For code built at run time (an evaluated string), where no table was made
    at load.  Linear in the comments passed, each passed once.
    """
    size = len(code)
    while ind < size and code[ind] not in commands:
        ind += 1
    return ind
