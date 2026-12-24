"""Two-counter machines in Very logical esolang: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.very_logical_esolang.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_endless, check_short
from tests.support.two_stacks import check_stacks, has_stacks

#: What the halting state leaves holds a bare ``0`` and ``1``, which print.
_TRAILER = "01"

#: A combinator, a variable, or an application.
type _Term = str | tuple[_Term, _Term]


def _apply(head: _Term, *args: _Term) -> _Term:
    for arg in args:
        head = (head, arg)
    return head


_B = _apply("C", _apply("G", ("C", "C"), ("G", "I")))
_W = ("C", _apply(_B, ("L", "I"), ("C", "C")))
_S = _apply(_B, (_B, _W), _apply(_B, _B, "C"))


def _has(term: _Term, name: str) -> bool:
    if isinstance(term, str):
        return term == name
    return _has(term[0], name) or _has(term[1], name)


def _function(names: str, body: _Term) -> _Term:
    """Return the term that takes ``names`` to ``body``, which uses each of them."""
    for name in reversed(names.split()):
        body = _abstract(name, body)
    return body


def _abstract(name: str, body: _Term) -> _Term:
    if body == name:
        return "I"
    assert isinstance(body, tuple), f"{name} is not used"
    left, right = body
    if not _has(left, name):
        return left if right == name else _apply(_B, left, _abstract(name, right))
    if not _has(right, name):
        return _apply("C", _abstract(name, left), right)
    if right == name:
        # ``S x I`` would wrap the second copy, which goes on from step to step.
        return _apply(_W, _abstract(name, left))
    return _apply(_S, _abstract(name, left), _abstract(name, right))


def _text(term: _Term) -> str:
    """Write ``term`` in CC syntax."""
    if isinstance(term, str):
        return term
    left, right = term
    return _text(left) + (right if isinstance(right, str) else f"({_text(right)})")


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: a driver applied to itself, a state and the counters."""
    halt = len(machine)
    # Nothing can be discarded, but applied to enough ``I``s every term that is
    # dropped below becomes ``I``.
    drop = _function("x", _apply("x", *["I"] * (halt + 16)))
    zero = _function("z p", _apply(drop, "p", "z"))
    more = _function("n z p", _apply(drop, "z", ("p", "n")))

    if has_stacks(machine):
        # What a stack goes to: for the bottom, for a 1 and for a 0.
        zero = _function("z p q", _apply(drop, "p", _apply(drop, "q", "z")))
    one = _function("n z p q", _apply(drop, "z", _apply(drop, "q", ("p", "n"))))
    nought = _function("n z p q", _apply(drop, "z", _apply(drop, "p", ("q", "n"))))

    def state(which: int) -> _Term:
        """Return the function that takes every state's code to this one's."""
        names = [f"x{i}" for i in range(halt + 1)]
        dropped = [(drop, name) for name in names if name != names[which]]
        return _function(" ".join(names), _apply("I", *dropped, names[which]))

    def call(to: int, a: _Term = "a", b: _Term = "b") -> _Term:
        return _apply("s", "s", "e", "o", state(to), a, b)

    codes: list[_Term] = []
    for op, arg, *to in machine:
        mine, other = "ab"[arg], "ba"[arg]
        if op == "inc":
            body = call(to[0], **{mine: (more, mine)})
        elif op == "out":
            body = ("eo"[arg], call(to[0]))
        elif op == "push":
            body = call(to[0], **{mine: (one if to[1] else nought, mine)})
        elif op == "pop":
            rest = [_function(f"n s e o {other}", call(j, **{mine: "n"})) for j in to]
            empty = _function(f"s e o {other}", call(to[2], **{mine: zero}))
            body = _apply(mine, empty, rest[0], rest[1], "s", "e", "o", other)
        else:
            empty = _function(f"s e o {other}", call(to[1], **{mine: zero}))
            full = _function(f"n s e o {other}", call(to[0], **{mine: "n"}))
            body = _apply(mine, empty, full, "s", "e", "o", other)
        codes.append(_function("s e o a b", body))
    codes.append(_function("s e o a b z", _apply("z", "s", "e", "o", "a", "b")))
    driver = _function("s e o k a b", _apply("k", *codes, "s", "e", "o", "a", "b"))
    counters = []
    for value in start:
        count = zero
        for _ in range(value):
            count = (more, count)
        counters.append(count)
    return _text(_apply(driver, driver, "0", "1", state(0), *counters))


def _run(code: str) -> str:
    """Run a compiled program, which ends by printing its two unused bits."""
    output = native_runner(run)(code)
    assert output.endswith(_TRAILER)
    return output.removesuffix(_TRAILER)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=8)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Very logical esolang", compile_machine)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run, count=4, long=4)


@pytest.mark.medium
def test_a_step_costs_the_same_later() -> None:
    """Count up in bits forever: an increment's steps depend on its carries alone."""
    counter: Machine = [
        ("pop", 0, 1, 2, 2),
        ("push", 1, 0, 0),
        ("push", 0, 3, 1),
        ("pop", 1, 4, 4, 5),
        ("push", 0, 3, 0),
        ("out", 0, 0),
    ]
    io = ScriptedIO("")
    machine = _Machine(compile_machine(counter, (0, 0)), io)
    costs: dict[int, list[int]] = {}
    for nth in range(1, 25):
        steps = 0
        while len(io.getvalue()) < nth:
            machine.step()
            steps += 1
        costs.setdefault((nth & -nth).bit_length(), []).append(steps)
    # The first of each kind also meets the bottom of the stack.
    assert [len(set(cost[1:])) for cost in costs.values()] == [1, 1, 1, 1, 0]
