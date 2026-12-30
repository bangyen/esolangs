"""Two-counter machines in Combientièm: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import json
import re

from esolangs.languages.combientiem.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, has_stacks

#: The first state's character.
_FIRST = 0x4E00


def _define(char: str, text: str) -> str:
    """Return code that makes ``text`` what ``char`` runs."""
    quoted = "".join("L" + c if c in "DLpq" else c for c in text)
    return f"N{char}{quoted}D"


#: Running ``p`` or ``q`` while compiling then appends what it holds.
_COPYING = _define("1", "R1D") + _define("0", "R0D")


def _rewrite(counter: str, into: str, one: str, zero: str) -> str:
    """Run a counter's ``1...10``, whose first character starts ``into``."""
    return _define("1", f"M{into}{one}") + _define("0", zero) + counter + "D"


#: A stack is text too, where a 2 is a 0.
_COPYING_STACKS = _define("2", "R2D") + _COPYING


def _take(counter: str, into: str, one: str, two: str, zero: str) -> str:
    """Run a stack's text, whose first character starts ``into``."""
    return _define("2", two) + _rewrite(counter, into, one, zero)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which prints the counters as ``1^a 0 1^b 0``."""
    machine = machine[:-REPORTING]

    def name(state: int) -> str:
        return chr(_FIRST + state)

    stacks = has_stacks(machine)
    copying = _COPYING_STACKS if stacks else _COPYING
    out = []
    for state, (op, arg, *to) in enumerate(machine):
        counter = "ab"[arg]
        if op == "inc":
            code = _rewrite(counter, "q", "11", "Mq10")
            then = name(to[0])
        elif op == "push":
            bit = str(2 - to[1])
            code = _take(counter, "q", f"{bit}1", f"Mq{bit}2", f"Mq{bit}0")
            then = name(to[0])
        elif op == "pop":
            nought = _define("J", name(to[1])) + "Mq"
            empty = _define("J", name(to[2])) + "Mq0"
            code = _define("J", name(to[0])) + _take(counter, "q", "", nought, empty)
            then = "J"
        else:
            empty = _define("J", name(to[1])) + "Mq0"
            code = _define("J", name(to[0])) + _rewrite(counter, "q", "", empty)
            then = "J"
        out.append(_define(name(state), f"{code}{copying}N{counter}qD{then}"))
    show = _rewrite("a", "p", "1", "Mp0") + _rewrite("b", "q", "1", "Mq0")
    if stacks:
        show = _take("a", "p", "1", "Mp2", "Mp0") + _take("b", "q", "1", "Mq2", "Mq0")
    out.append(_define(name(len(machine)), f"{show}{copying}NrpqD"))
    out += [_define(c, "1" * n + "0") for c, n in zip("ab", start, strict=True)]
    return "".join(out) + name(0)


def _run(code: str) -> str:
    """The current definition, read off its bracketed entry in the state at exit."""
    (definition,) = _CURRENT.findall(native_runner(run)(code))
    output = json.loads(definition)
    assert output.endswith("0")
    return output[:-1]


_CURRENT = re.compile(
    r'^Dictionary:.* \[\("(?:[^"\\]|\\.)*", \w+\) = ("(?:[^"\\]|\\.)*")\]', re.MULTILINE
)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Combientièm", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        lambda code: _run(code).replace("2", "0"),
        final=lambda first, second: f"{first[::-1]}0{second[::-1]}",
    )
