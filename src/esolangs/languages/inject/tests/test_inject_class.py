"""Two-counter machines in Inject: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.inject.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)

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
        elif arg == 0:
            rules = [("1(.*)", r"\g<1>"), ("(2*)", r"\g<1>")]
        else:
            rules = [("(.*)2", r"\g<1>"), ("(1*)", r"\g<1>")]
        loop += [
            f"inject d=^{state}:{find}$/{target}:{put}"
            for (find, put), target in zip(rules, to, strict=True)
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
