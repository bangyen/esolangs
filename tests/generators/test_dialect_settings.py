"""Every dialect combination's generator answers past the small corpus.

The race test runs non-default settings on tables of at most six inputs,
which never reach a generator's power-of-two row blocks.  SLOW ACV
MAMMALIAN's toggle table abutted its 255-slot blocks there, so under
``leapfrog_resume="at"`` the first row of each block ran the previous
block's last slot: seed 1's n=9 table answered rows 128, 256 and 384
wrongly (fixed in b1c0819dd).  Rows beside every multiple of 64 reach
those block edges.
"""

import random
from itertools import product

import pytest

import esolangs
from esolangs import ExecutionLimits
from esolangs.registry import LANGUAGES
from tests.support.witness_tables import row_bits

_N = 9
_LIMITS = ExecutionLimits(max_steps=2 * 10**7)


def _dialects() -> list[str]:
    return sorted(
        name
        for name, lang in LANGUAGES.items()
        if lang.backend and esolangs.describe(name).dialect_settings
    )


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "SLOW ACV MAMMALIAN under leapfrog_resume=at answered n=9 block-edge rows "
    "128, 256, 384 wrongly (b1c0819dd)"
)
@pytest.mark.parametrize("name", _dialects())
def test_every_dialect_answers_its_block_edges(name: str) -> None:
    """Each combination of settings answers every row beside a multiple of 64."""
    dialect = dict(esolangs.describe(name).dialect_settings)
    rows = sorted(
        {r for b in range(0, 1 << _N, 64) for r in (b - 1, b, b + 1) if r >= 0}
        | {(1 << _N) - 1}
    )
    for values in product(*(entry["choices"] for entry in dialect.values())):
        chosen = dict(zip(dialect, values, strict=True))
        settings = esolangs.Language(name).settings(**chosen)
        for seed in (1, 2):
            table = format(random.Random(seed).getrandbits(1 << _N), f"0{1 << _N}b")
            artifact = esolangs.generate(name, table, settings=settings)
            for row in rows:
                answer = artifact.evaluate(row_bits(row, _N), limits=_LIMITS).answer
                assert answer == table[row], (name, chosen, seed, row)
