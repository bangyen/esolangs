"""Workspace of the generated Underload promise tree."""

from esolangs.generation.lookup import constant_output
from esolangs.generation.template import InputSlot, layout_fragments
from esolangs.languages.underload.generator import (
    LIST_PAIR,
    PAIR,
    _drop_list,
    underload,
)
from esolangs.languages.underload.interpreter import _element

type _Stack = tuple[str | None, ...]


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Count the final splice length and stack peak on each feasible path."""
    length = len(program)
    if program.startswith(("(0)", "(1)")):
        return {"P": 8 * (n + 1) + length.bit_length()}

    if program.endswith("~*^!S"):
        return {"P": max(_list_peak(n, program, row) for row in range(1 << n))}
    selectors = tuple(selector[1:-1] for selector in PAIR)
    # Both selectors have three payload bytes. Leaving them unresolved
    # preserves every row until a selector is run or discarded.
    pending: list[tuple[str, _Stack, int, int]] = [
        (program[len(PAIR[0]) * n :], (None,) * n, length, 3 * n)
    ]
    maximum = 0
    while pending:
        remaining, stack, spliced, peak = pending.pop()
        peak = max(peak, sum(3 if item is None else len(item) for item in stack))
        if not remaining:
            # Program length and instruction position peak at halt.
            maximum = max(maximum, 8 * (spliced + peak) + spliced.bit_length())
            continue
        command, tail = remaining[0], remaining[1:]
        if command == "(":
            value, end = _element(remaining, 0)
            pending.append((remaining[end:], (*stack, value), spliced, peak))
        elif command == "^":
            top = stack[-1]
            pending.extend(
                (value + tail, stack[:-1], spliced + len(value), peak)
                for value in (selectors if top is None else (top,))
            )
        elif command == "~":
            pending.append((tail, (*stack[:-2], stack[-1], stack[-2]), spliced, peak))
        elif command == ":":
            # Only a returned answer is duplicated.
            assert stack[-1] is not None
            pending.append((tail, (*stack, stack[-1]), spliced, peak))
        else:
            assert command in "!S"
            pending.append((tail, stack[:-1], spliced, peak))
    return {"P": maximum}


def _list_peak(n: int, program: str, row: int) -> int:
    """Return the drop-list row's splice length and stack peak, in bits."""
    stack = [LIST_PAIR[row >> (n - 1 - i) & 1][1:-1] for i in range(n)]
    remaining, spliced = program[len(LIST_PAIR[0]) * n :], len(program)
    peak = 2 * n
    while remaining:
        command = remaining[0]
        if command == "(":
            value, end = _element(remaining, 0)
            stack.append(value)
            remaining = remaining[end:]
        else:
            remaining = remaining[1:]
            if command == "^":
                remaining = stack[-1] + remaining
                spliced += len(stack.pop())
            elif command == "~":
                stack[-2:] = stack[:-3:-1]
            elif command == ":":
                stack.append(stack[-1])
            elif command == "*":
                stack[-2:] = [stack[-2] + stack[-1]]
            else:
                assert command in "!S"
                stack.pop()
        peak = max(peak, sum(map(len, stack)))
    return 8 * (spliced + peak) + spliced.bit_length()


def route_sizes(table: str) -> dict[str, int]:
    """The drop list's length; the shipped program is never longer.

    A constant table ships its own fixed program.
    """
    if constant_output(table) is not None:
        return {"drop list": len(underload(table))}
    n = len(table).bit_length() - 1
    slots = (InputSlot(len(LIST_PAIR[0]), LIST_PAIR),) * n
    return {"drop list": len(layout_fragments((*slots, _drop_list(table, n))).source)}
