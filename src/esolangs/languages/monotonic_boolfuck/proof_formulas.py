"""Written-state peaks of the maximum counted layout."""


def _bits(value: int) -> int:
    return (value.bit_length() or 1) + (value < 0)


def _fixed_cells(n: int, width: int) -> int:
    # Absolute addresses j*width + 0,2,...,2n. All except zero also pay a sign bit.
    cells = (n + 1) ** 2
    bits = 2 * cells - 1
    cut = 2
    while cut <= n * width + 2 * n:
        whole, rest = divmod(cut, width)
        shorter = whole * (n + 1) + min(n + 1, (rest + 1) // 2)
        bits += cells - shorter
        cut *= 2
    return bits


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """Price the all-one row on the table that rejects exactly one zero."""
    if n < 3:
        return {"V": 0}
    width = 2 * n + 3
    top = (n + 1) * width - 1
    length = 5 * n**2 + 27 * n + 16
    setup = 3 * n**2 + 8 * n + 6
    tape = _fixed_cells(n, width)
    tape += sum(_bits(k * width - top) for k in range(n + 1) if k != n - 1)
    control = _bits(length - 1) + _bits(2 - width) + 11
    for i in range(n):
        pc = setup + i * (width + 14)
        ptr = i * width + 3 + 2 * i - top
        tape += _bits(ptr)
        # The first read leaves 24 with seven bits buffered. The next move
        # keeps those buffers and can cross a cursor-width boundary.
        control = max(
            control,
            _bits(pc + 1) + _bits(ptr) + 10,
            _bits(pc + 2) + _bits(ptr + 1) + 10,
        )
    return {"V": tape + control + _bits(n)}
