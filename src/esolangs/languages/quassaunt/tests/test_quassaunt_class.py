"""Two-counter machines in Quassaunt: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.quassaunt.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)


def _get(name: str) -> str:
    """Return code that pushes the string in a variable, a set of one string."""
    return f"@@{name}?%%Obtain?@@?%%Swap?@@?%%Swap?@@?%%Concatenateall"


def _set(name: str, value: str) -> str:
    return f"@@{name}?{value}?%%Empty?%%Makecontain?%%Store"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, with the code of each state and branch in a variable.

    A counter is a string of as many 1s.
    """

    def go(state: int) -> str:
        return f"{_get(f'[{state}]')}?%%Evaluatepermanently"

    codes = {f"[{len(machine)}]": ""}
    for state, (op, arg, *to) in enumerate(machine):
        counter = "[ab]"[arg + 1].join("[]")
        if op == "out":
            code = f"@@{arg}?%%Printtoconsole?{go(to[0])}"
        elif op == "inc":
            code = _set(counter, f"{_get(counter)}?@@1?%%Concatenate")
            code += f"?{go(to[0])}"
        else:
            codes[f"[{state}y]"] = (
                _set(counter, f"{_get(counter)}?%%Tail") + f"?{go(to[0])}"
            )
            codes[f"[{state}n]"] = go(to[1])
            # The first code runs unless the counter is the empty string.
            code = (
                f"{_get(f'[{state}y]')}?@@{counter}?%%Obtain?"
                f"{_get(f'[{state}n]')}?@@?%%Empty?%%Makecontain?%%Ifdisjoint"
            )
        codes[f"[{state}]"] = code
    for name, count in zip(("[a]", "[b]"), start, strict=True):
        codes[name] = "1" * count
    # Words outside of a string are apart by whitespace.
    words = []
    for name, value in codes.items():
        words += [f"@@{name}", f"@@{value}", "%%Empty %%Makecontain %%Store"]
    words.append(go(0).replace("?", " "))
    return "\n".join(words)


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Quassaunt", compile_machine)
