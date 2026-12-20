"""Two-counter machines in moar cheese :3: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.moar_cheese_3.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks

#: Move a 1 to the back and go on to the next byte.
_MOVE = "1((1) ())"
#: The same for a stack, where a 3 is a 0.
_MOVES = f"{_MOVE} 3((3) ())"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, one instruction that runs itself again for each step.

    Before a step the queue is ``1^a 0 1^b 2``, then a flag for each state: ``a`` is
    the state and ``n`` another.  An instruction has one character for a name, so the
    states cannot have names of their own.
    """
    machine = machine[:-REPORTING]

    def flags(state: int) -> str:
        return " ".join(
            "(a)" if nth == state else "(n)" for nth in range(len(machine) + 1)
        )

    # Bring the flags to the front.
    code = [f"{_MOVES} 0((0) ()) 2((2)) ()"]
    for op, arg, *to in machine:
        go, *other = [f"2((2) {flags(target)})" for target in to]
        if op == "inc" and arg == 0:
            body = f"{_MOVE} 0((1) (0) ()) {go} ()"
        elif op == "push":
            bit = "(1)" if to[1] else "(3)"
            first, then = (f"{bit} ", "") if arg == 0 else ("", f"{bit} ")
            body = f"{first}{_MOVES} 0((0) {then}()) {go} ()"
        elif op == "pop":
            # The first byte of the stack picks what the 2 will do.
            tops = " ".join(
                f"{top}({_MOVES} 0((0) ()) {then} ())"
                for top, then in ((1, go), (3, other[0]))
            )
            if arg == 0:
                body = f"{tops} {other[1]} 0({_MOVES} (0) ()) ()"
            else:
                body = f"{_MOVES} 0({tops} {other[1]} (0) ()) ()"
        elif op == "inc":
            body = f"{_MOVE} 0((0) ()) 2((1) (2) {flags(to[0])}) ()"
        else:
            # The first byte of the counter picks what the 2 will do.
            first = f"1({_MOVE} 0((0) ()) {go} ()) {other[0]}"
            if arg == 0:
                body = f"{first} 0({_MOVE} (0) ()) ()"
            else:
                body = f"{_MOVE} 0({first} (0) ()) ()"
        # What an ``a`` does is for the flags after it as well, but they are ``n``.
        code.append(f"a(x({body})) ()")
    code.append("a(x() l()) () x l")
    queue = ["(1)"] * start[0] + ["(0)"] + ["(1)"] * start[1] + ["(2)", flags(0)]
    return f"{' '.join(queue)} l({' '.join(code)}) l"


def _run(code: str) -> str:
    return native_runner(run)(code).removesuffix("2")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("moar cheese :3", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        lambda code: _run(code).replace("3", "0"),
        final=lambda first, second: f"{first[::-1]}0{second[::-1]}",
    )
