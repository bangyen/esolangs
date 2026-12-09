"""Force a generator's size races to ship each candidate in turn.

A size race (``min(..., key=len)`` or ``sorted(..., key=len)``) ships its
shortest candidate without running it, so a candidate that rarely wins is
rarely executed.  :func:`race_outcomes` finds every (call site, candidate
index) a corpus reaches; :func:`forced` makes one site pick one index,
whatever the lengths, so the program it shipped can be run.

The hooks replace the module globals ``min`` and ``sorted`` in every
generator module and clear their ``functools`` caches, which would replay
an unforced choice.  Races written as ``len(a) < len(b)`` are not reached.
"""

from __future__ import annotations

import builtins
import contextlib
import importlib
import pkgutil
import random
import sys
from collections import defaultdict
from collections.abc import Callable, Generator, Sequence
from types import ModuleType
from typing import Any

from esolangs import GeneratorCapError
from tests.support.witness_tables import (
    SMALL_TABLES,
    asymmetric,
    mod3_narrow,
    narrow_automaton,
    structured,
    unfoldable_or,
    witnesses,
)

type Site = tuple[str, int]  # (file under src/esolangs, line)

_min, _sorted = builtins.min, builtins.sorted


def corpus(cap: int | None, top: int = 8) -> list[str]:
    """Small tables, then per arity the witness, structured and random kinds."""
    rng = random.Random(1847)
    tables = list(SMALL_TABLES)
    for n in range(3, min(cap or top, top) + 1):
        size = 1 << n
        tables += [*witnesses(n), *structured(n), *asymmetric(n)]
        tables += [unfoldable_or(n), mod3_narrow(n), narrow_automaton(n, 4, 1)]
        tables += [format(rng.getrandbits(size), f"0{size}b") for _ in range(4)]
    return list(dict.fromkeys(tables))


def _modules() -> list[ModuleType]:
    import esolangs.generation
    import esolangs.languages

    found = []
    for package in (esolangs.generation, esolangs.languages):
        prefix = package.__name__ + "."
        for info in pkgutil.walk_packages(package.__path__, prefix):
            if ".tests" in info.name or "interpreter" in info.name:
                continue
            found.append(importlib.import_module(info.name))
    return found


class _Races:
    """The hooks: record each race's candidate count, or force one outcome."""

    def __init__(self, caches: list[Any]) -> None:
        self.seen: dict[Site, int] = {}
        self.force: tuple[Site, int] | None = None
        self.fired = 0
        self.caches = caches

    def clear(self) -> None:
        """Drop cached results, which would replay an earlier choice."""
        for cache in self.caches:
            cache.cache_clear()

    def _pick(self, lengths: Sequence[int]) -> int:
        frame = sys._getframe(2)  # _pick <- min/sorted <- the race
        site = (frame.f_code.co_filename.split("src/esolangs/")[-1], frame.f_lineno)
        self.seen[site] = max(self.seen.get(site, 0), len(lengths))
        if self.force and self.force[0] == site and self.force[1] < len(lengths):
            self.fired += 1
            return self.force[1]
        return _min(range(len(lengths)), key=lengths.__getitem__)

    def min(self, *args: Any, key: Callable[..., Any] | None = None, **kw: Any) -> Any:
        if key is not len:
            return _min(*args, key=key, **kw) if key else _min(*args, **kw)
        items = list(args[0]) if len(args) == 1 else list(args)
        if not items:
            return _min(items, key=len, **kw)
        return items[self._pick([len(item) for item in items])]

    def sorted(self, items: Any, /, *, key: Any = None, reverse: bool = False) -> Any:
        if key is not len or reverse:
            return _sorted(items, key=key, reverse=reverse)
        items = list(items)
        if not items:
            return []
        first = self._pick([len(item) for item in items])
        order = _sorted(range(len(items)), key=lambda i: len(items[i]))
        return [items[first], *(items[i] for i in order if i != first)]


@contextlib.contextmanager
def hooked() -> Generator[_Races]:
    """Install the hooks in every generator module; restore on exit."""
    modules = _modules()
    saved = [(m, m.__dict__.get("min"), m.__dict__.get("sorted")) for m in modules]
    races = _Races(
        [
            value
            for m in modules
            for value in vars(m).values()
            if callable(getattr(value, "cache_clear", None))
        ]
    )
    for m in modules:
        m.min, m.sorted = races.min, races.sorted  # type: ignore[attr-defined]
    try:
        yield races
    finally:
        for m, old_min, old_sorted in saved:
            for name, old in (("min", old_min), ("sorted", old_sorted)):
                if old is None:
                    m.__dict__.pop(name, None)
                else:
                    setattr(m, name, old)
        races.clear()


def race_outcomes(
    races: _Races, build: Callable[[str], object], tables: Sequence[str], per: int
) -> dict[tuple[Site, int], list[str]]:
    """Each (site, index) the tables reach, with up to ``per`` tables spread out."""
    reach: dict[tuple[Site, int], list[str]] = defaultdict(list)
    for table in tables:
        races.seen.clear()
        races.clear()
        try:
            build(table)
        except GeneratorCapError:
            continue
        for site, count in races.seen.items():
            for index in range(count):
                reach[site, index].append(table)
    return {
        key: [found[round(i * (len(found) - 1) / max(1, per - 1))] for i in range(per)]
        if len(found) > per
        else found
        for key, found in reach.items()
    }


@contextlib.contextmanager
def forced(races: _Races, site: Site, index: int) -> Generator[None]:
    """Make ``site`` ship candidate ``index`` until the block exits."""
    races.force, races.fired = (site, index), 0
    try:
        yield
    finally:
        races.force = None
