"""Worst-case witness builders: the catalogue's second half.

:mod:`tests.proofs._witnesses` re-exports every name here and keeps
the registries (``_WITNESSES``, ``_SPARSE_ROWS``) that name them; the
builders live apart so that file stays under the size cap.  Each
builder keeps the ``language-owners`` marker the removal tooling
cuts on, exactly as in the parent module.
"""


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
