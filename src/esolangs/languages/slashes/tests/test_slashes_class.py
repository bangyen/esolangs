"""Two-counter machines in ///: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.slashes.interpreter import run
from tests.support.counter_machine import REPORTING
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)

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
        else:
            rules.append((f"1{here}" if arg == 0 else f"{here}2", go))
            rules.append((here, other[0]))
    # At the halt the state moves to the mark for the next copy and takes it away.
    rules += [(rf"[\{halt}]", r"[\h0"), (r"1[\h", r"[\h1"), (r"(\x[\h", "")]
    rules += [(rf"[\{state};", rf"[\{state}]") for state in range(halt + 1)]
    code = "".join(f"/{old}/{new}/" for old, new in rules) + _COPY
    text = "".join(_SIGNS.get(char, char) for char in code) + "cw"
    for sign in "sbvw":
        text = text.replace(f"c{sign}", rf"c\{sign}")
    data = "1" * start[0] + "[0]" + "2" * start[1]
    return f"{code.replace('@', text)}(x{data}"


def _run(code: str) -> str:
    return native_runner(run)(code).replace("2", "1")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("///", compile_machine)
