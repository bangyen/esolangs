"""Every generator's work grows linearly in the table, counted without a clock.

Size checks cannot see this: ten generators drew a quadratic losing
candidate, or shifted a T-bit integer T times, and emitted linear programs.
"""

import gc
import random
import sys
import tracemalloc
from collections.abc import Callable
from types import CodeType

import pytest

import esolangs
from esolangs.registry import LANGUAGES
from tests.proofs.deep import deep_arities
from tests.support.generator_support import assert_proved_resource_cap
from tests.support.witness_tables import parity

#: Two inputs multiply linear work by 4.  At n=14 the linear generators read
#: at most 4.91 and the ten quadratic ones read 5.36 to 16.7.
_MAX_RATIO = 5.2

#: The larger arity counted, unless ``[deep_arities] generation_work`` moves it.
_TOP = 14


def generation_work(build: Callable[[str], object], table: str) -> int:
    """Return lines run plus bytes each line allocated, freed or not.

    Bytes count the work inside C calls (slices, joins, long integers), which
    a line count alone scores as one.  Earlier tests' garbage is collected
    first: collecting it inside the count lifted Nybbleist from x3.9 to
    x5.19 behind B-tapemark here, x5.25 on CI (weekly run 49666656664).
    """
    gc.collect()
    work = before = 0
    tool, line = sys.monitoring.PROFILER_ID, sys.monitoring.events.LINE

    def on_line(_code: CodeType | None, _number: int) -> None:
        nonlocal work, before
        now, peak = tracemalloc.get_traced_memory()
        work += 1 + max(0, peak - before)
        tracemalloc.reset_peak()
        before = now

    sys.monitoring.use_tool_id(tool, "generation work")
    sys.monitoring.register_callback(tool, line, on_line)
    tracemalloc.start()
    try:
        sys.monitoring.set_events(tool, line)
        build(table)
    finally:
        sys.monitoring.set_events(tool, 0)
        on_line(None, 0)
        tracemalloc.stop()
        sys.monitoring.register_callback(tool, line, None)
        sys.monitoring.free_tool_id(tool)
    return work


def _random_table(n: int, seed: int = 1847) -> str:
    return f"{random.Random(seed + n).getrandbits(1 << n):0{1 << n}b}"


def _sparse_table(n: int, seed: int = 1847) -> str:
    ones = set(random.Random(seed + n).sample(range(1 << n), (1 << n) // 64))
    return "".join("01"[row in ones] for row in range(1 << n))


#: Tables that take different routes: a fold, a list of ones and a count each
#: win on one of these and lose, or are never drawn, on the others.
_TABLES: dict[str, Callable[..., str]] = {
    "random": _random_table,
    "sparse": _sparse_table,
    "parity": lambda n, **_seed: parity(n),
}


def _growth(build: Callable[[str], object], top: int, kind: str = "random") -> float:
    make = _TABLES[kind]
    for n in (top - 2, top):
        build(make(n, seed=99))  # imports and per-arity caches
    low, high = (generation_work(build, make(n)) for n in (top - 2, top))
    return high / low


def _copies(table: str) -> None:
    for _ in table:
        list(table)


def _shifts(table: str) -> None:
    value = int(table, 2)
    while value:
        value >>= 1


@pytest.mark.medium
def test_the_count_separates_linear_from_quadratic_work() -> None:
    assert _growth(lambda table: [bit == "1" for bit in table], 10) < _MAX_RATIO
    assert _growth(_copies, 10) > 12
    assert _growth(_shifts, 14) > 8


@pytest.mark.parametrize("kind", ["sparse", "parity"])
def test_quadratic_work_on_one_kind_of_table_is_seen(kind: str) -> None:
    """A route only these tables take is quadratic, and random ones miss it."""

    def build(table: str) -> None:
        ones = table.count("1")
        if (
            ones * 32 < len(table)
            if kind == "sparse"
            else table == parity(len(table).bit_length() - 1)
        ):
            _copies(table)
        else:
            list(table)

    assert _growth(build, 10) < _MAX_RATIO < _growth(build, 10, kind)


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "quadratic generation behind linear size: 15 s at n=15 and 19 s at n=16 "
    "in the two worst generators"
)
@pytest.mark.parametrize(
    "name", sorted(name for name, lang in LANGUAGES.items() if lang.backend)
)
def test_generation_work_is_linear(name: str) -> None:
    cap = LANGUAGES[name].backend.max_inputs
    top = int(str(deep_arities("generation_work").get(LANGUAGES[name].id, _TOP)))
    if cap is not None:
        top = min(top, cap)
    if top < 12:
        assert_proved_resource_cap(name)
        pytest.skip(f"{name} stops at {cap} inputs")
    for kind in _TABLES:
        ratio = _growth(lambda table: esolangs.generate(name, table), top, kind)
        assert ratio < _MAX_RATIO, (
            f"{name}, {kind}: x{ratio:.2f} from n={top - 2} to n={top}"
        )
