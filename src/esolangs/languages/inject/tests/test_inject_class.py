"""Two-counter machines in Inject: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.inject.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps

#: Lines that make a block longer than the loop, so that ``skip`` sees the loop.
_PADDING = 3


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which keeps ``state:1^a2^b`` in one line.

    Each round prints the line.  After the halting state's it becomes ``0``.
    """
    machine = machine[:-REPORTING]
    loop = []
    for state, (op, arg, *to) in enumerate(machine):
        if op == "inc":
            put = r"1\g<1>" if arg == 0 else r"\g<1>2"
            rules = [("(.*)", put)]
        elif op == "push":
            put = rf"{to[1]}\g<1>" if arg == 0 else rf"\g<1>{'32'[to[1]]}"
            rules = [("(.*)", put)]
        elif op == "pop":
            finds = (
                ("1(.*)", "0(.*)", "([23]*)")
                if arg == 0
                else ("(.*)2", "(.*)3", "([01]*)")
            )
            rules = [(find, r"\g<1>") for find in finds]
        elif arg == 0:
            rules = [("1(.*)", r"\g<1>"), ("(2*)", r"\g<1>")]
        else:
            rules = [("(.*)2", r"\g<1>"), ("(1*)", r"\g<1>")]
        loop += [
            f"inject d=^{state}:{find}$/{target}:{put}"
            for (find, put), target in zip(rules, to[: len(rules)], strict=True)
        ]
    loop += ["send d", f"inject d=^{len(machine)}:.*$/0", "skipq d zero"]
    data = ["d;", f"0:{'1' * start[0]}{'2' * start[1]}", "d;", "zero;", "0", "zero;"]
    padding = ["-"] * (len(loop) + _PADDING)
    return "\n".join(
        ["loop;", *loop, "past;", "skip", "loop;", *padding, "past;", *data]
    )


def _run(code: str) -> str:
    """Return the last line printed as the simulator prints the counters."""
    last = native_runner(run)(code.splitlines()).splitlines()[-1]
    ones = last.partition(":")[2]
    return "1" * ones.count("1") + "0" + "1" * ones.count("2")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Inject", compile_machine, output=None)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        lambda code: native_runner(run)(code.splitlines()).split(":")[-1].strip(),
        final=lambda first, second: first[::-1] + second.translate({49: "2", 48: "3"}),
    )


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Inject", final=True)
    assert second == 2 * first
