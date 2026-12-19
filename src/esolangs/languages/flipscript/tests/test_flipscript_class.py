"""Two-counter machines in Flipscript: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.flipscript.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: ``S`` is the state, and each takes six lines.

    Every line of a state runs only downward, so that its last one can turn
    back up to the jump.
    """
    lines = ["start(0)", f"num A = {start[0]}", f"num B = {start[1]}", "num S = 0"]
    lines += ["up flip(1==1)", "down jump S*6+1"]
    for op, arg, *to in machine:
        counter = "AB"[arg]
        if op == "out":
            code = [f'output("{arg}")', f"num S = {to[0]}"]
        elif op == "inc":
            code = [f"num {counter} = {counter}+1", f"num S = {to[0]}"]
        else:
            # 1 % (counter + 1) is 0 on a 0, and 1 on the rest.
            code = [f"num T = {counter}+1", "num T = 1%T"]
            code.append(f"num {counter} = {counter}-T")
            code += [f"num S = {to[0]}*T", "num T = 1-T"]
            code[-1:] = []
            less = to[1] - to[0]
            sign = f"{-less}*T" if less <= 0 else f"0-{less}*T"
            code[-1] = f"num S = {sign}+{to[1]}"
        code += ["num T = 0"] * (5 - len(code)) + ["flip(1==1)"]
        lines += [f"down {line}" for line in code]
    return "\n".join([*lines, "stop"])


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Flipscript", compile_machine)
