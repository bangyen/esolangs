"""Two-counter machines in ///: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.slashes.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps

#: The end of a round, which copies the program.  ``@`` is where its own encoded
#: text goes, with ``/`` as ``cs``, ``\\`` as ``cb``, ``@`` as ``cv`` and the mark
#: for the next copy as ``cw``.  A pattern is cut by a ``\\``, which spells the
#: same, so that a rule never changes the text of another.
_COPY = "".join(
    [
        r"/(\x/@/",
        # The copy's own signs, before the encoded text joins it.
        *(rf"/c\{sign}/(\{sign}/" for sign in "sbvw"),
        r"/(\v/@/",
        # In the encoded text, put the cuts back.
        *(rf"/c\{sign}/(\d(\b{sign}/" for sign in "sbvw"),
        r"/(\s/\//",
        r"/(\b/\\/",
        r"/(\d/c/",
        r"/(\w/(\x/",
    ]
)
_SIGNS = {"/": "cs", "\\": "cb", "@": "cv"}


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which keeps ``1^a [state] 2^b`` after its code."""
    machine = machine[:-REPORTING]
    halt = len(machine)
    # A state just entered is ``[j;``, so that it waits for the next round.
    rules = []
    for state, (op, arg, *to) in enumerate(machine):
        here = rf"[\{state}]"
        go, *other = [rf"[\{target};" for target in to]
        if op == "inc":
            rules.append((here, f"1{go}" if arg == 0 else f"{go}2"))
        elif op == "push":
            rules.append((here, f"{to[1]}{go}" if arg == 0 else f"{go}{'32'[to[1]]}"))
        elif op == "pop":
            for nth, then in enumerate((go, other[0])):
                one = f"{'10'[nth]}{here}" if arg == 0 else f"{here}{'23'[nth]}"
                rules.append((one, then))
            rules.append((here, other[1]))
        else:
            rules.append((f"1{here}" if arg == 0 else f"{here}2", go))
            rules.append((here, other[0]))
    # At the halt the state moves to the mark for the next copy and takes it away.
    rules += [
        (rf"[\{halt}]", r"[\h0"),
        (r"1[\h", r"[\h1"),
        (r"0[\h", r"[\h0"),
        (r"(\x[\h", ""),
    ]
    rules += [(rf"[\{state};", rf"[\{state}]") for state in range(halt + 1)]
    code = "".join(f"/{old}/{new}/" for old, new in rules) + _COPY
    text = "".join(_SIGNS.get(char, char) for char in code) + "cw"
    for sign in "sbvw":
        text = text.replace(f"c{sign}", rf"c\{sign}")
    data = "1" * start[0] + "[0]" + "2" * start[1]
    return f"{code.replace('@', text)}(x{data}"


def _run(code: str) -> str:
    return native_runner(run)(code).replace("2", "1")


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("///", compile_machine)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        lambda code: native_runner(run)(code).translate({50: "1", 51: "0"}),
        final=lambda first, second: f"{first}0{second[::-1]}",
    )


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "///", final=True)
    assert second == 2 * first
