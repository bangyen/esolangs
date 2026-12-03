"""Executed command and workspace bounds."""

from esolangs.generation.branch_decoder import tree_steps
from esolangs.generation.packed_decoder import _Assembler, _emit_decode
from esolangs.languages.s_bleq.interpreter import _advance


def _divide_steps(value: int, bit: int) -> int:
    """Steps the packed divide block spends extracting ``bit`` of a chunk.

    Pass j costs an initialisation, a body of 4w + 1 + (w mod 2) at w = value >> j
    (eight a pair of decrements, six an odd tail unit, one a last test on an even
    finish) and a closing tail, eight a pass and two on the last; the pass values
    telescope by sum_j (x >> j) = 2x - popcount(x).
    """
    span = (2 * value - value.bit_count()) - (
        2 * (value >> (bit + 1)) - (value >> (bit + 1)).bit_count()
    )
    return 4 * span + (value & ((1 << (bit + 1)) - 1)).bit_count() + 11 * bit + 5


def _packed_base(n: int, cells: list[int]) -> int | None:
    """Locate the packed decoder's named cells."""
    for at in range(len(cells) - 15):
        if cells[at : at + 4] != [0, 1, -1, -48]:
            continue
        m = cells[at + 4]
        if (
            m >= 1
            and cells[at + 5 : at + 9] == [0, 0, 0, 0]
            and cells[at + 9] == m
            and cells[at + 10 : at + 15] == [0, 0, 0, 0, 0]
            and cells[at + 15] == 48
            and at == 3 * (2 * n + 9 * m + 45)
            and len(cells) - (at + 16 + at // 3 + 3) == -(-(1 << m) // m)
        ):
            return at
    return None


def _packed_steps(n: int, cells: list[int]) -> int | None:
    """A packed program's exact worst-row steps, or None off that route.

    The sixteen named cells sit at 3 * (2n + 9m + 45) for m essential inputs,
    then a target cell an instruction and the negated chunks.  A row costs its
    reads (eleven an essential input, two an ignored one), the chunk walk
    7 * idx + 5 * (idx // m) + 1, the select's seven, the divide and the
    print-and-halt six; a chunk's worst row is its last, so the program's
    worst is the best chunk-end total.
    """
    at = _packed_base(n, cells)
    if at is None:
        return None
    m = cells[at + 4]
    chunks = cells[at + 16 + at // 3 : -3]
    worst = 0
    for q, cell in enumerate(chunks):
        size = m if q < len(chunks) - 1 else (1 << m) - q * m
        idx = q * m + size - 1
        worst = max(worst, 7 * idx + 5 * q + _divide_steps(-cell, size - 1))
    return 2 * n + 9 * m + 14 + worst


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Identify the packed route and count its worst row."""
    cells = [int(word) for word in program.split()]
    if cells[0] == -2:
        return {"K": 1, "E": n + 1}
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
    """Count peak memory bits without replaying the selection or divide loops."""
    m = original[base + 4]
    projected = 1 << m
    asm = _Assembler()
    _emit_decode(asm, direct=False)
    prefix = 3 * (2 * n + 9 * m)
    selected = prefix + 3 * asm.labels["selected"]
    div_test = prefix + 3 * asm.labels["div_test"]
    done = prefix + 3 * asm.labels["division_complete"]
    load = prefix + 3 * asm.labels["chunk_load"] + 1
    src = original[load]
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

    # All ones maximizes the running index. For any number of completed
    # selection iterations, all other varying widths are fixed or largest
    # on that row, so it attains the combined read and selection peak.
    ip = 0
    while ip != selected:
        a, b = mem[ip : ip + 2]
        ip = tick(ip, 49 if -2 in (a, b) else None)
        peak = max(peak, size)
    # The read tail's TMP is either -1 or an unused raw byte.
    ignored_last = mem[base + 6] == -49

    def restore() -> None:
        nonlocal size
        for at, old in reversed(undo):
            mem[at] = old
        undo.clear()
        size = initial

    restore()

    # Each projected index has a feasible input row. Selection leaves
    # INDEX zero, COUNT=m-offset and the load operand at chunk_base+chunk.
    for index in range(projected):
        chunk, offset = divmod(index, m)
        last = index % 2
        write(base + 6, -49 if ignored_last else -last)
        write(base + 7, last)
        write(base + 8, -m if chunk else -last)
        write(base + 9, m - offset)
        write(base + 10, offset)
        write(load, src + chunk)
        ip = selected
        while ip < len(mem):
            if ip == div_test:
                dividend = mem[base + 11]
                quotient, remainder = divmod(dividend, 2)
                other = size - _width(dividend) - 1
                # TABLE falls as Q rises. The maximum for each Q width
                # occurs at its first value, immediately after a full pair.
                for power in range(quotient.bit_length()):
                    q = 1 << power
                    peak = max(peak, other + _width(q) + _width(dividend - 2 * q))
                write(base + 11, 0)
                write(base + 13, quotient)
                write(base + 14, remainder)
                ip = done
            else:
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
    elif cells[:3] == [0, 0, 3] and cells[4] == 49:
        memory = sum(map(_width, cells))
    else:
        # The complete read block adds six bits per input. The following
        # tests only replace ASCII bytes by narrower values or reset zero.
        memory = sum(map(_width, cells)) + 6 * n
    return {"P": memory, "R": len(cells)}
