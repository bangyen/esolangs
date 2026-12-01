"""Immutable integer tape with shared tails on either side of the current cell."""

from esolangs.runtime._linked_stack import Stack, from_values, values

type Tape = tuple[Stack[int], int, Stack[int]]


def focus(cells: tuple[int, ...], pointer: int) -> Tape:
    return (
        from_values(cells[:pointer]),
        cells[pointer],
        from_values(reversed(cells[pointer + 1 :])),
    )


def cells(tape: Tape) -> tuple[int, ...]:
    left, value, right = tape
    return (*values(left), value, *reversed(values(right)))


def move_left(tape: Tape) -> Tape:
    left, value, right = tape
    neighbor, rest = left or (0, None)
    return rest, neighbor, (value, right)


def move_right(tape: Tape) -> Tape:
    left, value, right = tape
    neighbor, rest = right or (0, None)
    return (value, left), neighbor, rest
