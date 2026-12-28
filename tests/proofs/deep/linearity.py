"""The registry-wide scaling contract: emitted size against table length."""

from __future__ import annotations

import itertools
import random
import sys
from collections.abc import Callable
from dataclasses import dataclass
from math import sqrt
from pathlib import Path

from esolangs import GeneratorCapError
from esolangs.compressed import CompressedText
from esolangs.generation.grid import grid_area
from esolangs.raster import Raster
from esolangs.registry import BY_BOOLEAN
from scripts.plain_audit import by_area
from scripts.source_units import source_units
from tests.proofs._ledger import load as load_ledger
from tests.proofs._roadmap import load as load_audit
from tests.proofs.deep import deep_arities
from tests.support.generator_support import generator_for
from tests.support.witness_tables import nested_dense as _nested_dense
from tests.support.witness_tables import parity as _parity

# Run as a script (not under pytest), the repo root is not on the path.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))


#: Cost band; see ``__main__.py``. It builds every generator at rising
#: arity, and 110s is too slow for CI to spend on every push.

BAND = "by-hand"
COST = 110.0


def _random(n: int) -> str:
    """A seeded random table, drawn afresh at each arity (``execution._dense``)."""
    width = 1 << n
    return f"{random.Random(n).getrandbits(width):0{width}b}"


def _sparse(n: int) -> str:
    """One 1, at a seeded place, in every 32 rows."""
    rng, width = random.Random(n), 1 << n
    ones = {at + rng.randrange(min(32, width)) for at in range(0, width, 32)}
    return "".join("1" if row in ones else "0" for row in range(width))


#: A construction can be linear on one kind of table and not on another, so
#: each shape needs its own verdict.
_SHAPES = (
    ("dense", _nested_dense),
    ("parity", _parity),
    ("random", _random),
    ("sparse", _sparse),
)

#: Most the difference ratio may exceed its linear value of four.  The
#: settled cohort's worst is 4.29 and the ``T log T`` control reads 4.75 to
#: 4.92, so the bound sits between them with headroom on both sides.
MAX_DIFF_RATIO = 4.4

#: What the difference ratio is for a linear construction, and what the
#: report is stated against.
LINEAR_DIFF_RATIO = 4.0

#: Rungs the difference ratio needs, *within one arity parity*.  Three is
#: exactly what the statistic consumes; there is no averaging to be had at
#: the arities this suite reaches.
MIN_TREND_RUNGS = 3

#: Backstop for the generators whose arity ceiling leaves fewer than
#: :data:`MIN_TREND_RUNGS` same-parity rungs past their last route change,
#: where the difference ratio cannot be formed at all.  A size *ratio*, with
#: all the weaknesses the module docstring gives -- which is why it applies
#: only where the difference ratio cannot.
MAX_GROWTH = 2.15

#: A step outside this band is a route change rather than growth.  A table
#: doubles per added input, so a construction anywhere near linear cannot
#: quadruple or halve across one.
REGIME_BAND = (0.5, 4.0)

#: Rungs needed after the last route change before a ratio means anything:
#: three, because the statistic compares two arities of the same parity.
MIN_RUNGS = 3

#: Arities every shape is built to.  Deliberately fixed rather than a time
#: budget -- a wall-clock cutoff would climb further on a fast machine than in
#: CI (~2.3 times slower here) and quietly change the verdict.
MAX_ARITY = 12

#: How far a shape still without a reading climbs: a late route change leaves
#: too few rungs past it at :data:`MAX_ARITY`.
CEILING = 15

#: How much further a reading over the bound is taken before it counts, since a
#: route taken over between two rungs reads as a bump (1 + i: 4.52 on random
#: tables at n=11, 3.98 to 4.08 at n=13 to 15).
REREAD = 2

#: Per-generator re-read depths from each package's ``[deep_arities]``
#: ``linearity`` key, for route bumps that settle only past ``REREAD``.
REREAD_OVERRIDE = deep_arities("linearity")


@dataclass
class Growth:
    """One generator's worst-reading table shape."""

    generator: str
    trend: float | None = None
    slope: float = 0.0
    intercept: float = 0.0
    ratio: float | None = None
    shape: str = ""
    arity: int = 0
    regime: int = 0
    #: The shapes that gave no reading, which fails the generator.
    reason: str = ""
    #: What the generator raised, which fails it even where exempt.
    error: str = ""

    @property
    def measured(self) -> bool:
        """Whether either statistic came out."""
        return self.trend is not None or self.ratio is not None


def _series(
    fn: Callable[[str], object],
    make: Callable[[int], str],
    top: int,
    *,
    area: bool,
    below: list[tuple[int, int]] | None = None,
) -> list[tuple[int, int]]:
    """(arity, emitted size) for every arity the generator accepts.

    ``area`` counts a text grid's cells, the unit its ledger row is stated in.
    ``below`` is the series already built, to be extended.
    """
    out = list(below or [])
    for n in range(out[-1][0] + 1 if out else 1, top + 1):
        try:
            program = fn(make(n))
            grid = area and not isinstance(program, Raster | CompressedText)
            out.append((n, grid_area(str(program)) if grid else source_units(program)))
        except GeneratorCapError:
            break  # the documented ceiling; any other error fails the language
    return out


def _regime_start(
    series: list[tuple[int, int]], band: tuple[float, float] = REGIME_BAND
) -> int:
    """The arity after the last route change."""
    lo, hi = band
    start = series[0][0]
    for (_a, before), (b, after) in itertools.pairwise(series):
        if before and not lo <= after / before <= hi:
            start = b
    return start


def _past_regime(series: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """The tail of ``series`` after its last route change."""
    start = _regime_start(series)
    return [row for row in series if row[0] >= start]


def _line(pts: list[tuple[int, int]]) -> tuple[float, float, float]:
    """Least-squares ``a * T + b`` over ``(T, size)`` and its worst residual."""
    count = len(pts)
    sx = sum(t for t, _ in pts)
    sy = sum(s for _, s in pts)
    sxx = sum(t * t for t, _ in pts)
    sxy = sum(t * s for t, s in pts)
    slope = (count * sxy - sx * sy) / (count * sxx - sx * sx)
    intercept = (sy - slope * sx) / count
    worst = max(abs(slope * t + intercept - s) / s for t, s in pts)
    return slope, intercept, worst


def _classes(series: list[tuple[int, int]]) -> list[list[tuple[int, int]]]:
    """The top rungs of each arity parity, past any route change."""
    past = _past_regime(series)
    out = []
    for parity in (0, 1):
        rungs = [row for row in past if row[0] % 2 == parity]
        if len(rungs) >= MIN_TREND_RUNGS:
            out.append(rungs[-MIN_TREND_RUNGS:])
    return out


def _split_classes(series: list[tuple[int, int]]) -> list[list[tuple[int, int]]]:
    """:func:`_classes` with each parity's route changes found on its own.

    For a generator whose odd and even arities take different routes, where
    every adjacent step reads as a route change.  A step is two arities, so
    the band is squared.  Both parities must have their rungs.
    """
    lo, hi = REGIME_BAND
    out = []
    for parity in (0, 1):
        own = [row for row in series if row[0] % 2 == parity]
        if own:
            start = _regime_start(own, (lo**2, hi**2))
            own = [row for row in own if row[0] >= start]
        if len(own) < MIN_TREND_RUNGS:
            return []
        out.append(own[-MIN_TREND_RUNGS:])
    return out


def _trend(classes: list[list[tuple[int, int]]]) -> float | None:
    """Worst successive-difference ratio over the same-parity rungs."""
    worst = None
    for rungs in classes:
        (_a, s1), (_b, s2), (_c, s3) = rungs
        if s2 - s1 <= 0:
            continue
        ratio = (s3 - s2) / (s2 - s1)
        if worst is None or ratio > worst:
            worst = ratio
    return worst


def _fit(classes: list[list[tuple[int, int]]]) -> tuple[float, float, float]:
    """Least-squares ``a * T + b`` over the same rungs, for the report."""
    return max(
        (_line([(2**n, size) for n, size in rungs]) for rungs in classes),
        key=lambda fitted: fitted[2],
    )


def _ratio(classes: list[list[tuple[int, int]]]) -> float | None:
    """Worst per-input growth over two-arity steps.

    What is read where there is no difference ratio: rungs that do not grow,
    so a program that does not grow with its table passes here at x1.
    """
    if not classes:
        return None
    return max(sqrt(rungs[-1][1] / rungs[-2][1]) for rungs in classes)


def _over(trend: float | None, ratio: float | None) -> bool:
    """Whether a reading is over its bound."""
    if trend is not None:
        return trend > MAX_DIFF_RATIO
    return ratio is not None and ratio > MAX_GROWTH


def _reading(shape: str, classes: list[list[tuple[int, int]]]) -> Growth | None:
    """One shape's reading, or ``None`` without three same-parity rungs."""
    if not classes:
        return None
    slope, intercept, _ = _fit(classes)
    rows = sorted(row for rungs in classes for row in rungs)
    return Growth(
        generator="",
        trend=_trend(classes),
        slope=slope,
        intercept=intercept,
        ratio=_ratio(classes),
        shape=shape,
        arity=rows[-1][0],
        regime=rows[0][0],
    )


def _shape(
    fn: Callable[[str], object],
    shape: str,
    make: Callable[[int], str],
    *,
    area: bool,
    reread: int = REREAD,
) -> Growth | None:
    """Climb until the shape reads, and once more if it reads over the bound."""
    top = MAX_ARITY
    series = _series(fn, make, top, area=area)
    while not _classes(series) and top < CEILING:
        top += 1
        series = _series(fn, make, top, area=area, below=series)
    here = _reading(shape, _classes(series) or _split_classes(series))
    if here is None or not _over(here.trend, here.ratio):
        return here
    series = _series(fn, make, top + reread, area=area, below=series)
    return _reading(shape, _classes(series) or _split_classes(series))


def judge(
    fn: Callable[[str], object], name: str, *, area: bool, reread: int = REREAD
) -> Growth:
    """The worst shape's reading, naming every shape that gave none."""
    read, unread = [], []
    for shape, make in _SHAPES:
        here = _shape(fn, shape, make, area=area, reread=reread)
        if here is None:
            unread.append(shape)
        else:
            read.append(here)
    worst = max(
        read,
        key=lambda row: (
            _over(row.trend, row.ratio),
            row.trend is not None,
            row.trend or row.ratio or 0.0,
        ),
        default=Growth(name),
    )
    worst.generator = name
    if unread:
        worst.reason = f"no reading on {', '.join(unread)}"
    return worst


def measure(key: str, name: str) -> Growth:
    """:func:`judge` the registered generator."""
    try:
        fn = generator_for(BY_BOOLEAN[key].name)
        reread = REREAD_OVERRIDE.get(key, REREAD)
        assert isinstance(reread, int)
        return judge(fn, name, area=by_area(name), reread=reread)
    except Exception as exc:  # reported per language, the others still measured
        return Growth(name, error=f"{type(exc).__name__}: {exc}")


def _fails(row: Growth) -> str:
    """Why this generator fails the contract, or "" if it does not."""
    if row.error or row.reason:
        return row.error or row.reason
    if row.trend is not None:
        if row.trend > MAX_DIFF_RATIO:
            return (
                f"difference ratio {row.trend:.3f} (linear is "
                f"{LINEAR_DIFF_RATIO:.1f}) on {row.shape} at n={row.arity}"
            )
        return ""
    assert row.ratio is not None
    if row.ratio > MAX_GROWTH:
        return (
            f"x{row.ratio:.3f} on {row.shape} at n={row.arity} "
            "(backstop: too few rungs for the trend)"
        )
    return ""


_CONTROLS: tuple[tuple[str, bool, Callable[[int], int]], ...] = (
    ("linear", False, lambda n: 17 * 2**n),
    ("linear, +500 prologue", False, lambda n: 17 * 2**n + 500),
    ("linear, -500 prologue", False, lambda n: 17 * 2**n - 500),
    ("T log T", True, lambda n: 2**n * n),
    ("T^1.1", True, lambda n: int((2**n) ** 1.1)),
    ("T^1.05 (blind spot)", False, lambda n: int((2**n) ** 1.05)),
)


def _self_check() -> list[tuple[str, float, float]]:
    """Run the statistic on linear and on super-linear synthetic series."""
    span = range(MAX_ARITY - 2 * MIN_TREND_RUNGS + 1, MAX_ARITY + 1)
    out = []
    for label, superlinear, fn in _CONTROLS:
        series = [(n, fn(n)) for n in span]
        trend = _trend(_classes(series))
        ratio = _ratio(_classes(series))
        assert trend is not None, label
        assert ratio is not None, label
        if superlinear:
            assert trend > MAX_DIFF_RATIO, f"{label} control read {trend}"
        else:
            assert trend <= MAX_DIFF_RATIO, f"{label} control read {trend}"
        if label.startswith("linear"):
            assert trend == LINEAR_DIFF_RATIO, f"{label} control read {trend}"
        out.append((label, trend, ratio))
    return out


def exempt_generators() -> dict[str, str]:
    """Return manifest exemptions for open size claims and totality ceilings."""
    reasons = {}
    for row in load_ledger().rows:
        for label in ("cap", "exception"):
            if label in row.labels:
                reasons[row.generator] = f"proof_status {label} row"
    for name in sorted(load_audit().unsettled):
        reasons[name] = "proof_status scaling audit: open"
    return reasons


def main() -> int:
    """Measure every generator and check the settled ones against the bound."""
    exempt = exempt_generators()
    by_display = {lang.name: key for key, lang in BY_BOOLEAN.items()}

    print(
        f"controls (difference ratio over {MIN_TREND_RUNGS} same-parity rungs "
        f"to n={MAX_ARITY}; linear is {LINEAR_DIFF_RATIO:.1f}):"
    )
    for label, trend, ratio in _self_check():
        verdict = "rejected" if trend > MAX_DIFF_RATIO else "inside"
        print(f"  {label:24s} {trend:7.4f} {verdict:9s} (retired ratio x{ratio:.3f})")
    print()

    measured = [measure(key, name) for name, key in sorted(by_display.items())]
    assert len(measured) == len(BY_BOOLEAN), "not every generator was measured"

    print(
        f"Scaling contract: {len(measured)} generators, "
        f"difference ratio bound {MAX_DIFF_RATIO}\n"
    )
    print(
        f"  {'generator':30s} {'trend':>7s} {'per entry':>10s} {'prologue':>9s}  where"
    )
    for row in sorted(measured, key=lambda r: -(r.trend or 0)):
        tag = "  [exempt]" if row.generator in exempt else ""
        if row.error or row.reason:
            why = row.error or row.reason
            print(f"  {row.generator:30s} {'UNPROVEN':>7s}  {why}{tag}")
            continue
        where = f"{row.shape} n={row.arity}, from n={row.regime}"
        if row.trend is None:
            assert row.ratio is not None
            print(
                f"  {row.generator:30s} {f'x{row.ratio:.3f}':>7s} "
                f"{'(backstop)':>21s}  {where}{tag}"
            )
            continue
        print(
            f"  {row.generator:30s} {row.trend:7.3f} {row.slope:10.3f} "
            f"{row.intercept:+9.0f}  {where}{tag}"
        )

    failures = [
        (row, why)
        for row in measured
        if (why := _fails(row)) and (row.generator not in exempt or row.error)
    ]
    xpass = sorted(
        row.generator for row in measured if row.generator in exempt and not _fails(row)
    )

    print(f"\n{len(exempt)} generators exempt by the documents:")
    for name, why in sorted(exempt.items()):
        print(f"  {name:30s} {why}")
    print(
        f"\n{len(xpass)} of those fit inside the bound anyway -- expected, and "
        "not evidence of\nlinearity (see the scaling analysis):"
    )
    print(f"  {', '.join(xpass)}")

    if failures:
        print(f"\n{len(failures)} generator(s) the documents call settled exceed it:")
        for row, why in failures:
            print(f"  {row.generator}: {why}")
        print(
            "\nEither the construction regressed, or the document is wrong and the\n"
            "generator belongs in the scaling audit."
        )
        return 1

    print(f"\nall {len(measured) - len(exempt)} settled generators inside the bound")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
