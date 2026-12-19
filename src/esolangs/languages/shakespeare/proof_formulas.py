"""Exact workspace terms for Shakespeare plays from n=10, and raced pack routes."""

from __future__ import annotations

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.shakespeare.generator import (
    _HEAD,
    _naf,
    _pack,
    _pack_runs,
    _program,
    _windowed_pack,
    _windowed_pow_pack,
    shakespeare,
)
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


def route_sizes(table: str) -> dict[str, int]:
    """Return the play's length with the width-4 pack in place of the chosen pack.

    The generator ships the shortest pack, so this is never below the play.  A
    table it does not pack (constant, parity, fewer than 256 kept rows) gives
    the play itself.
    """
    n = len(table).bit_length() - 1
    shipped = len(shakespeare(table))
    essential = essential_inputs(table, n)
    kept = read_at(table, essential, n) if essential else ""
    if not essential or len(kept) < 256 or parity_bias(kept) is not None:
        return {"width 4": shipped}
    invert = 2 * kept.count("1") > len(kept)
    stored = "".join("1" if c == ("0" if invert else "1") else "0" for c in kept)
    value = int(stored[::-1], 2)
    packs = [len(_HEAD) + len(_pack(_naf(value)))]
    if (runs := _pack_runs(stored)) is not None:
        packs.append(len(_HEAD) + len(runs))
    packs += [sum(map(len, _windowed_pack(value, width))) for width in (3, 4)]
    if len(stored) >= 1024:
        packs += [
            len(built[0]) + len(built[1])
            for width in (5, 6, 7, 8)
            if (built := _windowed_pow_pack(value, width)) is not None
        ]
    play = len(_program(kept, n, essential, invert=invert))
    return {"width 4": play - min(packs) + sum(map(len, _windowed_pack(value, 4)))}
