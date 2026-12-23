"""What Flipscript can compute: docs/proofs/weaker-classes.md and halting-cost.md.

A num is a double, so a counter stops at 2^53 and the programs are finite.  The
two-counter machines here stay below that.
"""

from __future__ import annotations

import random

import pytest

from esolangs import ExecutionLimits, Language
from esolangs.exceptions import ExecutionCapError
from esolangs.languages.flipscript.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.ring_machine import Ring, cases, endless


def _pick(on_zero: int, on_one: int) -> str:
    """Return one of two numbers, by whether ``T`` is 0 or 1."""
    more = on_one - on_zero
    return (f"{more}*T" if more >= 0 else f"0-{-more}*T") + f"+{on_zero}"


def compile_ring(ring: Ring, size: int) -> str:
    """Return a program whose variables ``C(0)``, ``C(1)``, ... are the ring.

    ``H`` is the head and ``S`` the state, which takes five lines.
    """
    lines = ["start(0)", *(f"num C({cell}) = 0" for cell in range(size))]
    lines += ["num H = 0", "num S = 0", "up flip(1==1)", "down jump S*5+1"]
    for (nought, if_nought), (one, if_one) in ring:
        code = ["num T = C(H)", f"num C(H) = {_pick(nought, one)}"]
        code += [f"num S = {_pick(if_nought, if_one)}", f"num H = H+1%{size}"]
        lines += [f"down {line}" for line in [*code, "flip(1==1)"]]
    lines += [f"output(C({cell}))" for cell in range(size)]
    return "\n".join([*lines, "stop"])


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
            code.append(f"num S = {_pick(to[1], to[0])}")
        code += ["num T = 0"] * (5 - len(code)) + ["flip(1==1)"]
        lines += [f"down {line}" for line in code]
    return "\n".join([*lines, "stop"])


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Flipscript", compile_machine)


def test_a_number_stops_growing() -> None:
    """So only finitely many values can be held, and no counter."""
    lines = ["start(0)", f"num A = {2**53}", "num B = A+1", "output(B-A)", "stop"]
    assert _run("\n".join(lines)) == "0"


@pytest.mark.parametrize("size", [1, 7])
def test_every_ring_machine_compiles(size: int) -> None:
    for ring, cells in cases(size, 20, least=size, cap=60):
        assert _run(compile_ring(ring, size)) == "".join(map(str, cells)), ring


def test_an_endless_ring_machine_runs_on() -> None:
    result = Language("Flipscript").run(
        compile_ring(endless(3), 3), limits=ExecutionLimits(max_steps=20_000)
    )
    assert isinstance(result.error, ExecutionCapError)


_NAMES = "A", "B", "C", "D"
_LITERALS = "p", "q"


def _strings_program(rng: random.Random) -> str:
    """Return a program that reads, copies and compares strings."""

    def value() -> str:
        return rng.choice([*_NAMES, *(f'"{text}"' for text in _LITERALS)])

    lines = [f"string {name} = input" for name in _NAMES]
    lines += ["start(0)", "up flip(1==1)", *lines]
    for _ in range(rng.randint(8, 16)):
        way = rng.choice(["", "", "up ", "down "])
        name = rng.choice(_NAMES)
        lines.append(
            way
            + rng.choice(
                [
                    f"string {name} = input",
                    f"string {name} = {value()}",
                    f"flip({name}$={value()})",
                    f"flip({name}$!={value()})",
                ]
            )
        )
    return "\n".join(lines)


def _path(code: str, texts: list[str]) -> tuple[list[tuple[int, int]], list[str]]:
    """Return the lines run, and the input with a short name for each string.

    A string that the source has keeps its name.  Another one gets the name of the
    same string in a variable, or one that no variable has.
    """
    machine = _Machine(code, ScriptedIO("\n".join(texts) + "\n"))
    names = {text: text for text in _LITERALS}
    path, short, left = [], [], iter(texts)
    for _ in range(300):
        path.append((machine.way, machine.ind))
        if machine.halted:
            break
        line = machine.lines[machine.ind]
        guard = {"up": -1, "down": 1}.get(line.split()[0], machine.way)
        if line.endswith("= input") and guard == machine.way:
            text = next(left)
            kept = {value for _, value in machine.env.values()} | set(_LITERALS)
            names = {old: name for old, name in names.items() if old in kept}
            if text not in names:
                free = (str(k) for k in range(len(_NAMES) + 1))
                names[text] = next(k for k in free if k not in names.values())
            short.append(names[text])
        machine.step()
    return path, short


def test_short_strings_do_for_long_ones() -> None:
    rng = random.Random(0)
    count = [0, 0]
    changed = 0
    for _ in range(400):
        code = _strings_program(rng)
        pool = ["x" * rng.randint(50, 90) + str(k) for k in range(9)]
        texts = rng.choices([*pool, *_LITERALS], k=301)
        path, short = _path(code, texts)
        assert _path(code, short + ["0"] * 300)[0] == path
        # Control: all strings but the source's get one name.
        same = [text if text in _LITERALS else "0" for text in short]
        changed += _path(code, same + ["0"] * 300)[0][: len(path)] != path
        # A run that halts ends below the last line.
        count[path[-1][1] == code.count("\n") + 1] += 1
    assert min(count) > 20, count
    assert changed > 20
