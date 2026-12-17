"""Finite comparisons for the shared levels and the profile list."""

from itertools import product

import pytest

from checks.certification.resource_evidence import resource_bounds
from esolangs.languages.kiss.generator import (
    _I,
    _abstract,
    _counted,
    _render,
    _shared,
    _unshared,
)
from esolangs.languages.kiss.interpreter import _advance, _Machine
from esolangs.runtime.combinators import Term, parse, unwind
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState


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
def test_finite_competitors() -> None:
    bounds = resource_bounds("Kiss")
    for n in range(1, 17):
        execution = bounds["execution"].formula(n, "")
        workspace = bounds["workspace"].formula(n, "")
        # A full half under one root skip gives 3T+2 atoms from two inputs.
        maxima = [(4 * n - 1, 3 * (1 << n) + 2 if n >= 2 else 5)]
        if n < 8:
            maxima.extend(
                _peaks(_routes(_table("".join(outputs))))
                for outputs in product("01", repeat=n + 1)
            )
        else:
            parity = ("01" * n)[: n + 1]
            for profile in ("1" + "0" * n, "0" * n + "1", parity):
                for bits in (profile, profile.translate(str.maketrans("01", "10"))):
                    source = _render(_counted(bits))
                    if len(source) < 26 * n + 74:
                        maxima.append(_peaks(source))
            if n <= 11:
                maxima.append(_peaks(_routes(_table(("001" * n)[: n + 1]))))
        steps = max(e for e, _ in maxima)
        bits = 8 * max(a for _, a in maxima) + 2 * n.bit_length() + 1
        assert bits == workspace
        assert steps <= execution
        if n <= 11:
            assert steps == execution


@pytest.mark.medium
def test_native_maximizers() -> None:
    """The unshared routes attain the formulas' fixed parts.

    From 16 inputs the doubled parity is narrow and ships the shared levels,
    whose W and K are checked in test_boolean_kiss.
    """
    from esolangs.languages.kiss.generator import _unshared

    bounds = resource_bounds("Kiss")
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
        peak = 0
        for candidate in spaces:
            source = _unshared(candidate, n)
            if candidate == table:
                assert len(source) == 26 * n + 74
            for row in (0, len(table) // 3, len(table) - 1):
                stream = ScriptedIO(f"{row:0{n}b}")
                machine = _Machine(source, stream)
                written = WrittenState(machine.workspace_snapshot())
                steps = 0
                while not machine.halted:
                    machine.step()
                    written.sample(machine.workspace_snapshot())
                    steps += 1
                assert stream.getvalue() == candidate[row]
                assert stream.progress() == n
                if candidate == table and row == len(table) - 1:
                    assert steps == bounds["execution"].formula(n, "")
                peak = max(peak, written.bits)
        assert peak == bounds["workspace"].formula(n, "")
