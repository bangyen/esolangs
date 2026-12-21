"""Executed command and workspace bounds."""

from esolangs.generation.branch_decoder import tree_steps
from esolangs.generation.packed_decoder import _Assembler, _chunk_shift, _emit_decode
from esolangs.languages.s_bleq.interpreter import _advance


def _packed_base(n: int, cells: list[int]) -> int | None:
    """Locate the packed decoder's named cells."""
    asm = _Assembler()
    _emit_decode(asm, direct=False)
    decode_len = len(asm.instructions)
    for at in range(len(cells) - 12):
        if cells[at : at + 4] != [0, 1, -1, -48]:
            continue
        m = cells[at + 4]
        if (
            m < 1
            or cells[at + 5 : at + 11] != [0, 0, 0, 0, 0, 0]
            or cells[at + 11] != 48
        ):
            continue
        k = _chunk_shift(m)
        p = 1 << k
        expected_at = 3 * (2 * n + 9 * m + decode_len)
        if at == expected_at and len(cells) - (at + 12 + at // 3 + p + 3) == (
            1 << (m - k)
        ):
            return at
    return None


def _packed_steps(n: int, cells: list[int]) -> int | None:
    """A packed program's exact worst-row steps, or None off that route."""
    at = _packed_base(n, cells)
    if at is None:
        return None
    m = cells[at + 4]
    p = 1 << _chunk_shift(m)
    return 2 * n + 9 * m + 14 * p + 10


def _pair(cells: list[int]) -> tuple[int, list[int]] | None:
    """The essential count and cell values of a two-rows-a-cell lookup."""
    if cells[:3] != [0, 0, 3] or cells[4:6] != [48, 51]:
        return None
    m = next(m for m in range(2, 64) if 14 + 3 * (m - 1) + (1 << (m - 1)) == cells[3])
    start = 14 + 3 * (m - 1)
    return m, cells[start : start + (1 << (m - 1))]


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Identify the packed route and count its worst row."""
    cells = [int(word) for word in program.split()]
    if cells[0] == -2:
        return {"K": 1, "E": n + 1}
    if (pair := _pair(cells)) is not None:
        # The jump in, the reads, a 0's pointer subtraction, load and branch,
        # then the longer route: five instructions to print a 3 when the last
        # input is 0.
        m, values = pair
        worst = max(
            m - 1 - j.bit_count() + 2 * (value == 3) for j, value in enumerate(values)
        )
        return {"K": 1, "E": n + 6 + worst}
    if cells[:3] == [0, 0, 3] and cells[4] == 49:
        reads = cells[3]
        # Every retained zero executes its pointer subtraction. Ignored
        # inputs consume one instruction each, just as retained ones do.
        m = (len(cells) - reads - 6) // 3 - n
        return {"K": 1, "E": n + m + 3}
    packed = _packed_steps(n, cells)
    if packed is not None:
        return {"K": 1, "E": packed}
    if n <= 5:
        return {"K": 1, "E": tree_steps(cells, n, direct=False)}
    return {"K": 0, "E": 0}


def _width(value: int) -> int:
    return max(1, value.bit_length()) + (value < 0)


def _packed_peak(n: int, original: list[int], base: int) -> int:
    """Count peak memory bits across the read and O(n) bit-extraction phases."""
    m = original[base + 4]
    k = _chunk_shift(m)
    p = 1 << k
    chunks_count = 1 << (m - k)
    asm = _Assembler()
    _emit_decode(asm, direct=False)
    prefix = 3 * (2 * n + 9 * m)
    decode_ip = prefix
    assert base == prefix + 3 * len(asm.instructions)
    mem = original[:]
    initial = sum(map(_width, mem))
    size = initial
    peak = initial
    undo: list[tuple[int, int]] = []

    def write(at: int, value: int) -> None:
        nonlocal size
        old = mem[at]
        undo.append((at, old))
        size += _width(value) - _width(old)
        mem[at] = value

    def tick(ip: int, byte: int | None = None) -> int:
        target, writes = _advance((ip, False), mem, "a", byte)
        for addr, val in writes:
            write(addr, val)
        return target[0]

    def restore() -> None:
        nonlocal size
        for at, old in reversed(undo):
            mem[at] = old
        undo.clear()
        size = initial

    # All ones maximizes both CHUNK_IDX and BIT_IDX during reads.
    ip = 0
    while ip != decode_ip:
        a, b = mem[ip : ip + 2]
        ip = tick(ip, 49 if -2 in (a, b) else None)
        peak = max(peak, size)
    ignored_last = mem[base + 5] == -49
    restore()

    # Each (chunk, bit_offset) pair has a feasible input row; bit_offset = p - 1
    # visits every POW[0..p-1] and captures the peak across all chunks.
    for chunk in range(chunks_count):
        write(base + 5, -49 if ignored_last else -1)
        write(base + 6, 1)
        write(base + 7, -(p - 1) if p > 1 else (-chunk if chunk else -1))
        write(base + 8, chunk)
        write(base + 9, p - 1)
        ip = decode_ip
        while ip < len(mem):
            ip = tick(ip)
            peak = max(peak, size)
        restore()
    return peak


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price memory and the fixed final instruction position."""
    cells = [int(word) for word in program.split()]
    base = _packed_base(n, cells)
    if base is not None:
        memory = _packed_peak(n, cells, base)
    elif cells[0] == -2:
        memory = 0
    elif (cells[:3] == [0, 0, 3] and cells[4] == 49) or _pair(cells) is not None:
        # Every write narrows its cell: reads leave 0 or 1 where 49 stood.
        memory = sum(map(_width, cells))
    else:
        # The complete read block adds six bits per input. The following
        # tests only replace ASCII bytes by narrower values or reset zero.
        memory = sum(map(_width, cells)) + 6 * n
    return {"P": memory, "R": len(cells)}
