"""Two-counter machines in Yayimhere II: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.yayimhere_like_esolang_ii.generator import (
    _DIGITS,
    _PAIR,
    _STOP,
    _app,
    _lambda,
    _Term,
    _tokens,
)
from esolangs.languages.yayimhere_like_esolang_ii.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_endless,
    check_short,
)

#: No combinator drops an argument, so what is not used is given to ``junk``, which
#: goes along and ends up behind the mark for the end of the output.  A counter takes
#: the function for a number above 0, the one for 0, and ``junk``.
_ZERO = _lambda(_app("zero", _app("junk", "more")), "more", "zero", "junk")


def _successor(term: _Term) -> _Term:
    body = _app("more", term, _app("junk", "zero"))
    return _lambda(body, "more", "zero", "junk")


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the term: a table of the states, which is given to itself."""
    names = [f"x{state}" for state in range(len(machine) + 1)]

    def go(state: int, *counters: _Term) -> _Term:
        others = [name for name in names if name != names[state]]
        body = _app(names[state], "table", "a", "b", _app("junk", *others))
        choose = _lambda(body, *names, "table", "a", "b", "junk")
        return _app("table", "table", choose, *counters)

    states: list[_Term] = []
    for op, arg, *to in machine:
        counters: list[_Term] = ["a", "b"]
        if op == "out":
            body = _app(_PAIR, _DIGITS[arg], _app(go(to[0], "a", "b"), "junk"))
        elif op == "inc":
            counters[arg] = _successor(counters[arg])
            body = _app(go(to[0], *counters), "junk")
        else:
            counter = counters[arg]
            counters[arg] = "n"
            more = _lambda(go(to[0], *counters), "n")
            counters[arg] = _ZERO
            body = _app(counter, more, go(to[1], *counters), "junk")
        states.append(_lambda(body, "table", "a", "b", "junk"))
    end = _app(_PAIR, _STOP, _app("junk", "table", "a", "b"))
    states.append(_lambda(end, "table", "a", "b", "junk"))
    table = _lambda(_app("choose", *states, "table"), "table", "choose")
    values = []
    for value in start:
        counter = _ZERO
        for _ in range(value):
            counter = _successor(counter)
        values.append(counter)
    return "".join(_tokens(_app(_lambda(go(0, *values), "table"), table)))


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=12)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Yayimhere-like esolang II", compile_machine)
