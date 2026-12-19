"""Two-counter machines in artppeice: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.artppeice.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import tag_system
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
    check_short,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: queue ``1`` is the word, and ``0`` takes what is dropped.

    A symbol is as many words as there are lines, all ``0`` but one.  That one is
    ``1``, or ``o`` for the units left at the end, which are printed.
    """
    rules, word = tag_system.lower(machine[:-REPORTING], start)
    productions, queue, size = tag_system.cyclic(rules, word)

    def words(bits: str) -> str:
        symbols = [bits[at : at + size] for at in range(0, len(bits), size)]
        symbols = ["o" + s[1:] if s[0] == "1" else s for s in symbols]
        return " ".join("".join(symbols))

    lines = [f"-!- 1 has joined. ({words(queue)})", "-!- 0 has joined. ()"]
    lines += ["-!- o has joined. ()"]
    lines += [f"<1> {words(production)}" for production in productions]
    lines += ["-!- o has quit."]
    lines[3] = "<1> u"
    return "\n".join(f"00:00:00 {line}" for line in lines)


def _run(code: str) -> str:
    return tag_system.shown(native_runner(run)(code).count("u"))


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=4, printing=False)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("artppeice", compile_machine)
