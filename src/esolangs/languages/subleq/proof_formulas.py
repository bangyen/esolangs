"""Snapshot-bit bounds."""

from esolangs.generation.branch_decoder import tree_steps
from esolangs.generation.packed_decoder import (
    _chunk_shift,
    _sbleq_constant,
    read_direct_layout,
)

bl = int.bit_length


def execution_terms(n: int, program: str) -> dict[str, int]:
    """E: the worst row below the arity where parity keeps its tree; W: chunk rows."""
    if n >= 7:
        return {"E": 0, "W": 1 << _chunk_shift(n)}
    return {"E": _small_steps(n, program), "W": 0}


def _pair(cells: list[int]) -> tuple[int, list[int]] | None:
    """The essential count and cell values of a two-rows-a-cell lookup."""
    if cells[:2] != [0, 0] or cells[3:7] != [48, 0, 0, 2]:
        return None
    m = cells[2] - 8
    return m, cells[len(cells) - (1 << (m - 1)) :]


def _pair_steps(n: int, m: int, values: list[int]) -> int:
    """The jump in, the reads, load and branch, the longer route, print and halt.

    A 1 adds its weight; the interval route takes four instructions to a 3.
    """
    return max(
        m + n + 4 + j.bit_count() + (4 if value == 3 else 2)
        for j, value in enumerate(values)
    )


def _small_steps(n: int, program: str) -> int:
    cells = list(map(int, program.split()))
    if cells[0] == -1:
        return n + 1
    if (pair := _pair(cells)) is not None:
        return _pair_steps(n, *pair)
    if cells[3] == 48:
        return n + 2 * (cells[2] - 6) + 4
    return tree_steps(cells, n, direct=True)


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Measure the memory image and the active reader/decoder layout."""
    cells = [int(word) for word in program.split()]
    image = sum(bl(v) + (v == 0) + (v < 0) for v in cells)
    size = len(cells)
    if (pair := _pair(cells)) is not None:
        m, values = pair
        data = size - len(values)
        # After the load: the last input's byte (+5), the loaded value's
        # negation and the load address, and TMP's byte (+5) if an ignored
        # read follows the last tested one; every later write narrows.
        at, trailing = cells[2], 0
        for _ in range(n):
            tested = cells[at : at + 5] == [-1, 4, 0, 3, 4]
            ignored = cells[at : at + 3] == [-1, 4, 0] and not tested
            trailing = 0 if tested else trailing or ignored
            at += 9 if tested else 3
        growth = (
            5
            + 5 * trailing
            + max(bl(data + j) - bl(data) + bl(value) for j, value in enumerate(values))
        )
        terms = {"B": image, "P": data - 3, "G": growth}
        return terms | dict.fromkeys("KMIAD", 0)
    if cells[0] == 0:
        if cells[3] == 48:
            m = cells[2] - 6
            data = size - (1 << m)
            load = data - 9
            last_active = cells[load - 3 : load] != [-1, 4, 0]
            # At the last raw-byte read TMP gains five bits. On the
            # all-ones prefix the pointer already includes every prior weight.
            growth = 5 + bl(data + (1 << m) - 1 - last_active) - bl(data)
            pc = data - 3
        else:
            growth = 6 * n + 5
            pc = size - 3
    elif cells[:2] == [-1, 0]:
        if not any(
            cells == list(map(int, _sbleq_constant(n, bit, direct=True).split()))
            for bit in "01"
        ):
            raise ValueError("invalid constant reader")
        growth = 4
        pc = size
    else:
        return _packed_workspace(n, cells, image)
    return {"B": image, "P": pc, "G": growth, "K": 0, "M": 0, "I": 0, "A": 0, "D": 0}


def _packed_workspace(n: int, cells: list[int], image: int) -> dict[str, int]:
    regions = read_direct_layout(cells, n)
    if (
        cells[regions.chunk_load] != regions.chunks
        or cells[regions.pow_load] != regions.pows
        or cells[regions.pow_inc + 1] != regions.pow_load
        or cells[regions.reader : regions.reader + 3] != [-1, regions.cells["TMP"], 0]
    ):
        raise ValueError(
            "packed reader or self-modifying load points outside its region"
        )
    m = cells[regions.cells["N"]]
    k = _chunk_shift(m)
    p = 1 << k
    chunks_count = 1 << (m - k)
    first_chunk = regions.chunks
    last_chunk = first_chunk + chunks_count - 1
    first_pow = regions.pows
    last_pow = first_pow + p - 1
    d_load = (bl(last_chunk) - bl(first_chunk)) + (bl(last_pow) - bl(first_pow))
    # Peak during reads: TMP (-49 -> +6), CHUNK_IDX (+m-k-1), BIT_IDX (+max(0,k-1)),
    # NEG (-(2^(m-k)-1) -> +m-k).
    read_growth = 6 + (m - k - 1) + max(0, k - 1) + (m - k)
    # Peak during bit_loop: TABLE (-2^(P-1) -> +P), TMP (+P-1), NEG (+P-1),
    # CHUNK_IDX (+m-k-1), BIT_IDX (+k).
    loop_growth = 3 * p + m - 3
    return {
        "B": image,
        "P": regions.last_instruction,
        "G": 0,
        "K": 1,
        "M": m,
        "I": int(regions.reader + 3 == regions.decoder),
        "A": max(read_growth, loop_growth),
        "D": d_load,
    }
