"""The registry-wide workspace contract: written state against table length."""

from __future__ import annotations

import sys
from collections.abc import Callable, Hashable
from dataclasses import dataclass
from pathlib import Path
from typing import cast

# Run as a script (not under pytest), the repo root is not on the path.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from esolangs import GeneratorCapError, describe, encode_inputs, generate
from esolangs.debugger import make_vm
from esolangs.operations.instantiation import instantiate
from esolangs.registry import BY_BOOLEAN
from esolangs.runtime._state import WorkspaceSnapshot
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.vm import complete_vm
from scripts.benchmark import WrittenState
from tests.proofs._ledger import load as load_ledger
from tests.proofs.deep import deep_arities
from tests.proofs.deep.execution import (
    DENSE_ARITY,
    LOG_GROWTH,
    MAX_GROWTH,
    MIN_RUNGS,
    POLY_GROWTH,
    SQRT_GROWTH,
    STEP_CAP,
    STEP_GROWTH,
    WINDOW,
    UnfinishedError,
    _dense,
    _growth,
    _rows,
    _step_growth,
    exempt_generators,
    run_to_answer,
)
from tests.proofs.deep.linearity import REGIME_BAND, _regime_start
from tests.support.witness_tables import parity as _parity
from tests.support.witness_tables import row_bits

#: Written bits up to which every command is captured.  A capture copies the
#: state, so past this the gap is a thousandth of its bits: Jumpless Language's
#: 115,000 cells at n=6 took 2 s a capture, 570,000 times.
EXACT_BITS = 10_000

#: Cost band; see ``__main__.py``.
BAND = "by-hand"
COST = 140.0

BOUND = {
    "poly n": POLY_GROWTH,
    "sqrt T": SQRT_GROWTH,
    "linear": MAX_GROWTH,
    "T log T": LOG_GROWTH,
}

#: ``poly n`` rows whose dense increments may outgrow ``STEP_GROWTH`` at
#: these arities, by language id; each reason is in the fixture.
STEP_EXEMPT = frozenset(deep_arities("workspace_step_exempt"))

# language-owners: ["BFStack", "FALSE"]
#: Arity ceilings, fixed for the reason ``linearity.py`` gives.  Written
#: state is recounted every step, so a rung costs ~4x the last: 9 throughout
#: was 207s.  Lowered where a generator's top rung passed ~3s; FALSE and
#: BFStack keep 9, since their poly n fit (x1.49, x1.48) is steeper lower down.
MAX_ARITY = 8
ARITY_OVERRIDE = deep_arities("workspace")


@dataclass
class Growth:
    """One generator's measured written-state growth."""

    generator: str
    workspace: str
    ratio: float | None = None
    arity: int = 0
    bits: int = 0
    reason: str = ""
    step: float | None = None
    #: As ``execution.Growth.error``.
    error: str = ""


def _written(name: str, table: str) -> int | None:
    """Worst sampled row's peak written bits, or ``None`` if no row is sampled."""
    facts = describe(name)
    halts = None
    if facts.answer_mode == "termination":
        halts = str(list(facts.answer_encoding).index("halts"))
    inputs = len(table).bit_length() - 1
    program = generate(name, table, width=None)
    worst: int | None = None
    sampled = _rows(table, halts)
    if not sampled:
        return None
    # First, middle and last of the execution sample: a rung recounts the
    # written state every step, and seven rows put the band at 126s.
    for row in sorted({sampled[0], sampled[len(sampled) // 2], sampled[-1]}):
        bits = row_bits(row, inputs)
        if facts.parameterized:
            source, stdin = instantiate(name, program, bits, width=None), ""
        else:
            source, stdin = program, encode_inputs(name, bits, truth_table=table)
        machine = make_vm(name, source, stdin=stdin)
        state = WrittenState(_capture_workspace(machine))

        def sample(capture: Hashable, state: WrittenState = state) -> int:
            state.sample(cast(WorkspaceSnapshot, capture))
            return state.bits // 1000 if state.bits > EXACT_BITS else 1

        steps = run_to_answer(machine, STEP_CAP, sample)
        if steps is None:
            raise UnfinishedError(f"row {row} of n={inputs} passed {STEP_CAP} commands")
        if machine.dumps_on_the_post_halt_step:
            complete_vm(machine, max_steps=0)
        state.sample(_capture_workspace(machine))
        if worst is None or state.bits > worst:
            worst = state.bits
    return worst


def _without_dips(series: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """``series`` without rungs that dip out of the route band and straight back.

    Three sampled rows make dense written state noisy: BFStack read 1390 bits
    at n=8, 377 at n=9 and 1598 at n=10, and the two jumps registered as route
    changes, leaving too few rungs.  Only dips go: a low reading cannot hide
    growth, a high one can, so a spike stays and still counts.
    """
    lo, hi = REGIME_BAND

    def dip(i: int) -> bool:
        (_, before), (_, here), (_, after) = series[i - 1 : i + 2]
        return here < before * lo and here < after and lo <= after / before <= hi

    return [
        row for i, row in enumerate(series) if not 0 < i < len(series) - 1 or not dip(i)
    ]


def _self_check() -> tuple[float, float, float]:
    """Run the fit on ``n**2``, ``T`` and ``T log T`` bit series."""
    window = list(range(5, 5 + WINDOW))
    poly = _growth([(n, n * n) for n in window])
    linear = _growth([(n, 2**n) for n in window])
    log = _growth([(n, 2**n * n) for n in window])
    quadratic = _growth([(n, 4**n) for n in window])
    assert poly <= POLY_GROWTH, f"n**2 control read x{poly}"
    assert POLY_GROWTH < linear <= MAX_GROWTH, f"T control read x{linear}"
    assert MAX_GROWTH < log <= LOG_GROWTH < quadratic, f"T log T control read x{log}"
    # A dip between agreeing neighbours goes; a spike, a step to a new level
    # and a dip that never recovers all stay.
    dip = [(8, 1390), (9, 377), (10, 1598), (11, 1636)]
    assert _without_dips(dip) == [dip[0], *dip[2:]]
    for kept in (
        [(8, 1390), (9, 6000), (10, 1598)],
        [(8, 1390), (9, 377), (10, 400)],
        [(8, 100), (9, 40), (10, 600)],
    ):
        assert _without_dips(kept) == kept, kept
    return poly, linear, log


def measure(
    key: str,
    name: str,
    workspace: str,
    table: Callable[[int], str] = _parity,
    ceiling: int = MAX_ARITY,
) -> Growth:
    """Worst per-input written-state growth, past any route change."""
    # language-owners: ["BFStack", "FALSE"]
    # An override above MAX_ARITY is a floor (FALSE, BFStack need the rungs),
    # one below it a cap (slow to step); the dense pass raises the ceiling.
    override = ARITY_OVERRIDE.get(key)
    if override is None:
        top = ceiling
    elif override > MAX_ARITY:
        top = max(override, ceiling)
    else:
        top = override
    series: list[tuple[int, int]] = []
    for n in range(1, top + 1):
        try:
            bits = _written(name, table(n))
        except GeneratorCapError:
            break  # the documented ceiling
        except Exception as exc:  # reported per language, the others still measured
            error = f"{type(exc).__name__}: {exc}"
            return Growth(name, workspace, error=error)
        if bits:
            series.append((n, bits))
    if len(series) < MIN_RUNGS:
        return Growth(name, workspace, reason="too few arities produced a halting row")
    readings = _without_dips(series)
    start = _regime_start(readings)
    past = [row for row in readings if row[0] >= start]
    if len(past) < MIN_RUNGS:
        return Growth(
            name, workspace, reason="too few rungs past the last route change"
        )
    return Growth(
        name,
        workspace,
        _growth(past[-WINDOW:]),
        past[-1][0],
        past[-1][1],
        # Increments need consecutive rungs; a dip already makes this abstain.
        step=_step_growth([row for row in series if row[0] >= start]),
    )


def main() -> int:
    """Measure every measured-class row and check it against its bound."""
    by_display = {lang.name: key for key, lang in BY_BOOLEAN.items()}
    rows = load_ledger().rows
    assert {row.generator for row in rows} == set(by_display), "ledger != registry"

    poly, linear, log = _self_check()
    print(f"control: n**2 x{poly:.3f}, T x{linear:.3f}, T log T x{log:.3f}\n")

    measured = []
    for row in rows:
        if row.workspace_class not in BOUND:
            continue
        key = by_display[row.generator]
        growth = measure(key, row.generator, row.workspace_class)
        # Parity has n ANF terms and can miss the worst row, so every claim
        # must survive a dense table: keep the worse reading.  A poly n row
        # must reach one (to DENSE_ARITY); others keep parity when too short.
        poly = row.workspace_class == "poly n"
        dense = measure(
            key,
            row.generator,
            row.workspace_class,
            _dense,
            DENSE_ARITY if poly else MAX_ARITY,
        )
        if growth.error or dense.error:
            measured.append(growth if growth.error else dense)
            continue
        if (dense.ratio is None and poly) or (
            dense.ratio is not None and (growth.ratio or 0) < dense.ratio
        ):
            growth = dense
        step = dense.step
        if poly and step is not None and step > STEP_GROWTH:
            if key in STEP_EXEMPT:
                print(f"  {row.generator}: x{step:.3f} steps, exempt below its cap")
            else:
                growth = Growth(
                    row.generator,
                    row.workspace_class,
                    reason=f"dense increments grow x{step:.3f}, a hidden T",
                )
        measured.append(growth)
    # A cap row has no asymptotic growth to fit: Unary's generation cap stops
    # it at n = 2, below MIN_RUNGS.  Its formula is proved in tests/proofs; a
    # cap row that does measure is still held to its class.
    exempt = exempt_generators()
    print(f"Workspace contract: {len(measured)} generators\n")
    print(f"  {'generator':30s} {'class':7s} {'growth':>7s} {'bits':>8s}")
    for row in sorted(measured, key=lambda r: -(r.ratio or 0)):
        if row.ratio is None:
            tag = "  [exempt]" if row.generator in exempt else ""
            print(
                f"  {row.generator:30s} {row.workspace:7s} UNPROVEN  "
                f"{row.error or row.reason}{tag}"
            )
            continue
        print(
            f"  {row.generator:30s} {row.workspace:7s} x{row.ratio:6.3f} "
            f"{row.bits:8d}  n={row.arity}"
        )
    skipped = [row for row in rows if row.workspace_class not in BOUND]
    print(f"\n{len(skipped)} unmeasured:")
    for row in skipped:
        print(f"  {row.generator:30s} {row.workspace_clause}")

    failures = [
        row
        for row in measured
        if row.error
        or (row.ratio is None and row.generator not in exempt)
        or (row.ratio is not None and row.ratio > BOUND[row.workspace])
    ]
    if failures:
        print(f"\n{len(failures)} generator(s) exceed their workspace class:")
        for row in failures:
            why = row.error or row.reason or f"x{row.ratio:.3f}"
            print(f"  {row.generator}: {why}")
        return 1
    print(f"\nall {len(measured)} measured generators inside their class")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
