"""The workspace proof reads named addresses and checks the emitted operands."""

import esolangs
from esolangs.generation import packed_decoder as packed
from tests.support.packed_decoder import packed_decoder


def _read_direct_layout(cells: list[int], inputs: int) -> packed.DirectLayout:
    """Recover reader choices, then check the assembled operands against the image."""
    names = list(packed._cell_values(1, direct=True))
    base = cells[1] - names.index("TMP")
    if not 0 < base <= len(cells) - len(names) or base % 3:
        raise ValueError("invalid packed data address")
    pos48 = base + names.index("POS48")
    reads = [pc for pc in range(0, base, 3) if cells[pc] == -1]
    if len(reads) != inputs:
        raise ValueError("invalid packed reader count")
    weights = [int(cells[pc + 3] == pos48) for pc in reads]
    m = sum(weights)
    if not m:
        raise ValueError("packed decoder reads no index bits")
    k = packed._chunk_shift(m)
    p = 1 << k
    pows = [-(1 << j) for j in range(p - 1, -1, -1)]
    asm = packed._Assembler()
    packed._emit_reads(asm, weights, direct=True)
    loads = packed._emit_decode(asm, direct=True)
    regions = packed.DirectLayout.at(asm, names, base, p)
    if base != regions.last_instruction + 3:
        raise ValueError("packed instructions do not end at the data region")
    expected, addresses, pow_base, chunks = packed._direct_layout(asm, names, pows, 0)
    packed._patch_loads(expected, loads, direct=True)
    for name, value in packed._cell_values(m, direct=True).items():
        expected[addresses[name]] = value
    for i, value in enumerate(pows):
        expected[pow_base + i] = value
    if cells[:chunks] != expected or len(cells) - chunks != (1 << (m - k)):
        raise ValueError(
            "packed image disagrees with its labelled instructions or data addresses"
        )
    return regions._replace(
        pow_load=3 * loads.pow_load,
        pow_inc=3 * loads.pow_inc,
    )


def test_relocated_named_cells_execute_and_corrupt_load_is_rejected(monkeypatch):
    table = "0110"
    values = packed._cell_values

    def relocated(n, *, direct):
        return dict(reversed(values(n, direct=direct).items()))

    monkeypatch.setattr(packed, "_cell_values", relocated)
    source = packed_decoder(table, direct=True)
    cells = list(map(int, source.split()))
    regions = _read_direct_layout(cells, 2)
    assert regions.cells["ZERO"] > regions.cells["OUT"]
    for row, bit in enumerate(table):
        assert esolangs.run("Subleq", source, stdin=f"{row:02b}").unwrap().output == bit
    cells[regions.chunk_load] += 1
