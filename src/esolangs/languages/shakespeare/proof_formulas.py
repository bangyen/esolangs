"""Cost terms of Shakespeare plays: commands, loop passes and held bits."""

from __future__ import annotations

from esolangs.languages.shakespeare.interpreter import _eval, _Machine
from esolangs.runtime.io import ScriptedIO


def _opening(program: str) -> tuple[_Machine, list[int]]:
    """Return a machine at its first read, and the words its stack then holds."""
    machine = _Machine(program, ScriptedIO(""))
    while machine.ops[machine.ip].kind != "num_in":
        machine.step()
    held: list[int] = []
    stack = next((s for s in machine.state.stacks if s is not None), None)
    while stack is not None:
        value, stack = stack
        held.append(value)
    return machine, held


def _rows_a_word(machine: _Machine) -> int:
    """Return what a pass of the pop loop takes off the counter."""
    return next(
        _eval(op.a[3], machine.state, op.speaker)
        for op in machine.ops
        if op.kind == "set" and op.a[:3] == ("bin", "sub", ("you",))
    )


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Return written commands ``C`` and the passes ``P`` after each loop's first.

    Every loop is four commands.  The row heading the bottom word pops all the
    words, then halves ``k - 1`` times.
    """
    machine, held = _opening(program)
    written = len(machine.ops)
    if not held:
        return {"C": written, "P": 0}
    # A read loop of r inputs holds one read and passes r times; the rest are plain.
    reads = n - sum(op.kind == "num_in" for op in machine.ops)
    return {"C": written, "P": reads + len(held) - 1 + _rows_a_word(machine) - 1}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Return bits held: ``H`` on the stack and ``W`` in the cast and the rest.

    The two actors peak at ``2 ** (n + 1) - 1``, a word or one named value; in
    a play of one number the divisor alone reaches ``2 ** (2 ** n - 1)``.
    """
    machine, held = _opening(program)
    size = len(machine.state.values)
    named = sum(max(1, value.bit_length()) for value in machine.state.values[2:])
    stage = 2 * size.bit_length()
    rest = len(machine.ops).bit_length() + 1 + stage + (2 * n).bit_length()
    if not held:
        return {"H": 0, "W": (1 << n) + 1 + named + rest}
    actor = max(n + 1, _rows_a_word(machine) + 1)
    words = sum(max(1, word.bit_length()) for word in held)
    return {"H": words, "W": 2 * actor + named + rest}
