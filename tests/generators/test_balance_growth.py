"""Balanced area grows about as fast as the table: no atom outgrows the square.

Nothing measured this until 2026-10-29: ABCDirection's ``T / 2`` select run
held its balanced area at ``T**2 / 4`` (the scan put it at ``T**1.98``), and
Streetcode, Flowchart and LaserFuck grew as ``T**2``
for the same reason -- one piece as wide as a fraction of the table.
"""

import math
import pathlib
import random
import re
import tomllib

import pytest

import esolangs
from esolangs.exceptions import GeneratorCapError
from esolangs.generation.wrap import balance_score
from esolangs.registry import LANGUAGES
from tests.support.generator_support import assert_cap_allowed

#: Area may grow as ``T**1.25`` from n=12 to 14.  Fitted lower, a route that
#: wins only at small n lowers the smaller mean and fools the fit (Vines' ground
#: pairs, 2026-12-28: 1.79 at 10->12 against its base's 1.086, the routes gone
#: by n=11).  The fixed generators sit at 0.43-1.17 (Line, the slowest case:
#: 733 s, 590 CPU-s of it at n=14, 2026-12-29).
EXPONENT = 1.25


def _area(program: object) -> int:
    rows = getattr(program, "rows", None)
    if rows is not None:
        return len(rows) * max(len(row) for row in rows)
    return balance_score(str(program))[0] ** 2


def _mean_area(name: str, n: int) -> float:
    rng = random.Random(4242 + n)
    tables = ["".join(rng.choice("01") for _ in range(1 << n)) for _ in range(2)]
    return (
        sum(_area(esolangs.generate(name, t, balance=True).source) for t in tables) / 2
    )


_LANGUAGES_DIR = pathlib.Path(esolangs.__file__).parent / "languages"


def _recorded(name: str, key: str) -> str:
    """The language's ``[balance_growth]`` entry: ``open`` growth, or a
    proved ``wall`` citing the syntax rule; "" if none."""
    path = _LANGUAGES_DIR / LANGUAGES[name].id / "language.toml"
    if not path.exists():
        return ""
    return tomllib.loads(path.read_text()).get("balance_growth", {}).get(key, "")


def _cases() -> list[str]:
    """Every generator."""
    return sorted(name for name, lang in LANGUAGES.items() if lang.backend)


def _ceiling(record: str) -> float:
    """The exponent an ``open`` record measured: its first ``T**x``."""
    found = re.search(r"T\*\*(\d+(?:\.\d+)?)", record)
    assert found, f"an open [balance_growth] record names no T**x: {record!r}"
    return float(found[1])


@pytest.mark.weekly
@pytest.mark.cost_evidence("T**2 balanced area: ABCDirection 6ae9ae798, five more")
@pytest.mark.parametrize("name", _cases())
def test_balanced_area_grows_about_linearly(name: str) -> None:
    """Exempt: a generator with a proved resource cap, a line-bound
    (``no_wrap``) language with no ``balance`` hook, whose layout the generator
    does not choose, and a recorded ``wall``: a line carries O(log T) bits, so
    area >= T**2/log**2 T.  A declared arity cap below 14 fits up to the cap.
    A recorded ``open`` growth stays over the bar and within its measured
    ``T**x``."""
    language = LANGUAGES[name]
    if (
        language.backend.no_wrap
        and language.backend.balance is None
        and not language.backend.layout_balance
    ):
        pytest.skip(language.backend.no_wrap)
    if wall := _recorded(name, "wall"):
        pytest.skip(wall)
    # A declared arity cap below 14 (Befunge's 13) moves the fit down to it.
    top = min(language.backend.max_inputs or 14, 14)
    try:
        low, high = _mean_area(name, top - 2), _mean_area(name, top)
    except GeneratorCapError as error:
        assert_cap_allowed(name, top)
        pytest.skip(str(error))
        raise  # unreachable: skip raises; keeps ``low`` bound for checkers
    exponent = math.log(high / low) / math.log(4)
    if record := _recorded(name, "open"):
        # An open growth may not get worse than it measured (to the record's
        # two places, the tables being seeded), and one that now passes has
        # a stale record.
        ceiling = _ceiling(record)
        assert round(exponent, 2) <= ceiling, (
            f"{name}: balanced area ~ T**{exponent:.2f}, past its recorded T**{ceiling}"
        )
        assert exponent > EXPONENT, (
            f"{name}: balanced area ~ T**{exponent:.2f} passes now; delete its "
            "[balance_growth] open"
        )
        return
    assert exponent <= EXPONENT, (
        f"{name}: balanced area ~ T**{exponent:.2f} (n={top - 2}->{top})"
    )
