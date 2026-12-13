"""Resource bounds for the counted and shared layouts."""

from esolangs.languages.monotonic_boolfuck.generator import _FLAT_PRINT, _PRINT_BLOCK


def _is_shared(source: str) -> bool:
    return source.endswith("]]>" + _PRINT_BLOCK)


def _is_flat(source: str) -> bool:
    return source.endswith(_FLAT_PRINT)


def execution_terms(n: int, source: str) -> dict[str, int]:
    """Bound the shared or flat-tape source plus at most two guard retests per input."""
    return {"E": len(source) + 2 * n if (_is_shared(source) or _is_flat(source)) else 0}


def _shared_workspace(n: int, source: str) -> int:
    """Bound the shared or flat-tape workspace: tape, pointer, PC, buffers, cursor."""
    if not (_is_shared(source) or _is_flat(source)):
        return 0
    length = len(source)
    setup_ones = source.partition("[")[0].count("1")
    return (setup_ones + 2 * n + 1) * _bits(-length) + _bits(length) + _bits(n) + 11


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


def workspace_terms(n: int, source: str) -> dict[str, int]:
    """Price the counted maximum V and the current shared source's bound W."""
    shared = _shared_workspace(n, source)
    if n < 3:
        return {"V": 0, "W": shared}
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
    return {"V": tape + control + _bits(n), "W": shared}
