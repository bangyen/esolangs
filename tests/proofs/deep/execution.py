"""The registry-wide execution contract: commands run against table length."""

from __future__ import annotations

import itertools
import random
import sys
from collections.abc import Callable, Hashable
from dataclasses import dataclass
from math import log2
from pathlib import Path

# Run as a script (not under pytest), the repo root is not on the path.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from esolangs import GeneratorCapError, describe, encode_inputs, generate
from esolangs.debugger import make_vm
from esolangs.operations.instantiation import instantiate
from esolangs.registry import BY_BOOLEAN
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime._vm_protocol import VM
from tests.proofs._ledger import load as load_ledger
from tests.proofs.deep import deep_arities
from tests.proofs.deep.linearity import CEILING, _regime_start
from tests.support.witness_tables import parity as _parity
from tests.support.witness_tables import row_bits

#: Cost band; see ``__main__.py``.  It steps every generator's program at
#: rising arity, which is tens of seconds and so cannot sit in CI.
BAND = "by-hand"
COST = 350.0

#: Most per-added-input growth in commands a settled generator may show.
#: Shared with ``linearity.py``: a single pass over the table doubles.
MAX_GROWTH = 2.15

#: Most per-added-input growth a ``poly n`` Execution or Workspace cell may
#: show.  ``n**2`` fitted over n=5..9 reads x1.33 and ``T`` reads x2, so
#: this splits them; a large constant can still hide a ``T`` term this far
#: down, which is why a ``poly n`` cell also names its reason.
POLY_GROWTH = 1.5

STEP_GROWTH = 1.4

#: Most per-added-input growth a ``T log T`` cell may show: ``n T`` reads
#: x2.18-2.33 at n=5..12, against quadratic's x4.
LOG_GROWTH = 2.5

#: Most per-added-input growth a ``sqrt T`` Execution cell may show: ``sqrt T``
#: reads x1.41 and ``n sqrt T`` x1.59 at n=8, against ``T``'s x2.
SQRT_GROWTH = 1.75

#: Most per-added-input growth a ``T**(2/3)`` Execution cell may show: it
#: reads x1.59 and ``n T**(2/3)`` x1.79 at n=8, against ``T``'s x2.
TWO_THIRDS_GROWTH = 1.9

#: Most per-added-input growth a ``T**2`` Execution cell may show: ``T**2``
#: reads x4 and ``n T**2`` x4.63 at n=5..9, against ``T**3``'s x8.
QUADRATIC_GROWTH = 4.5

#: Most per-added-input growth each Execution class may show; any other
#: measured class is held to ``MAX_GROWTH``.
BOUNDS = {
    "poly n": POLY_GROWTH,
    "sqrt T": SQRT_GROWTH,
    "T**(2/3)": TWO_THIRDS_GROWTH,
    "T log T": LOG_GROWTH,
    "T**2": QUADRATIC_GROWTH,
}

#: Least growth a class must show, so each reading names one class: a
#: ``T**2`` reading at or under the ``T log T`` bound overclaims the class.
FLOORS = {"T**2": LOG_GROWTH}

#: Rungs needed after the last route change before a ratio means anything,
#: and the window the slope is fitted over. Five, because route-count
#: wobble has no single period: an alternating cycle can read 1.14x then
#: 3.35x while remaining Theta(T), and other cycles are longer. A fixed
#: two- or three-step comparison can misread linear growth as super-linear.
MIN_RUNGS = 5
WINDOW = 5

#: Rows stepped per arity.  See "Rows are sampled" above.
ROW_SAMPLE = 6

#: The sample of a ``poly n`` row whose dense series gives no reading: the
#: worst of 6 rows of one table fell by half every few rungs (IEBEL 2712,
#: 1239, 2874 at n=8..10), which reads as a route change.  Three tables of 24
#: rows give 2799, 3036, 2758.
WIDE_TABLES = 3
WIDE_ROWS = 24

#: A row still running after this many commands fails the language: dropping it
#: would understate the maximum.  Also what stops a non-halting row from
#: running forever.  Markont's dense rows reach 3,454,358 (n=11).
STEP_CAP = 10_000_000

#: Arity ceilings.  Fixed rather than a time budget, for the reason
#: ``linearity.py`` gives: a wall-clock cutoff climbs further on a fast
#: machine than in CI and quietly changes the verdict. Late route changes
#: and their measured jumps are recorded beside the override rows.
MAX_ARITY = 9

DENSE_ARITY = 12
ARITY_OVERRIDE = deep_arities("execution")

# language-owners: ["A Painter Ant"]
#: Generators this contract cannot measure at all, with the reason.
#:
#: Command cost is separate from command count: a quadratic per-command
#: cost does not exempt a generator with linear command count. Those costs
#: are recorded in ``docs/limitations.md``; this contract still guards the
#: count for such generators.
#:
#: ``main`` asserts every name is a real generator, so a rename cannot
#: silently deselect one.  Empty since A Painter Ant, which never halts, is
#: measured to the pass start its ``run`` stops at (:func:`run_to_answer`).
EXEMPT: dict[str, str] = {}


def exempt_generators() -> dict[str, str]:
    """Return manifest exemptions plus the nonhalting generator's obstruction."""
    reasons = dict(EXEMPT)
    for row in load_ledger().rows:
        for label in ("cap", "exception"):
            if label in row.labels:
                reasons.setdefault(row.generator, f"proof_status {label} row")
    return reasons


@dataclass
class Growth:
    """One generator's worst measured command growth."""

    generator: str
    ratio: float | None = None
    arity: int = 0
    regime: int = 0
    commands: int = 0
    reason: str = ""
    step: float | None = None
    #: What the generator or interpreter raised, or a row past ``STEP_CAP``;
    #: either fails the language even where exempt.
    error: str = ""


class UnfinishedError(RuntimeError):
    """A sampled row reached ``STEP_CAP`` without answering."""


def _rows(table: str, halts: str | None, sample: int = ROW_SAMPLE) -> list[int]:
    """Which rows of ``table`` to step, the last candidate always included."""
    candidates = [
        row for row in range(len(table)) if halts is None or table[row] == halts
    ]
    if len(candidates) <= sample:
        return candidates
    step = len(candidates) // sample
    keep = {*candidates[::step], candidates[-1]}
    return sorted(keep)


def run_to_answer(
    machine: VM,
    cap: int | None = None,
    sample: Callable[[Hashable], int | None] | None = None,
) -> int | None:
    """Steps to the answer, or ``None`` at ``cap``.

    ``sample`` sees each capture and may return the steps to skip to the next.

    The answer is a halt or a repeated pass-start state, found by Brent's
    over pass starts. EOF on a wrapped read is already spelled ``halted``.
    A machine that does not self-halt and has no passes answers at the
    first exact repeat of any state.
    """
    inner = getattr(machine, "_machine", machine)
    by_pass = getattr(inner, "commands_per_pass", None) is not None
    check_cycle = not machine.steppable_to_answer and by_pass
    tortoise = machine.snapshot() if check_cycle else None
    exact = not machine.self_halts and not by_pass
    seen: dict[Hashable, int] = {}
    power, passes, steps, due = 1, 0, 0, 0
    while not machine.halted:
        if cap is not None and steps >= cap:
            return None
        if exact and seen.setdefault(machine.snapshot(), steps) != steps:
            return steps
        machine.step()
        steps += 1
        if sample is not None and steps >= due:
            due = steps + (sample(_capture_workspace(machine)) or 1)
        if check_cycle and machine.ip == 0:
            passes += 1
            state = machine.snapshot()
            if state == tortoise:
                return steps
            if passes == power:
                tortoise, power, passes = state, power * 2, 0
    return steps


def _commands(name: str, table: str, sample: int = ROW_SAMPLE) -> int | None:
    """Worst sampled row's command count, or ``None`` if no row is sampled."""
    facts = describe(name)
    halts = None
    if facts.answer_mode == "termination":
        # Which bit the language spells by terminating, read rather than
        # assumed: it is ("halts", "diverges") for all four today.
        halts = str(list(facts.answer_encoding).index("halts"))
    inputs = len(table).bit_length() - 1
    program = generate(name, table, width=None)
    worst: int | None = None
    for row in _rows(table, halts, sample):
        bits = row_bits(row, inputs)
        if facts.parameterized:
            source, stdin = instantiate(name, program, bits, width=None), ""
        else:
            source, stdin = program, encode_inputs(name, bits, truth_table=table)
        steps = run_to_answer(make_vm(name, source, stdin=stdin), STEP_CAP)
        if steps is None:
            raise UnfinishedError(f"row {row} of n={inputs} passed {STEP_CAP} commands")
        if worst is None or steps > worst:
            worst = steps
    return worst


def _dense(n: int, draw: int = 0) -> str:
    """A seeded random table: parity has n ANF terms, hiding table-sized work."""
    width = 1 << n
    return f"{random.Random(n + 1000 * draw).getrandbits(width):0{width}b}"


def _series(
    name: str, top: int, table: Callable[[int], str] = _parity
) -> list[tuple[int, int]]:
    """(arity, worst sampled command count) for every arity that runs."""
    out: list[tuple[int, int]] = []
    for n in range(1, top + 1):
        try:
            count = _commands(name, table(n))
        except GeneratorCapError:
            break  # the documented ceiling
        if count is None or count == 0:
            continue
        out.append((n, count))
    return out


def _growth(window: list[tuple[int, int]]) -> float:
    """Per-added-input growth, as the fitted slope over ``window``."""
    xs = [float(arity) for arity, _ in window]
    ys = [log2(count) for _, count in window]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    spread = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / spread
    return 2.0**slope


def _step_growth(series: list[tuple[int, int]]) -> float | None:
    """Per-input growth of the increments: summed last window over the one before.

    Differencing cancels a fixed overhead that ``_growth`` cannot see past:
    a T/32-byte stack behind a 32,768-bit tape read x1.00 on the
    ratio and x1.99 here.  Windows of three increments, two when the series is
    short.  ``None`` (no judgement; the ratio still applies) when too short or
    when any increment is not positive: a hidden term grows every rung, while
    the 86 -> 60 -> 81 noise read x1.55 on raw windows.
    """
    width = min(3, (len(series) - 1) // 2)
    if width < 2:
        return None
    steps = [b - a for (_, a), (_, b) in itertools.pairwise(series[-2 * width - 1 :])]
    if min(steps) <= 0:
        return None
    return float((sum(steps[width:]) / sum(steps[:width])) ** (1 / width))


def _self_check() -> tuple[float, float, float]:
    """Run the fit on known-linear, ``T log T``, quadratic and cubic series."""
    window = list(range(5, 5 + WINDOW))
    linear = _growth([(n, 2**n) for n in window])
    linearithmic = _growth([(n, 2**n * n) for n in window])
    quadratic = _growth([(n, 4**n) for n in window])
    assert linear <= MAX_GROWTH, f"linear control read x{linear}"
    assert MAX_GROWTH < linearithmic <= LOG_GROWTH < quadratic, (
        f"T log T control read x{linearithmic}"
    )
    assert LOG_GROWTH < quadratic <= QUADRATIC_GROWTH, (
        f"quadratic control read x{quadratic}"
    )
    square = _growth([(n, n * 4**n) for n in window])
    cubic_t = _growth([(n, 8**n) for n in window])
    assert square > QUADRATIC_GROWTH, f"n T**2 control read x{square}"
    assert cubic_t > QUADRATIC_GROWTH, f"T**3 control read x{cubic_t}"
    root = _growth([(n, n * 2 ** (n / 2)) for n in window])
    assert root <= SQRT_GROWTH < linear, f"n sqrt T control read x{root}"
    block = _growth([(n, n * 2 ** (2 * n / 3)) for n in window])
    assert SQRT_GROWTH < block <= TWO_THIRDS_GROWTH < linear, (
        f"n T**(2/3) control read x{block}"
    )
    cubic = _step_growth([(n, n**3) for n in range(6, 13)])
    hidden = _step_growth([(n, 32768 + 2**n // 4) for n in range(6, 13)])
    assert cubic is not None
    assert cubic <= STEP_GROWTH, f"n**3 step read x{cubic}"
    assert hidden is not None
    assert hidden > STEP_GROWTH, f"hidden T step x{hidden}"
    return linear, linearithmic, quadratic


def _verdict(row: Growth, growth: str) -> str:
    """Why a reading breaks its declared Execution class, or ``""``.

    ``unmeasured`` and an unread row are judged elsewhere.
    """
    if row.ratio is None or growth == "unmeasured":
        return ""
    bound = BOUNDS.get(growth, MAX_GROWTH)
    if row.ratio > bound:
        return f"x{row.ratio:.3f} at n={row.arity} ({row.commands} commands)"
    floor = FLOORS.get(growth)
    if floor is not None and row.ratio <= floor:
        return (
            f"x{row.ratio:.3f} at n={row.arity} is at most x{floor}, "
            f"a looser class's bound: {growth} overclaims the class"
        )
    return ""


def _class_check() -> None:
    """``T**2`` takes a quadratic reading only: linear, T log T, cubic fail."""
    window = list(range(5, 5 + WINDOW))
    laws: tuple[tuple[str, Callable[[int], int], bool], ...] = (
        ("T**2", lambda n: 4**n, True),
        ("T", lambda n: 17 * 2**n, False),
        ("T log T", lambda n: n * 2**n, False),
        ("T**3", lambda n: 8**n, False),
    )
    for label, law, passes in laws:
        row = Growth("control", _growth([(n, law(n)) for n in window]), 9)
        why = _verdict(row, "T**2")
        assert (not why) == passes, f"{label} read as T**2: {why or 'passes'}"
    linear = Growth("control", _growth([(n, 2**n) for n in window]), 9)
    assert "overclaims" in _verdict(linear, "T**2")
    assert not _verdict(linear, "linear")


def measure(
    key: str,
    name: str,
    table: Callable[[int], str] = _parity,
    ceiling: int = MAX_ARITY,
) -> Growth:
    """Worst per-input command growth, past any route change."""
    if name in EXEMPT:
        return Growth(name, reason=EXEMPT[name])
    top = ARITY_OVERRIDE.get(key, ceiling)
    try:
        series = _series(name, top, table)
    except Exception as exc:  # reported per language, the others still measured
        return Growth(name, error=f"{type(exc).__name__}: {exc}")
    return _reading(name, series)


def _reading(name: str, series: list[tuple[int, int]]) -> Growth:
    """``series`` judged past its last route change."""
    if len(series) < MIN_RUNGS:
        return Growth(name, reason="too few arities produced a halting row")
    start = _regime_start(series)
    past = [row for row in series if row[0] >= start]
    if len(past) < MIN_RUNGS:
        return Growth(name, reason="too few rungs past the last route change")
    ratio = _growth(past[-WINDOW:])
    return Growth(name, ratio, past[-1][0], start, past[-1][1], step=_step_growth(past))


def _climb(name: str, count: Callable[[int, int], int | None], top: int) -> Growth:
    """A reading from ``count(arity, draw)``, climbing past ``top`` if needed.

    Each rung is the worst of ``WIDE_TABLES`` draws.  Above ``top`` it stops at
    the first reading, and at ``CEILING``: FRACTRAN's route changes at n=11.
    """
    series: list[tuple[int, int]] = []
    for n in range(1, max(top, CEILING) + 1):
        try:
            counts = [count(n, draw) for draw in range(WIDE_TABLES)]
        except GeneratorCapError:
            break  # the documented ceiling
        if worst := max((c for c in counts if c is not None), default=0):
            series.append((n, worst))
        if n >= top and _reading(name, series).ratio is not None:
            break
    return _reading(name, series)


def widen(key: str, name: str) -> Growth:
    """:func:`measure` on dense tables, with more tables and rows a rung."""

    def count(n: int, draw: int) -> int | None:
        return _commands(name, _dense(n, draw), WIDE_ROWS)

    try:
        return _climb(name, count, int(str(ARITY_OVERRIDE.get(key, DENSE_ARITY))))
    except Exception as exc:  # as measure
        return Growth(name, error=f"{type(exc).__name__}: {exc}")


def _noisy(law: Callable[[int], float], rows: int, seed: int) -> Growth:
    """``law`` read as :func:`_climb` reads it, each row slowed by up to x8."""

    def count(n: int, draw: int) -> int:
        rng = random.Random(f"{seed} {n} {draw}")
        return round(law(n) * max(8 ** rng.random() for _ in range(rows)))

    return _climb("control", count, DENSE_ARITY)


def _within_poly(row: Growth) -> bool:
    """Whether a ``poly n`` row would take ``row``."""
    return (
        row.ratio is not None
        and row.ratio <= POLY_GROWTH
        and (row.step is None or row.step <= STEP_GROWTH)
    )


def _noise_check() -> None:
    """A noisy ``T**0.7`` is still rejected and a noisy ``n**2`` passes."""
    for rows in (ROW_SAMPLE, WIDE_ROWS):
        power = _noisy(lambda n: 2 ** (0.7 * n), rows, 0)
        square = _noisy(lambda n: n * n, rows, 0)
        assert power.ratio is not None
        assert power.ratio > POLY_GROWTH, f"noisy T**0.7 read x{power.ratio}"
        assert _within_poly(square), f"noisy n**2 read {square}"


def main() -> int:
    """Measure every generator and check the settled ones against the bound."""
    by_display = {lang.name: key for key, lang in BY_BOOLEAN.items()}
    exempt = exempt_generators()
    unknown = sorted(set(exempt) - set(by_display))
    assert not unknown, f"exempt names no such generator: {unknown}"

    lin, nlog, quad = _self_check()
    _noise_check()
    _class_check()
    print(
        f"control: linear x{lin:.3f} inside, T log T x{nlog:.3f} inside only "
        f"its own bound, quadratic x{quad:.3f} inside only T**2's bound\n"
    )

    measured = [measure(key, name) for name, key in sorted(by_display.items())]
    assert len(measured) == len(BY_BOOLEAN), "not every generator was measured"

    poly = {
        row.generator for row in load_ledger().rows if row.execution_class == "poly n"
    }
    declared = {row.generator: row.execution_class for row in load_ledger().rows}
    # A cap or exception row has no asymptote, so it is excused when too few
    # rungs fall under its cap; one that measures is held to its class.
    unmeasured = {
        row.generator
        for row in load_ledger().rows
        if row.execution_class == "unmeasured"
    }
    # Parity can miss a generator's worst row (Lorry's n T prefix showed only
    # on a dense table), so every claim must also survive one: keep the worse
    # reading.  A poly n row must reach one, on a wider sample if the first
    # gives none; others keep parity when too short.
    for at, row in enumerate(measured):
        key = by_display[row.generator]
        dense = measure(key, row.generator, _dense, DENSE_ARITY)
        if (
            dense.ratio is None
            and not dense.error
            and row.generator in poly
            and row.generator not in exempt
        ):
            dense = widen(key, row.generator)
        if row.error or dense.error:
            measured[at] = row if row.error else dense
            continue
        if dense.ratio is None:
            if row.generator in poly and row.generator not in exempt:
                measured[at] = dense
        elif row.ratio is None or row.ratio < dense.ratio:
            measured[at] = dense
        if (
            row.generator in poly
            and dense.step is not None
            and dense.step > STEP_GROWTH
        ):
            measured[at] = Growth(
                row.generator,
                reason=f"dense increments grow x{dense.step:.3f}, a hidden T",
            )

    print(
        f"Execution contract: {len(measured)} generators, bound x{MAX_GROWTH}, "
        f"x{POLY_GROWTH} for poly n, x{SQRT_GROWTH} for sqrt T, "
        f"x{TWO_THIRDS_GROWTH} for T**(2/3), x{LOG_GROWTH} for T log T, "
        f"x{QUADRATIC_GROWTH} for T**2\n"
    )
    print(f"  {'generator':30s} {'growth':>7s} {'commands':>9s}  where")
    for row in sorted(measured, key=lambda r: -(r.ratio or 0)):
        tag = "  [exempt]" if row.generator in exempt else ""
        if row.ratio is None:
            why = row.error or row.reason
            print(f"  {row.generator:30s} {'UNPROVEN':>7s}  {why}{tag}")
            continue
        print(
            f"  {row.generator:30s} x{row.ratio:6.3f} {row.commands:9d}  "
            f"n={row.arity}, from n={row.regime}{tag}"
        )

    failures = [
        row
        for row in measured
        if row.error
        or (row.ratio is None and row.generator not in exempt)
        or _verdict(row, declared.get(row.generator, "linear"))
    ]
    xpass = sorted(
        row.generator
        for row in measured
        if row.generator in unmeasured
        and row.ratio is not None
        and row.ratio <= MAX_GROWTH
    )

    print(f"\n{len(exempt)} generators exempt:")
    for name, why in sorted(exempt.items()):
        print(f"  {name:30s} {why}")
    if xpass:
        print(
            f"\n{len(xpass)} of those measure inside the bound at the arities this\n"
            "reaches -- expected, and not evidence that they are linear:"
        )
        print(f"  {', '.join(xpass)}")

    if failures:
        print(f"\n{len(failures)} generator(s) not exempt exceed it:")
        for row in failures:
            detail = (
                row.error or row.reason
                if row.ratio is None
                else _verdict(row, declared.get(row.generator, "linear"))
            )
            print(f"  {row.generator}: {detail}")
        print(
            "\nEither the construction or its interpreter regressed, or the cost is\n"
            "real and belongs in docs/limitations.md's execution-time section."
        )
        return 1

    print(f"\nall {len(measured) - len(exempt)} non-exempt generators inside the bound")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
