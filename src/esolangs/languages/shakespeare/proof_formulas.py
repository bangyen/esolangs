"""Exact workspace terms for Shakespeare plays from n=10."""

from __future__ import annotations

from esolangs.languages.shakespeare.interpreter import (
    _eval,
    _listener,
    _prepare_source,
    _stage,
    _State,
)


def execution_terms(_n: int, program: str) -> dict[str, int]:
    """Return executed command count ``C`` for a straight-line Shakespeare play."""
    _, ops = _prepare_source(program)
    return {"C": len(ops)}


def workspace_terms(_n: int, program: str) -> dict[str, int]:
    """Return command count ``C`` and constant cast+stage bit overhead ``W``."""
    size, ops = _prepare_source(program)
    state = _State(0, (0,) * size, (None,) * size, (), flag=False)
    cast: dict[int, int] = {}
    for op in ops:
        if op.speaker < 0:
            state = _stage(state, op)
        elif op.kind == "set":
            target = _listener(state, op.speaker)
            if target >= 3:
                value = _eval(op.a, state, op.speaker)
                cast[target] = value
                values = list(state.values)
                values[target] = value
                state = _State(0, tuple(values), state.stacks, state.stage, flag=False)
    cast_bits = sum(v.bit_length() + (1 if v < 0 else 0) for v in cast.values())
    # Juliet's 1-bit answer + stage ({0, size-1}: 1 + bl(size-1) bits) + cast constants.
    return {"C": len(ops), "W": 2 + (size - 1).bit_length() + cast_bits}
