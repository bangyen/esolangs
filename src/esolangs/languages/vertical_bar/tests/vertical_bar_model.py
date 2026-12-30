"""A | model written from the wiki page alone (blind audit, 2026-12-21).

It reads unknown characters as no-ops where ours rejects them, and can start
the tape at 1 (``unwritten``) to show an answer does not depend on it.
"""

_DELTA = ((0, 1), (1, 0), (0, -1), (-1, 0))


def state_after(
    source: str, steps: int, unwritten: int = 0
) -> tuple[int, int, int, int, tuple[int, ...]]:
    """Return row, column, heading (0 right, clockwise), pointer and the 1s."""
    rows = source.split("\n")
    if source.endswith("\n"):
        rows.pop()
    width = max(map(len, rows))
    grid = [row.ljust(width) for row in rows]
    r, c, d, ptr = 0, width - 1, 0, 0
    tape: dict[int, int] = {}
    for _ in range(steps):
        ch = grid[r][c]
        if ch == ">":
            ptr += 1
        elif ch == "<":
            ptr -= 1
        elif ch in "01":
            tape[ptr] = int(ch)
        elif ch == "?" and tape.get(ptr, unwritten):
            d = (d + 1) % 4
        r, c = (r + _DELTA[d][0]) % len(grid), (c + _DELTA[d][1]) % width
    return r, c, d, ptr, tuple(sorted(p for p, v in tape.items() if v))


def first_print(source: str, cap: int) -> str | None:
    """Return the dump at the first repeated configuration, or None by ``cap``."""
    seen = set()
    for steps in range(cap):
        state = state_after(source, steps)
        if state in seen:
            r, c, d, ptr, ones = state
            low, high = min((ptr, *ones)), max((ptr, *ones))
            cells = ["1" if p in ones else "0" for p in range(low, high + 1)]
            cells[ptr - low] = f"[{cells[ptr - low]}]"
            heading = ("right", "down", "left", "up")[d]
            return f"Tape: {' '.join(cells)}\nCounter: {r} {c}\nDirection: {heading}"
        seen.add(state)
    return None
