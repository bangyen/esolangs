"""Derive the packed decoder's native lookup glyph domains."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from esolangs.languages.malbolge.descriptor import _PACKED_COMMAND_BOUND, MAX_INPUTS
from esolangs.languages.malbolge.generator.isa import (
    _ACTIVE,
    _SOURCE_BYTES,
    _WORDS,
    _char_for,
)
from esolangs.languages.malbolge.interpreter import _XLAT2, _Machine, _op
from esolangs.runtime.io import ScriptedIO

from .lookup_layout import (
    _GUARD_OPERANDS,
    _LOOKUP,
    _LOOKUP_CENTER_LANE,
    _LOOKUP_STRIDE,
)
from .packed_layout import (
    _LONG_HUB,
    _ONE_HUB,
    _SHORT_HUB,
    _lookup_glyph,
)

if TYPE_CHECKING:
    from .decoder_tail import _Guard
    from .packed import _Decoder

_HUBS = ((_SHORT_HUB, _LONG_HUB), (_ONE_HUB,))


def _rejoins(
    machine: _Machine,
    guard: _Guard,
    raw: int,
    operands: Mapping[int, tuple[int, ...]],
    mutable_reads: set[int],
) -> bool:
    """Propagate the guard's allowed data pointers until its return."""
    memory = machine.memory
    pointers = {raw + 1}
    for pc in range(guard.start + 1, guard.stop):
        op = _op(memory[pc], pc)
        if op == "o":
            pointers = {(pointer + 1) % _WORDS for pointer in pointers}
            continue
        assert op == "j"
        if pointers & mutable_reads:
            return False
        following = set()
        for pointer in pointers:
            values = operands.get(pointer, ())
            if len(values) <= 1:
                values = ()
            for raw_value in (*values, memory[pointer]):
                value = raw_value
                if guard.start <= pointer < pc and value in _SOURCE_BYTES:
                    value = ord(_XLAT2[value - _SOURCE_BYTES.start])
                following.add((value + 1) % _WORDS)
        pointers = following
    return pointers == {guard.landing}


def _glyph_domains(
    decoder: _Decoder, source_ops: Mapping[int, str]
) -> dict[int, dict[int, int]]:
    """Pick the legal native glyph for each available binary label."""
    hubs = decoder.hubs
    output_hubs = set(_HUBS[0] + _HUBS[1])
    # Both output lanes are synthesized over the decoder's no-op prefix seed.
    lookup_operands = {
        address
        for address in _LOOKUP
        if address % _LOOKUP_STRIDE != _LOOKUP_CENTER_LANE
        or hubs[decoder.source[address]] in output_hubs
    }
    mutable_reads = lookup_operands | {decoder.markers[col] for col in decoder.columns}
    operands = {
        address: tuple(
            _lookup_glyph(address, _char_for(op, address))
            for op in source_ops.get(address, _ACTIVE)
        )
        for address, used in enumerate(decoder.occupied)
        if used
    }
    machine = _Machine(decoder.source.decode("ascii"), ScriptedIO("0" * MAX_INPUTS))
    remaining = {guard.start: guard for guard in decoder.guards}
    palette = set(_SOURCE_BYTES)
    for _ in range(_PACKED_COMMAND_BOUND):
        _, pc, _, halted = machine.state
        if halted:
            break
        if (guard := remaining.pop(pc, None)) is not None:
            palette = {
                raw
                for raw in palette
                if _rejoins(machine, guard, raw, operands, mutable_reads)
            }
            if not remaining:
                break
        machine.step()
    assert not remaining
    result: dict[int, dict[int, int]] = {}
    for address in _LOOKUP:
        options: dict[int, int] = {}
        result[address] = options
        if address not in lookup_operands:
            continue
        glyphs = sorted(
            raw
            for op in _ACTIVE
            if (raw := _char_for(op, address)) in palette
            or address not in _GUARD_OPERANDS
        )
        for bit, preferred in enumerate(_HUBS):
            for hub in preferred:
                if (
                    glyph := next((raw for raw in glyphs if hubs[raw] == hub), None)
                ) is not None:
                    options[bit] = glyph
                    break
        assert options
    return result
