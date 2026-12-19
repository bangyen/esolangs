"""Two-counter machines in Container: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.container.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: a state's containers hold 1 for one tick at a time."""
    rules: dict[str, list[str]] = {f"c{c}={value}": [] for c, value in enumerate(start)}
    counters = list(rules)
    rules |= {"OUT=48": [], "PRINT": ["-1 PRINT>=1"], "EXIT": []}

    def pulse(name: str, initial: str = "") -> str:
        """Declare a container that is 1 only in the tick after it is set."""
        rules[f"{name}{initial}"] = [f"-1 {name}>=1"]
        return name

    heads = [
        pulse(f"s{state}", "" if state else "=1") + ("" if state else "=1")
        for state in range(len(machine) + 1)
    ]

    def enter(state: int, when: str) -> None:
        rules[heads[state]].append(f"1 {when}")

    for state, (op, arg, *to) in enumerate(machine):
        here = f"s{state}>=1"
        if op == "inc":
            rules[counters[arg]].append(f"1 {here}")
            enter(to[0], here)
        elif op == "dec":
            # ``more`` is the sum of the pulse and whether the counter is
            # positive, a tick late; ``none`` uses whether it is 0.
            more, none = f"more{state}", f"none{state}"
            rules[more] = [f"1 {here}", f"1 c{arg}>=1"]
            rules[none] = [f"1 {here}", f"1 c{arg}<=0"]
            for name in (more, none):
                rules[name] += [f"-1 {name}>=1", f"-1 {name}>=2"]
            rules[counters[arg]].append(f"-1 {more}>=2")
            enter(to[0], f"{more}>=2")
            enter(to[1], f"{none}>=2")
        else:
            show, after = pulse(f"show{state}"), pulse(f"after{state}")
            rules["OUT=48"] += [f"{arg} {here}", f"-{arg} {after}>=1"]
            rules[show].append(f"1 {here}")
            rules["PRINT"].append(f"1 {show}>=1")
            rules[after].append(f"1 {show}>=1")
            enter(to[0], f"{after}>=1")
    rules["EXIT"].append(f"1 s{len(machine)}>=1")
    return "\n".join(
        line for name, body in rules.items() for line in [f"{name}:", *body]
    )


def _run(code: str) -> str:
    return native_runner(run)(code.splitlines())


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


@pytest.mark.medium
def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Container", compile_machine)
