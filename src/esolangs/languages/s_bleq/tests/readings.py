"""Readings the S*bleq page leaves open, for tests that run every program under each.

The page says only "-3 outputs value of another address" and "-2 returns
next byte of user input", and names no stop of its own.  ``shipped`` is the
interpreter: a ``-3`` instruction only prints, a store to ``-2`` is dropped,
and a run ends on a negative jump target or off the end of memory.
``print_jumps`` has a ``-3`` instruction print and then jump to the target
``c`` holds, taken or not; ``print_subtracts`` has it subtract with ``-3``
read as 0, the store dropped, the branch taken as in a normal instruction
(the audit's flip).  ``input_store_raises`` refuses a store to ``-2``.
``end_runs_on`` has memory go on as zeros past the program, so running off
the end is no stop: only the negative jump the Subleq page names stops a run.
"""

from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
from unittest.mock import patch

from esolangs.exceptions import HaltError
from esolangs.languages.s_bleq import interpreter

READINGS = (
    "shipped",
    "print_jumps",
    "print_subtracts",
    "input_store_raises",
    "end_runs_on",
)

_advance = interpreter._advance


def _printing(
    branch: Callable[[list[int], int, int, int | None], bool],
) -> Callable[..., tuple[tuple[int, bool], tuple]]:
    """An ``_advance`` whose ``-3`` instructions branch as ``branch`` says."""

    def advance(state, mem, store, byte=None, *, indirect=False):
        ip, _ = state
        a, b = interpreter._operands(mem, ip, indirect=indirect)
        if a != -3 and b != -3:
            return _advance(state, mem, store, byte, indirect=indirect)
        c = mem[ip + 2]
        if not branch(mem, ip, a if b == -3 else b, byte):
            return (ip + 3, False), ()
        target = mem[c] if c < len(mem) else 0
        return ((ip, True) if target < 0 else (target, False)), ()

    return advance


def _subtracts(mem: list[int], ip: int, other: int, byte: int | None) -> bool:
    return -interpreter._read(mem, ip, other, byte) <= 0


def _refuse_input_store(state, mem, store, byte=None, *, indirect=False):
    a, b = interpreter._operands(mem, state[0], indirect=indirect)
    if -2 in {"a": (a,), "b": (b,), "ab": (a, b)}[store]:
        raise HaltError("a store to -2")
    return _advance(state, mem, store, byte, indirect=indirect)


def _halted_on_a_jump(machine: interpreter._Machine) -> bool:
    if not machine._halted and not 0 <= machine.ip < len(machine.mem) - 2:
        raise HaltError(f"ran off the end of memory at {machine.ip}")
    return machine._halted


@contextmanager
def reading(name: str) -> Iterator[None]:
    """Run the interpreter under ``name`` while the block lasts."""
    replaced = {
        "shipped": {},
        "print_jumps": {"_advance": _printing(lambda *_: True)},
        "print_subtracts": {"_advance": _printing(_subtracts)},
        "input_store_raises": {"_advance": _refuse_input_store},
        "end_runs_on": {},
    }[name]
    with ExitStack() as stack:
        for attribute, value in replaced.items():
            stack.enter_context(patch.object(interpreter, attribute, value))
        if name == "end_runs_on":
            stack.enter_context(
                patch.object(
                    interpreter._Machine, "halted", property(_halted_on_a_jump)
                )
            )
        yield
