"""Native constant-span folds and their emitted sizes."""

import itertools
import random

import pytest

from esolangs.languages.slow_acv_mammalian import generator as boolean
from esolangs.languages.slow_acv_mammalian._mammalian_compact import compact_chain
from esolangs.languages.slow_acv_mammalian.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.witness_tables import dense

from .test_boolean_slow_acv_mammalian import _check_table


@pytest.mark.medium
def test_constant_halves_race_the_toggle_table() -> None:
    suffix = dense(3)
    for io in (255, 256):
        for digit, bit in enumerate("01", start=48):
            for side, table in enumerate((bit * 8 + suffix, suffix + bit * 8)):
                compact = boolean.slow_acv_mammalian(
                    table, cell_modulus=255, io_modulus=io
                )
                assert len(compact) < len(
                    compact_chain(table, 4, modulus=255, io_modulus=io)
                )
                for resume in ("at", "after"):
                    whole = boolean._toggles(table, 4, io, list(range(4)), resume)
                    folded = boolean._toggles(
                        suffix,
                        3,
                        io,
                        list(range(3)),
                        resume,
                        constant_half=(side, digit),
                    )
                    raced = boolean._toggle_or_counted(
                        table, 4, io, resume, boolean._lookups(table, 4)
                    )
                    assert len(raced) <= min(len(whole), len(folded))
                    _check_table(folded, table, io_modulus=io, leapfrog_resume=resume)
                    _check_table(
                        compact,
                        table,
                        cell_modulus=255,
                        io_modulus=io,
                        leapfrog_resume=resume,
                    )
    table = "0" * 128 + dense(7)
    assert (
        len(
            boolean._toggle_or_counted(
                table, 8, 255, "after", boolean._lookups(table, 8)
            )
        )
        == 31098
    )
    assert len(boolean.slow_acv_mammalian(table)) == 3094
    assert len(boolean.slow_acv_mammalian(table, cell_modulus=255)) == 171587


def _ignoring(table: str, position: int) -> str:
    """``table`` with an ignored input inserted at ``position``."""
    n = len(table).bit_length()
    return "".join(
        table[
            (row >> (n - position) << (n - 1 - position))
            | row % (1 << (n - 1 - position))
        ]
        for row in range(1 << n)
    )


@pytest.mark.slow
def test_constant_half_folds_read_an_ignored_input() -> None:
    # The fold keys on the physical first input; an ignored one behind it
    # stays in the remaining table, which both builders must still read.
    # Position 1 sits between the lead and the next essential input.
    rest = "".join(random.Random(5).choices("01", k=8))
    cases = zip(
        itertools.product("01", (0, 1)), (1, 2, 4, 1), (255, 256, 256, 255), strict=True
    )
    for (bit, side), ignored, io in cases:
        digit = 48 + int(bit)
        table = _ignoring(bit * 8 + rest if side == 0 else rest + bit * 8, ignored)
        fold = boolean._constant_half(table, 5)
        assert fold is not None
        remaining, half = fold
        assert half == (side, digit)
        for resume in ("at", "after"):
            sources = {
                256: boolean._toggles(
                    remaining, 4, io, list(range(4)), resume, constant_half=half
                ),
                255: compact_chain(
                    remaining, 4, modulus=255, io_modulus=io, constant_half=half
                ),
            }
            for cell, source in sources.items():
                _check_table(
                    source,
                    table,
                    cell_modulus=cell,
                    io_modulus=io,
                    leapfrog_resume=resume,
                )


@pytest.mark.slow
def test_constant_quarter_banks_the_live_offsets() -> None:
    n = 4
    rng = random.Random(1847)
    for quarter, digit in itertools.product(range(4), (0, 1)):
        parts = ["".join(rng.choices("01", k=4)) for _ in range(4)]
        parts[quarter] = str(digit) * 4
        table = "".join(parts)
        live = "".join(part for i, part in enumerate(parts) if i != quarter)
        fold = (quarter, 48 + digit)
        for cell, io in ((255, 255), (255, 256), (256, 256)):
            source = compact_chain(
                live, n - 2, modulus=cell, io_modulus=io, constant_quarter=fold
            )
            # Both digits per quarter; one resume each keeps the band's cost.
            _check_table(
                source,
                table,
                cell_modulus=cell,
                io_modulus=io,
                leapfrog_resume=("at", "after")[digit],
            )


@pytest.fixture(scope="module")
def public_quarter() -> tuple[str, str]:
    span = 1 << 14
    rng = random.Random(1847)
    table = "0" * span + "".join(rng.choices("01", k=4 * span))[span:]
    # At cell modulus 256 the toggle table beats the quarter fold.
    source = boolean.slow_acv_mammalian(table, cell_modulus=255)
    assert len(source) == 3471653
    return source, table


@pytest.mark.medium
@pytest.mark.parametrize(
    ("quarter", "offset"), [(0, 0), (0, -1), (1, 0), (2, 7), (3, -1)]
)
def test_public_constant_quarter(
    quarter: int, offset: int, public_quarter: tuple[str, str]
) -> None:
    # The public race picks a quarter only from n=15-16. CI run 47607960331
    # lost the worker when all five rows shared one coverage test deadline.
    source, table = public_quarter
    span = 1 << 14
    row = quarter * span + offset % span
    io = ScriptedIO(f"{row:016b}")
    run(source, io, cell_modulus=255, io_modulus=255)
    assert io.getvalue() == table[row]
    assert io.reads == 16
