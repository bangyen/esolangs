"""A universal two-stack machine in ZTOALC L: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from functools import cache

import pytest

from esolangs import ExecutionBudgetError, ExecutionLimits, Language
from esolangs.languages.ztoalc_l.interpreter import _Machine, _prepare_source
from esolangs.runtime.io import ScriptedIO
from tests.support.counter_machine import REPORTING, SPIN, Machine, reporting
from tests.support.two_stacks import as_stacks, check_stacks, extra_steps

#: One machine step, with no branch: the push node and the popped top are both
#: made, and ``K[s]`` picks which, if either, becomes the top.  A node is
#: ``[bit, rest, 1]`` and the bottom ``z = [0, z, 0]``, so ``f`` is 0 on an
#: empty stack and 1 + the bit otherwise.
_STEP = [
    "c = C[s]",
    "t = T[c]",
    "f = t[2]",
    "f += t[0]",
    "n = [3]",
    "n[0] = B[s]",
    "n[1] = t",
    "n[2] = 1",
    "Y = [3]",
    "Y[0] = t",
    "Y[1] = n",
    "Y[2] = t[1]",
    "T[c] = Y[K[s]]",
    "s = X[f][s]",
    "",
    "",
]
#: A state's record: its stack, the bit it pushes, 1 to push or 2 to pop, and
#: where it goes when the stack is empty, has a 0 on top or a 1.
_READ = [
    "C[i] = input",
    "B[i] = input",
    "K[i] = input",
    *(f"X[{f}][i] = input" for f in range(3)),
    "i += 1",
    "r -= 1",
]
_INIT = [
    "m = input",
    "t = m",
    "t += 1",
    *(f"{name} = [t]" for name in "CBK"),
    "X = [3]",
    *(f"X[{f}] = [t]" for f in range(3)),
    "z = [3]",
    "z[0] = 0",
    "z[1] = z",
    "z[2] = 0",
    "T = [3]",
    "T[1] = z",
    "T[2] = z",
    "i = 1",
    "r = m",
    "s = 1",
]


def _ladder(start: int, rungs: int, halvings: int, slots: list[str]) -> dict[int, str]:
    """Place ``slots`` from odd ``start`` up rungs, a corridor, and down halvings.

    An odd slot p goes to 3p + 1, whose ``jump if 1`` steps to 3p + 2, odd again.
    After the last rung jumps climb to a multiple of ``2**halvings``, and each
    line of the halving descent is a slot.
    """
    lines, at = {}, start
    texts = iter(slots)
    for _ in range(rungs):
        lines[at], lines[3 * at + 1] = next(texts), "jump if 1"
        at = 3 * at + 2
    lines[at] = next(texts)
    low = 3 * at + 1
    top = -(-low // 2**halvings) * 2**halvings
    lines |= dict.fromkeys(range(low, top), "jump if 1")
    for _ in range(halvings):
        lines[top], top = next(texts), top // 2
    assert next(texts, None) is None
    return lines


def _corridor(low: int, high: int, test: int, text: str) -> dict[int, str]:
    return dict.fromkeys(range(low, high), "jump if 1") | {test: text}


@cache
def program() -> str:
    """Return the program: read a machine, then run it.

    The step loop is the corridor 66..90, testing ``s`` at 67, and a body from 91
    that lands at 66.  At s = 0, 67 goes to 202, climbs to 256 and halves to 1.
    The read loop is 356..420, testing at 357; at r = 0, 357 goes to 1072 and
    halves to 67.  The start, 1333, lands at 357.
    """
    parts = [
        _ladder(91, 5, 10, _STEP),
        _corridor(66, 91, 67, "jump if s"),
        dict.fromkeys(range(202, 256), "jump if 1"),
        {2**k: "" for k in range(1, 9)},
        _ladder(421, 2, 5, _READ),
        _corridor(356, 421, 357, "jump if r"),
        {1072: "", 536: "", 268: "", 134: ""},
        _ladder(1333, 6, 13, _INIT),
    ]
    lines: dict[int, str] = {}
    for part in parts:
        assert not lines.keys() & part.keys()
        lines |= part
    return "\n".join(["1333", *(lines.get(k, "") for k in range(2, max(lines) + 1))])


@cache
def _image() -> tuple[object, ...]:
    return _prepare_source(program())


def machine_input(machine: Machine, start: tuple[int, int]) -> str:
    """Return the machine as characters: states from 1, and 0 for the halt."""
    stacks = as_stacks(machine[:-REPORTING], start)
    size = len(stacks)
    codes = [size]
    for op, which, *to in stacks:
        go = [0 if j >= size else j + 1 for j in to]
        if op == "push":
            codes += [which + 1, to[1], 1, go[0], go[0], go[0]]
        else:
            codes += [which + 1, 0, 2, go[2], go[1], go[0]]
    return "".join(map(chr, codes))


def _halted(stdin: str) -> tuple[_Machine, int]:
    """Run to the halt; return the machine and its steps."""
    run = _Machine(_image(), ScriptedIO(stdin))  # type: ignore[arg-type]
    for steps in range(10**7):
        if run.halted:
            return run, steps
        run.step()
    raise AssertionError("no halt")


def _stacks(stdin: str) -> str:
    """Run to the halt; return both stacks, bottom first."""
    run, _ = _halted(stdin)
    top = run.variables["T"]
    assert isinstance(top, list)
    shown = []
    for head in top[1:]:
        bits, node = "", head
        while isinstance(node, list) and node[2]:
            bits, node = f"{node[0]}{bits}", node[1]
        shown.append(bits)
    return " ".join(shown)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(machine_input, _stacks, final=lambda a, b: f"{a} {b}")


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(
        machine_input, "ZTOALC L", final=True, count=lambda stdin: _halted(stdin)[1]
    )
    assert second == 2 * first


def test_a_machine_that_never_halts_runs_forever() -> None:
    result = Language("ZTOALC L").run(
        program(),
        stdin=machine_input(reporting(SPIN), (2, 0)),
        limits=ExecutionLimits(max_steps=200_000),
    )
    assert isinstance(result.error, ExecutionBudgetError), result
