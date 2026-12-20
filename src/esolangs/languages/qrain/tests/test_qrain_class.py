"""Machines in Qrain, in one cell and on a tape: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from collections import deque
from itertools import count, groupby, takewhile

from esolangs.languages.qrain.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.bit_tape import Tape, lower
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks

#: Move a run of 1s to the back, or one 0.
_ONES, _ZERO = "[+-]", "+-"


def _setup(runs: list[int]) -> str:
    """Return code that fills the queue with six runs of these lengths, 1s first.

    It leaves a 1 in the output, so that ``+`` copies the front bit.
    """
    nine = "+" * 9
    # With a 0 in the output ``+`` inverts.  This gives 1^9 0^9.
    code = f"++-.+{nine}-{nine}{'-' * 9}{nine}"
    # Copying from the 1s, then inverting from the 0s, adds two runs.
    code += f".{nine}-{nine}.{nine}-{nine}" * 2 + "."
    old = [1, 9, 9, 9, 9, 9]
    return code + "".join(
        "+" * new + "-" * had for new, had in zip(runs, old, strict=True)
    )


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which ends with the counters in its one queue."""
    machine = machine[:-REPORTING]
    halt = len(machine)
    tail = 2 * halt + 5

    def finish(to: int, lead: int, rest: int) -> str:
        """Return code for the 0s after the counters and for the new state."""
        return "+" * lead + "-" * tail + enter(to, rest)

    def enter(to: int, rest: int) -> str:
        """Write state ``to``, move the counters behind it and add ``rest`` 0s."""
        return f"{'+' * (to + 1)}-{_ZERO}{_ONES}{_ZERO}{_ONES}{'+' * rest}"

    def work(state: int) -> str:
        """Return the operation's code, from the first counter's front."""
        op, arg, *to = machine[state]
        rest = tail - state - 1
        # One 0 in front for each level to leave, and one more to halt.
        leads = [state + 1 + (target == halt) for target in to]
        if op == "inc":
            first = ("+" + _ONES + _ZERO + _ONES, _ONES + _ZERO + "+" + _ONES)[arg]
            return first + finish(to[0], leads[0], rest)
        more, none = leads
        if arg == 0:
            return (
                f"+-[-{_ONES}{_ZERO}{_ONES}{finish(to[0], more + 1, rest - 1)}]"
                f"{_ZERO}[{_ONES}{finish(to[1], none, rest)}]"
            )
        return (
            f"{_ONES}{_ZERO}+-[-{_ONES}{finish(to[0], more + tail, rest - none)}]"
            f"{'+' * none}{'-' * tail}[{enter(to[1], rest)}]"
        )

    code = ""
    for state in reversed(range(halt)):
        deeper = f"[{code}]" if code else ""
        code = f"-{deeper}{_ZERO}[{work(state)}]"
    runs = [1, 1, start[0] + 1, 1, start[1] + 1, tail]
    return _setup(runs) + (f"[+{code}{_ZERO}]" if halt else "")


def _queues(code: str) -> dict[int, deque[int]]:
    """Run the program and return its queues."""
    machine = _Machine(code, ScriptedIO())
    while not machine.halted:
        machine.step()
    return machine.queues


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    assert not set(code) & set("<>")
    [queue] = _queues(code).values()
    _, ones, twos = [len([*run]) - 1 for bit, run in groupby(queue) if bit]
    return "1" * ones + "0" + "1" * twos


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    # The setup moves five bytes through the output.
    check_endless("Qrain", compile_machine, output="\xfe\1\xfe\1\xfe")


def test_two_stacks_agree_with_a_simulator() -> None:
    # No output, so ``+`` adds the inverse of the front: 0 or nothing becomes 1.
    flip = "+-+[-++]--"
    tape = Tape(">", "<", flip, flip, "[", "]", str)

    def show(code: str) -> str:
        queues = _queues(code)
        assert max(map(len, queues.values())) == 1
        cells = {at for at, queue in queues.items() if any(queue)}
        home = len(code) - len(code.lstrip(">"))
        shown = ""
        for at in range(home + 4, home + 6):
            items = takewhile(cells.__contains__, count(at, 4))
            shown += "".join(str(int(item + 2 in cells)) for item in items) + " "
        return shown

    check_stacks(
        lambda machine, start: lower(machine[:-REPORTING], start, tape),
        show,
        final=lambda first, second: f"{first} {second} ",
    )
