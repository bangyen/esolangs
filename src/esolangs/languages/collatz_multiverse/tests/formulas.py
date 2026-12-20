"""Collatz Multiverse source-size terms and attaining tables."""

import random
import re
from itertools import product

from esolangs.languages.collatz_multiverse.horner import (
    RENAMED,
    cell_bits,
    horner_lines,
)

#: Proved worst sizes at n = 5..9; language.toml cites each certificate.
_PROVED = {5: 2082, 6: 3412, 7: 4126, 8: 5238, 9: 7427}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """The proved n = 5..9 maxima P and the cells' bound H from ten inputs."""
    return {"P": _PROVED.get(n, 0), "H": _cells_bound(n) if n >= 10 else 0}


def _cells_bound(n: int) -> int:
    """The frame around the cells, then their lines, every name at its longest.

    A byte used u times takes min(2u, 2 + u) lines, concave in u, so 256 bytes
    used alike take the most.  Longer repeated blocks are constants only where
    that saves lines, and a multiplier a size takes three.
    """
    digits = "".join(map("".join, product("01", repeat=4)))
    lines = horner_lines(digits * (1 << (n - 6)), n, list(range(n)))
    repeats = [at for at, line in enumerate(lines) if line.startswith("u")]
    cells = lines.index("i=z x+k1,NOT PRINT.")
    reads = lines.index("w0=z x+input,NOT PRINT.")
    frame = lines[: min([*repeats, cells])] + lines[reads:]
    # Constants past 2,752 names take three characters.
    bytes_, blocks = 1 << (n - 3), 272 + ((1 << n) // 16)
    width = 2 if blocks < 2700 else 3
    stored = f"A[i]=z x+{'a' * width},NOT PRINT.\ni={'a' * width} x+aa,NOT PRINT.\n"
    pushed = f"{'a' * width}={'a' * width} x+{'a' * width},NOT PRINT.\n"
    return (
        sum(len(re.sub(RENAMED, "a" * width, line)) + 1 for line in frame)
        + len("i=z x+aa,NOT PRINT.\n")
        + (1 << (n - cell_bits(n))) * len(stored)
        + min(2 * bytes_, bytes_ + 515 + 3 * cell_bits(n)) * len(pushed)
        - 1
    )


def size_witness(n: int) -> str:
    """Every byte as often, shuffled: few repeats longer than a byte."""
    assert n >= 11
    cells = [f"{byte % 256:08b}" for byte in range(1 << (n - 3))]
    random.Random(4).shuffle(cells)
    return "".join(cells)
