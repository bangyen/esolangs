"""Closed-form Vines size and workspace bounds from the generator's layout."""


def _layout(n: int) -> tuple[int, int, int, int]:
    """Return (reader column R, last input column X, rise, top reader row)."""
    digits = len(format((1 << n) // 2 + 1, "X"))
    reader = 4 + 2 * digits
    bands = (n + 3) // 4
    last = reader + 3 * n + bands - 1
    rise = 7 + 4 * (min(n, 4) - 1)
    return reader, last, rise, rise + last - reader - 1 + 4


def source_size(n: int, _program: str) -> int:
    """Characters of OR's program, the longest at every n.

    Only the writer column depends on a table whose every input is essential:
    a 1 adds an ``@`` row and the last 1 sets its height, so T - 1 ones ending
    at row T - 1 (OR) climb 2T - 2 rows.  Folding an ignored input halves the
    table.  Rows by their widths: ground X+1, three
    ``>`` rows X+2, three more X+1, the fold's 4(k-1) rows X+1, the last
    digit's diagonal X down to R+2, the reader's five R+1, then the writer
    alone; one newline a line.
    """
    reader, last, _, top = _layout(n)
    k = min(n, 4)
    widths = (last + 1) + 3 * (last + 2) + 3 * (last + 1) + 4 * (k - 1) * (last + 1)
    widths += sum(range(reader + 2, last + 1)) + 5 * (reader + 1)
    height = max((2 << n) - 1, top + 1)
    return widths + (height - 1 - top) + (height - 1)


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Bound the written state's peak bits: W.

    Generated programs never branch, so at most one vine per seed lives;
    each holds its point (at most X + 1), a 4-bit value, a pointer below
    T + 2 and its direction (one character, 8 bits).  The plane holds at
    most ceil((T + 2)/64) chunks of 64 cells, 4 bits each, plus the chunk
    index.  The generation (at most 2), the row (H - 2 down to -1) and the
    two flags add the rest.
    """
    _, last, _, top = _layout(n)
    height = max(2 << n, top + 1)
    seeds = sum(ch != " " for ch in program.rsplit("\n", 1)[-1])
    cells = (1 << n) + 2
    chunks = -(-cells // 64)
    vine = (last + 1).bit_length() + 4 + (cells - 1).bit_length() + 8
    plane = chunks * (chunks.bit_length() + 256)
    return {"W": 2 + max((height - 2).bit_length(), 2) + seeds * vine + plane + 2}
