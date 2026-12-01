"""Exact halting costs of ArrowQueue's default cascades and folds."""

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.languages.arrowqueue.interpreter import (
    _advance,
    _prepare_grid,
    _State,
    _tick,
)

_MIDDLE = ("*~* ", "*  *", "*  *", "~ ~ ", "*~* ", "**  ", "*  *")


def _leaf_steps(
    grid: tuple[str, ...], width: int, row: int, col: int, heading: int
) -> int | None:
    """Follow the sentinel into a leaf, excluding the post-halt dump."""
    state: _State = row, col, heading, (0, 0, 1, 2, 3), False
    seen = set()
    steps = 0
    while not state[-1]:
        if state in seen:
            return None
        seen.add(state)
        state = _advance(state, grid, width)
        steps += 1
    return steps


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Price the Horner prefix and every halting sentinel destination."""
    if program[0] in "+~":
        # Constant zero stops on its first cell. Constant one has no halt.
        return {"E": int(program[0] == "+")}
    grid, width = _prepare_grid(program.splitlines())
    row = col = heading = prefix = inputs = fixed = mask = 0
    while True:
        if (
            heading == 1
            and col >= 3
            and tuple(line[col - 3 : col + 1] for line in grid[row : row + 7])
            == _MIDDLE
        ):
            row, col, prefix = row + 7, col - 2, prefix + 29
            break
        if (
            heading == 1
            and grid[row][col] == "+"
            and row + 1 < len(grid)
            and col + 1 < width
            and grid[row + 1][col + 1] in (TEMPLATE_CHAR, ".", "~")
        ):
            # Each incoming down marker laps eight cells. The sentinel
            # and setter take fourteen and leave twice the markers plus
            # the input bit. Sum the laps from all input prefixes below.
            setter = grid[row + 1][col + 1]
            fixed = (fixed << 1) | (setter == "~")
            mask = (mask << 1) | (setter != TEMPLATE_CHAR)
            inputs += 1
            row, prefix = row + 6, prefix + 14
        else:
            row, col, heading, done, cell = _tick(row, col, heading, 0, grid, width)
            assert not done
            assert cell != "+"
            prefix += 1

    limit = 1 << inputs
    last = fixed | ((limit - 1) ^ mask)
    walked = selector = longest = 0
    visited: set[tuple[int, int, int]] = set()
    while selector < limit and (row, col, heading) not in visited:
        visited.add((row, col, heading))
        if grid[row][col] == "+":
            if selector & mask == fixed:
                leaf = _leaf_steps(grid, width, row, col, heading)
                if leaf is not None:
                    laps = selector - selector.bit_count()
                    longest = max(longest, prefix + 8 * laps + walked + leaf)
            selector += 1
        # Keep a down marker at the front to visit each next selector.
        # A repeated location is the constant-one tail's drain loop.
        row, col, heading, done, cell = _tick(row, col, heading, 1, grid, width)
        assert cell != "~"
        walked += 1
        if done:
            # The omitted zero tail leaves the same off-grid halt. The
            # largest selector has the greatest nondecreasing lap count.
            if selector <= last:
                laps = last - last.bit_count()
                longest = max(longest, prefix + 8 * laps + walked)
            break
    return {"E": longest}
