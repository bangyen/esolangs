"""Native constant-span folds and their emitted sizes."""

import random

import pytest

from esolangs.languages.slow_acv_mammalian import generator as boolean
from esolangs.languages.slow_acv_mammalian._mammalian_compact import compact_chain
from tests.support.witness_tables import dense

from .test_boolean_slow_acv_mammalian import _check_table


def test_constant_halves_race_the_positional_bank() -> None:
    suffix = dense(3)
    for io in (255, 256):
        for digit, bit in enumerate("01", start=48):
            for side, table in enumerate((bit * 8 + suffix, suffix + bit * 8)):
                positional = boolean._positional_256(table, 4, io, list(range(4)))
                folded = boolean._positional_256(
                    suffix, 3, io, list(range(3)), constant_half=(side, digit)
                )
                assert boolean.slow_acv_mammalian(table, io_modulus=io) == min(
                    positional, folded, key=len
                )
                compact = boolean.slow_acv_mammalian(
                    table, cell_modulus=255, io_modulus=io
                )
                assert len(compact) < len(
                    compact_chain(table, 4, modulus=255, io_modulus=io)
                )
                for resume in ("at", "after"):
                    _check_table(folded, table, io_modulus=io, leapfrog_resume=resume)
                    _check_table(
                        compact,
                        table,
                        cell_modulus=255,
                        io_modulus=io,
                        leapfrog_resume=resume,
                    )
    table = "0" * 128 + dense(7)
    assert len(boolean.slow_acv_mammalian(table)) == 149499
    assert len(boolean.slow_acv_mammalian(table, cell_modulus=255)) == 351239


@pytest.mark.medium
def test_constant_quarter_banks_the_live_offsets() -> None:
    n = 4
    rng = random.Random(1847)
    for quarter in range(4):
        parts = ["".join(rng.choices("01", k=4)) for _ in range(4)]
        parts[quarter] = str(quarter & 1) * 4
        table = "".join(parts)
        live = "".join(part for i, part in enumerate(parts) if i != quarter)
        fold = (quarter, 48 + (quarter & 1))
        for cell, io in ((256, 255), (255, 255), (255, 256), (256, 256)):
            source = (
                boolean._quarter_256(live, n - 2, fold)
                if (cell, io) == (256, 255)
                else compact_chain(
                    live, n - 2, modulus=cell, io_modulus=io, constant_quarter=fold
                )
            )
            for resume in ("at", "after"):
                _check_table(
                    source,
                    table,
                    cell_modulus=cell,
                    io_modulus=io,
                    leapfrog_resume=resume,
                )
    rng = random.Random(1847)
    span = 1 << 14
    table = "0" * span + "".join(rng.choices("01", k=4 * span))[span:]
    assert len(boolean.slow_acv_mammalian(table)) == 6229008
