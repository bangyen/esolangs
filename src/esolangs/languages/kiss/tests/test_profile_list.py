"""Finite comparisons for the shared levels and the profile list."""

from itertools import product

import pytest

from esolangs.languages.kiss.generator import (
    _I,
    _abstract,
    _render,
    _shared,
    _unshared,
)
from esolangs.languages.kiss.interpreter import _advance, _Machine
from esolangs.runtime.combinators import Term, parse, unwind
from esolangs.runtime.io import ScriptedIO


def _peaks(source: str) -> tuple[int, int]:
    """Follow both native read edges; price shared residuals once at entry."""
    sizes: dict[int, tuple[Term, int]] = {}
    results: dict[int, tuple[Term, tuple[int, int]]] = {}

    def atoms(term: Term) -> int:
        if isinstance(term, str):
            return 1
        if id(term) not in sizes:
            sizes[id(term)] = term, atoms(term[0]) + atoms(term[1])
        return sizes[id(term)][1]

    def visit(term: Term) -> tuple[int, int]:
        if id(term) in results:
            return results[id(term)][1]
        state = unwind(term, None)
        peak = current = atoms(term)
        steps = 0
        while True:
            head, args = state
            steps += 1
            if head == "S" and args and args[1]:
                if not args[1][1]:
                    zero, one = visit(args[0]), visit(args[1][0])
                    steps += max(zero[0], one[0])
                    peak = max(peak, zero[1], one[1])
                    break
                # S copies its third argument and consumes the head.
                current += atoms(args[1][1][0]) - 1
                peak = max(peak, current)
            elif head == "K" and args and args[1]:
                current -= 1 + atoms(args[1][0])
            elif args:
                current -= 1
            following, _ = _advance(state, None)
            if isinstance(following, int):
                break
            state = following
        results[id(term)] = term, (steps, peak)
        return steps, peak

    return visit(parse(source, "KS", "Kiss", ""))


@pytest.mark.parametrize(("parents", "floor"), [(2, 33), (3, 54)])
def test_minimum_shared_level_increment(parents: int, floor: int) -> None:
    prefix: Term = "K", "S"
    costs = []
    for edges in product("abcdef"[: 2 * parents], repeat=2 * parents):
        names = tuple(dict.fromkeys(edges))
        if names != tuple("abcdef"[: len(names)]):
            continue
        pairs = tuple(zip(edges[::2], edges[1::2], strict=True))
        if len(set(pairs)) != parents:
            continue
        body = prefix
        for zero, one in pairs:
            node = ((("S", "S"), _I), zero) if zero == one else (("S", zero), one)
            body = body, node
        for name in reversed(names):
            body = _abstract(name, body)
        costs.append(len(_render(body)) - len(_render(prefix)))
    assert min(costs) == floor


def _table(profile: str) -> str:
    return "".join(profile[row.bit_count()] for row in range(1 << (len(profile) - 1)))


def _routes(table: str) -> str:
    """The race without the lookup, whose terms are walked (W, K)."""
    n = len(table).bit_length() - 1
    best = _unshared(table, n)
    return _shared(table, n, len(best)) or best


@pytest.mark.medium
def test_native_maximizers() -> None:
    """The unshared routes answer, at 26n + 74 characters.

    From 16 inputs the doubled parity is narrow and ships the shared levels,
    whose W and K are checked in test_boolean_kiss.
    """
    from esolangs.languages.kiss.generator import _unshared

    for n in range(8, 18):
        table = _table(("001" * n)[: n + 1])
        spaces = [table]
        if 11 <= n <= 13:
            spaces.append("0" + "1" * ((1 << n) - 1))
        if 14 <= n <= 15:
            spaces.append(_table(("01" * n)[: n + 1]))
        if n >= 16:
            half = "".join(str(i.bit_count() % 2) for i in range(1 << (n - 1)))
            spaces.append(half * 2)
        for candidate in spaces:
            source = _unshared(candidate, n)
            if candidate == table:
                assert len(source) == 26 * n + 74
            for row in (0, len(table) // 3, len(table) - 1):
                stream = ScriptedIO(f"{row:0{n}b}")
                machine = _Machine(source, stream)
                while not machine.halted:
                    machine.step()
                assert stream.getvalue() == candidate[row]
                assert stream.progress() == n
