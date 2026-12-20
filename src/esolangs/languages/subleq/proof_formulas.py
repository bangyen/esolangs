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


def _small_steps(n: int, program: str) -> int:
    cells = list(map(int, program.split()))
    if cells[0] == -1:
        return n + 1
    if cells[3] == 48:
        return n + 2 * (cells[2] - 6) + 4
    return tree_steps(cells, n, direct=True)


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Measure the memory image and the active reader/decoder layout."""
    cells = [int(word) for word in program.split()]
    image = sum(bl(v) + (v == 0) + (v < 0) for v in cells)
    size = len(cells)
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
