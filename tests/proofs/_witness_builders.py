"""Worst-case witness builders: the catalogue's second half.

:mod:`tests.proofs._witnesses` re-exports every name here and keeps
the registries (``_WITNESSES``, ``_SPARSE_ROWS``) that name them; the
builders live apart so that file stays under the size cap.  Each
builder keeps the ``language-owners`` marker the removal tooling
cuts on, exactly as in the parent module.
"""


# language-owners: ["S*bleq"]
def _sbleq_worst(n: int) -> str:
    """Decoder-wide chunks, each the widest decimal, from a golden-ratio walk."""
    from esolangs.generation.packed_decoder import _chunk_shift

    k = _chunk_shift(n)
    p = 1 << k
    chunks = 1 << (n - k)
    low = 10 ** (len(str((1 << p) - 1)) - 1)
    span = (1 << p) - low
    golden = 0x9E3779B97F4A7C15F39CC0605CEDC835
    return "".join(f"{low + (j * golden) % span:0{p}b}" for j in range(chunks))


# language-owners: ["Forbin"]
def _forbin_worst(n: int) -> str:
    """The b = 7 build's worst: 2^(n-7) distinct nonconstant 128-entry blocks.

    Block j is j + 1 in binary; the race reaches it only at n = 12, 13.

    Below n = 7 the one-hot table: the whole table is one nonconstant block.
    """
    if n < 7:
        return "0" * ((1 << n) - 1) + "1"
    return "".join(format(j + 1, "0128b") for j in range(1 << (n - 7)))


# language-owners: ["BFStack"]
def _bfstack_block(i: int, e: int) -> str:
    """2^e rows alternating from 1, repeating once: the worst block, distinct by ``i``.

    Every row but the repeat changes the answer, the last one included, so
    the decoder unwinds S - 2 changes from row S - 1 and the start bit is 1.
    A repeat at a multiple of 4 leaves the second input inessential, so the
    ``i``-th repeat row skips them (191 rows of 256).
    """
    rows = 2**e
    at = (
        [j for j in range(1, rows - 1) if j % 4][i % (rows - 2 - (rows - 2) // 4)]
        if e == 8
        else 1
    )
    bits = [1]
    for row in range(1, rows):
        bits.append(bits[-1] if row == at else 1 - bits[-1])
    return "".join(map(str, bits))
