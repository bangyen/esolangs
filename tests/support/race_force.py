"""Force a generator's size races to ship each candidate in turn.

A size race (``min(..., key=len)`` or ``sorted(..., key=len)``) ships its
shortest candidate without running it, so a candidate that rarely wins is
rarely executed.  :func:`race_outcomes` finds every (call site, candidate
index) a corpus reaches; :func:`forced` makes one site pick one index,
whatever the lengths, so the program it shipped can be run.

The hooks replace the module globals ``min`` and ``sorted`` in every
generator module and clear their ``functools`` caches, which would replay
an unforced choice.  A comparison with ``len`` on both sides is a race of
two, 0 for False and 1 for True: the hooks swap in function code whose
comparisons report to them.
"""

from __future__ import annotations

import ast
import builtins
import contextlib
import importlib
import pkgutil
import random
import sys
from collections import defaultdict
from collections.abc import Callable, Generator, Iterator, Sequence
from pathlib import Path
from types import CodeType, FunctionType, ModuleType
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

type Site = tuple[str, str, int]  # (file under src/esolangs, function, line)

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


def _measures(node: ast.AST) -> bool:
    return any(
        isinstance(part, ast.Call)
        and isinstance(part.func, ast.Name)
        and part.func.id == "len"
        for part in ast.walk(node)
    )


class _Compared(ast.NodeTransformer):
    """Pass each ordering of two lengths through ``__race__``; build losers.

    A route given the size to beat as ``beat`` returns None once it has
    lost, so ``beat is not None`` reads False here and the loser is built.
    """

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        self.generic_visit(node)
        if ast.unparse(node) == "beat is not None":
            return ast.copy_location(ast.Constant(value=False), node)
        ordered = (ast.Lt, ast.LtE, ast.Gt, ast.GtE)
        if not (
            len(node.ops) == 1
            and isinstance(node.ops[0], ordered)
            and _measures(node.left)
            and _measures(node.comparators[0])
        ):
            return node
        hook = ast.Name("__race__", ast.Load())
        return ast.fix_missing_locations(
            ast.copy_location(ast.Call(hook, [node], []), node)
        )


def _functions(module: ModuleType) -> Iterator[FunctionType]:
    """The functions and methods ``module`` defines, under any cache."""
    values = list(vars(module).values())
    for value in values[:]:
        if isinstance(value, type) and value.__module__ == module.__name__:
            for member in vars(value).values():
                values += [member.fget] if isinstance(member, property) else [member]
    for value in values:
        inner = getattr(value, "__func__", value)
        inner = getattr(inner, "__wrapped__", inner)
        if isinstance(inner, FunctionType) and inner.__module__ == module.__name__:
            yield inner


def _compared_code(module: ModuleType) -> dict[tuple[str, int], CodeType]:
    """``module``'s code by name and first line, with its comparisons hooked."""
    path = module.__file__
    assert path is not None
    tree = _Compared().visit(ast.parse(Path(path).read_text(encoding="utf-8")))
    found: dict[tuple[str, int], CodeType] = {}
    pending = [compile(tree, path, "exec", dont_inherit=True)]
    while pending:
        for const in pending.pop().co_consts:
            if isinstance(const, CodeType):
                found[const.co_qualname, const.co_firstlineno] = const
                pending.append(const)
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
        code = frame.f_code
        path = code.co_filename.split("src/esolangs/")[-1]
        site = (path, code.co_qualname, frame.f_lineno)
        self.seen[site] = max(self.seen.get(site, 0), len(lengths))
        if self.force and self.force[0] == site and self.force[1] < len(lengths):
            self.fired += 1
            return self.force[1]
        return _min(range(len(lengths)), key=lengths.__getitem__)

    def compare(self, result: bool) -> bool:  # noqa: FBT001
        return bool(self._pick([1, 0] if result else [0, 1]))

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
        m.__race__ = races.compare  # type: ignore[attr-defined]
    swapped: list[tuple[FunctionType, CodeType]] = []
    for m in modules:
        code = _compared_code(m)
        for function in _functions(m):
            old_code = function.__code__
            new = code.get((old_code.co_qualname, old_code.co_firstlineno))
            if new is not None and new.co_freevars == old_code.co_freevars:
                swapped.append((function, old_code))
                function.__code__ = new
    try:
        yield races
    finally:
        for function, old_code in reversed(swapped):
            function.__code__ = old_code
        for m, old_min, old_sorted in saved:
            del m.__race__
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
