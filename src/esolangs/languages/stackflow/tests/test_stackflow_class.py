"""Two-counter machines in StackFlow: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.stackflow.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: stacks 2 and 3 are the counters, and 6 prints.

    Stacks 1 and 4 hold where a test goes, for a positive counter and for 0.
    A rule names a stack once, so stack 5 leads back to stack 1.
    """
    states = []
    for state, (op, arg, *to) in enumerate(machine):
        go = f"push `s{to[0]}` on 1; "
        if op == "out":
            rule = f"{go}push `{arg}` on 6; pop 5"
        elif op == "inc":
            rule = f"{go}push `1` on {2 + arg}; pop 5"
        else:
            rule = f"{go}push `s{to[1]}` on 4; pop {2 + arg}"
        states.append(f"* `s{state}`: {rule}")
    states += [f"* `s{len(machine)}`: halt", "* `end`: halt"]
    counter = ["* `1`: pop 1", "* `end`: push `end` on {}; pop 4"]
    relay = ["* `end`: push `end` on 5; pop 1"]
    stacks = [
        (["s0"], states),
        (["1"] * start[0], counter),
        (["1"] * start[1], counter),
        ([], states),
        ([], relay),
        ([], ["* `end`: halt", "* `0`: halt", "* `1`: halt"]),
    ]
    blocks = []
    for number, (held, rules) in enumerate(stacks, 1):
        row = " ".join(f"`{symbol}`" for symbol in ["end", *held])
        blocks += [f"Stack {number}\n-------", f"Initial contents: {row}", "Rules:"]
        blocks.append("\n".join(rules).replace("{}", str(number)))
    return "\n\n".join(blocks)


def _run(code: str) -> str:
    return native_runner(run)(code).replace("\n", "")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("StackFlow", compile_machine)
