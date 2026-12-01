"""Workspace of the generated Underload promise tree."""

from esolangs.languages.underload.generator import PAIR
from esolangs.languages.underload.interpreter import _element

type _Stack = tuple[str | None, ...]


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Count the final splice length and stack peak on each feasible path."""
    length = len(program)
    if program.startswith(("(0)", "(1)")):
        return {"P": 8 * (n + 1) + length.bit_length()}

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
