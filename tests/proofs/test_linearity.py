"""The scaling audit must agree with the registry and the suite."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import fields

import pytest

from esolangs import GeneratorCapError
from esolangs.registry import BY_BOOLEAN
from tests.proofs._ledger import UNSETTLED_SCALING
from tests.proofs._ledger import load as load_ledger
from tests.proofs._roadmap import SETTLED, TOTAL, Audit, AuditRow, load
from tests.proofs.deep import execution
from tests.proofs.deep.execution import EXEMPT as _EXECUTION_EXEMPT
from tests.proofs.deep.execution import exempt_generators as execution_exempt
from tests.proofs.deep.linearity import (
    REREAD_OVERRIDE,
    _fails,
    _series,
    exempt_generators,
    judge,
)
from tests.support.witness_tables import parity

#: Every verdict the audit's three scaling columns are allowed to carry.
#: Listed so a typo cannot quietly reclassify a row: anything unrecognized
#: reads as "not settled", which would silently *exempt* a generator from the
#: bound.  The totality column carries the ledger's own labels instead.
_VERDICTS = SETTLED | {"Measured", "Open", "Language lower bound"}
_TOTALITY_VERDICTS = {TOTAL, "Cap", "Exception"}


@pytest.fixture(scope="module")
def audit() -> Audit:
    """The parsed scaling audit, read once for the module."""
    return load()


def test_the_audit_names_real_generators(audit: Audit) -> None:
    """Every row names a generator the registry actually has."""
    names = {lang.name for lang in BY_BOOLEAN.values()}
    assert {row.generator for row in audit.rows} <= names


def test_every_audit_verdict_is_a_known_one(audit: Audit) -> None:
    """An unrecognized verdict would silently exempt a row from the bound."""
    for row in audit.rows:
        assert row.totality in _TOTALITY_VERDICTS, row
        assert row.generation_time in _VERDICTS, row
        assert row.output_size in _VERDICTS, row


def test_the_audit_holds_only_unresolved_rows(audit: Audit) -> None:
    """Rows leave the table when they close, so every row left is open."""
    assert all(row.is_open for row in audit.rows)
    assert audit.unsettled <= {row.generator for row in audit.rows}


def test_every_audit_column_has_an_open_cell(audit: Audit) -> None:
    """Columns leave too: Execution time sat ``Linear`` on every row."""
    for axis in (f.name for f in fields(AuditRow) if f.name != "generator"):
        closed = {TOTAL} if axis == "totality" else SETTLED
        assert any(getattr(row, axis) not in closed for row in audit.rows), axis


def test_the_totality_column_is_the_ledger(audit: Audit) -> None:
    """A ``Cap`` or ``Exception`` cell is ``proofs/index.md``'s label, spelled twice."""
    ledger = {
        row.generator: next(lab for lab in ("cap", "exception") if lab in row.labels)
        for row in load_ledger().rows
        if "cap" in row.labels or "exception" in row.labels
    }
    audited = {
        row.generator: row.totality.lower()
        for row in audit.rows
        if row.totality != TOTAL
    }
    assert audited == ledger


def test_the_scaling_column_is_the_audit(audit: Audit) -> None:
    """A ledger row's scaling is ``lower bound`` or ``measured`` iff it is audited."""
    ledger = load_ledger()
    unsettled = {
        row.generator
        for row in ledger.rows
        if row.scaling_evidence in UNSETTLED_SCALING
    }
    audited = {
        row.generator
        for row in audit.rows
        if row.generation_time not in SETTLED or row.output_size not in SETTLED
    }
    assert unsettled == audited
    bounded = {
        row.generator for row in ledger.rows if row.scaling_evidence == "lower bound"
    }
    assert bounded == {
        row.generator
        for row in audit.rows
        if "Language lower bound" in (row.generation_time, row.output_size)
    }


def test_the_exempt_set_is_read_from_both_documents(audit: Audit) -> None:
    """The bound's exemptions come from the status manifest and
    ``proofs/index.md``."""
    exempt = exempt_generators()
    ledger = load_ledger()
    qualified = {
        row.generator
        for row in ledger.rows
        if "cap" in row.labels or "exception" in row.labels
    }
    assert set(exempt) == audit.unsettled | qualified
    assert set(exempt) <= {lang.name for lang in BY_BOOLEAN.values()}
    # Every exemption carries a reason naming which document granted it.
    assert all(why for why in exempt.values())


def test_only_cap_rows_leave_execution_unmeasured() -> None:
    """Only cap and exception rows, excused below MIN_RUNGS, may be ``unmeasured``."""
    exempt = execution_exempt()
    ledger = load_ledger()
    qualified = {
        row.generator
        for row in ledger.rows
        if "cap" in row.labels or "exception" in row.labels
    }
    unmeasured = {
        row.generator for row in ledger.rows if row.execution_class == "unmeasured"
    }
    assert set(exempt) == set(_EXECUTION_EXEMPT) | qualified
    assert unmeasured <= set(exempt)
    assert all(why for why in exempt.values())


def _judged(size: Callable[[int, str], int]) -> str:
    """Why a stand-in emitting ``size(n, table)`` characters fails, or ""."""

    def build(table: str) -> str:
        return "x" * size(len(table).bit_length() - 1, table)

    return _fails(judge(build, "stand-in", area=False))


def test_every_shape_needs_a_linear_reading() -> None:
    """``T log T`` on sparse tables only passed on the dense and parity shapes."""

    def sparse_only(n: int, table: str) -> int:
        return len(table) * (n if 8 * table.count("1") < len(table) else 17)

    assert "on sparse" in _judged(sparse_only)


def test_a_shape_without_a_reading_fails() -> None:
    """A series too short to read on one shape was skipped."""

    def refusing(n: int, table: str) -> int:
        if n > 4 and table.count("1") * 8 < len(table):
            raise GeneratorCapError("sparse stops here")
        return 17 * len(table)

    assert _judged(refusing) == "no reading on sparse"


def test_a_late_route_change_is_climbed_past_and_a_bump_reread() -> None:
    assert not _judged(lambda n, t: (40 if n < 11 else 17) * len(t) // 4)
    assert not _judged(lambda n, t: 17 * len(t) + (900 if n >= 12 else 0))


def test_a_deeper_reread_is_per_generator() -> None:
    """A bump settling past ``REREAD`` passes only where a package asks for more."""

    def bumped(table: str) -> str:
        n = len(table).bit_length() - 1
        return "x" * (17 * len(table) + (20000 if n >= 12 else 0))

    assert "on dense at n=14" in _fails(judge(bumped, "stand-in", area=False))
    assert not _fails(judge(bumped, "stand-in", area=False, reread=4))
    assert all(isinstance(v, int) and v > 0 for v in REREAD_OVERRIDE.values())


def test_parities_on_different_routes_are_read_apart() -> None:
    """BrainIf's shape: every adjacent step changes route."""
    assert not _judged(lambda n, t: 9 * len(t) if n % 2 else 400 + 15 * n)
    assert _judged(lambda n, t: n * len(t) if n % 2 else 400 + 15 * n)


def _raising(error: Exception) -> Callable[[str], str]:
    """A linear generator that raises ``error`` past eleven inputs."""

    def build(table: str) -> str:
        if len(table) > 1 << 11:
            raise error
        return table

    return build


def test_only_a_cap_ends_a_series() -> None:
    """A ``ValueError`` read as a ceiling, so the rungs below it passed."""
    capped = _series(_raising(GeneratorCapError("cap")), parity, 13, area=False)
    assert capped[-1][0] == 11
    with pytest.raises(ValueError, match="bug"):
        _series(_raising(ValueError("bug")), parity, 13, area=False)


def test_a_row_past_the_step_cap_is_not_dropped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """It left the maximum, so the slowest row never counted."""
    monkeypatch.setattr(execution, "STEP_CAP", 1)
    growth = execution.measure("brainfuck", "brainfuck")
    assert growth.error.startswith("UnfinishedError")
