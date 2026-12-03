"""Exact workspace for generated expressions and shared definitions."""

from dataclasses import replace
from types import MappingProxyType

from esolangs.languages.algebraic_programming_language._lookup import lookup_size
from esolangs.languages.algebraic_programming_language.interpreter import (
    _advance,
    _Machine,
)
from esolangs.languages.algebraic_programming_language.interpreter._workspace import (
    _frame,
)
from esolangs.runtime._state import WorkspaceVariant
from esolangs.runtime.io import IO


def _payload_bits(value: object) -> int:
    """Count the generated frame's typed snapshot payload."""
    if value is None:
        return 0
    if isinstance(value, int):
        return max(1, value.bit_length()) + (value < 0)
    if isinstance(value, (str, bytes)):
        return 8 * len(value)
    if isinstance(value, WorkspaceVariant):
        return sum(map(_payload_bits, value.values))
    assert isinstance(value, (tuple, frozenset))
    return sum(map(_payload_bits, value))


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price the largest live frame stack across all input bindings."""
    machine = _Machine(program, IO())
    state = machine.state
    # Install shared definitions once and parse the only executed line.
    while state.line < len(machine.lines) - 1:
        state, _output = _advance(state, machine.lines)
        assert not state.frames
    prepared, _output = _advance(state, machine.lines, (0,) * n)
    names = tuple(prepared.globals)
    assert len(names) == n
    maximum = 0
    for row in range(1 << n):
        bits = ((row >> index) & 1 for index in reversed(range(n)))
        globals_ = MappingProxyType(dict(zip(names, bits, strict=True)))
        state = replace(prepared, globals=globals_)
        while state.frames:
            maximum = max(
                maximum, sum(_payload_bits(_frame(frame)) for frame in state.frames)
            )
            state, _output = _advance(state, machine.lines)
    # Each global has a one-character name and a one-bit value.
    return {"P": maximum, "D": len(machine.lines)}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the exhaustive small maximum or the fixed-length lookup."""
    finite = (21, 29, 44, 80)
    return {"F": finite[n - 1] if n <= len(finite) else lookup_size(n)}
