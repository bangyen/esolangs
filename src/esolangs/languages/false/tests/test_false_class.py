"""Two-counter machines in FALSE: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.false.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose numbers stay small.

    Counter 0 is how many 1s lie on the stack, and counter 1 how deep the
    function ``m`` is in calls of itself.  ``s`` is the state, ``r`` whether this
    call goes on, ``h`` whether the machine has halted.
    """
    halt = len(machine)
    # States past the halting one raise counter 1 to its start.
    states = [*machine, ("halt", 0, 0)]
    states += [("inc", 1, halt + 2 + nth) for nth in range(start[1])]
    states.append(("inc", 0, halt + 2 + start[1]))
    states.append(("dec", 0, 0, 0))
    body = []
    for state, (op, arg, *to) in enumerate(states):
        go, *other = [f"{target}s:" for target in to]
        if op == "halt":
            code = "0~h:0r:"
        elif op == "out":
            code = f"{arg}.{go}"
        elif op == "inc":
            # The call comes back for a ``dec``, or because all is over.
            code = f"1 {go}" if arg == 0 else f"{go}m;!h;~r:"
        elif op == "push" and arg == 0:
            code = f"{to[1] + 1} {go}"
        elif op == "push":
            # Where the call comes back to tells the bit.
            code = f"{go}m;!h;~$[{'zo'[to[1]]};s:]?r:"
        elif op == "pop" and arg == 0:
            one, nought = (
                f"$1={'~' * bit}[{state}s:]?" for bit, state in ((1, to[0]), (0, to[1]))
            )
            code = f"{to[2]}s:$[{one}{nought}%]?"
        elif op == "pop":
            # The outermost call has none to go back to, so it takes ``t``.
            code = f"{to[0]}o:{to[1]}z:{to[2]}t:0r:"
        elif arg == 0:
            code = f"{other[0]}$[%{go}]?"
        else:
            # The caller goes on in ``j``; the outermost has none, so takes ``k``.
            code = f"{go}{to[1]}t:0r:"
        body.append(f"s;{state}=r;&[{code}]?")
    ones = "1 " * start[0]
    again = "[h;~][m;!h;~[t;s:]?h;~r:]#"
    return f"[[r;][{''.join(body)}]#]m:0 {ones}{halt + 1}s:0h:0~r:{again}"


_run = native_runner(run)


@pytest.mark.slow
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("FALSE", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "FALSE")
    assert second == 2 * first
