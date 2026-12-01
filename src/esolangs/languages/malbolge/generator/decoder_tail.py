"""Marker handoff and final lookup paths for the packed decoder."""

from functools import cache
from typing import NamedTuple

from esolangs.languages.malbolge.descriptor import _PACKED_PREFIX

from .isa import _SOURCE_TRITS, _WORDS, _char_for, _walked_link
from .packed_layout import (
    _BRIDGE_SCRATCH,
    _COLUMN_DISPATCH_CELL,
    _COLUMN_RETURN,
    _COLUMN_TAP_RETURN,
    _FIFTH_GROUP_SCRATCH,
    _FIRST_GROUP_SCRATCH,
    _FIRST_READ_CELL,
    _FOLD_RETURN,
    _GROUP_RETURN,
    _HIGH_ADDRESS_CELL,
    _INPUT_FOLD_CELL,
    _INPUT_MASK_CELL,
    _INPUT_MASK_LANDING,
    _INPUT_MASK_LINK,
    _INPUT_MASK_POINTER,
    _INPUT_RETURN_CELL,
    _INPUT_SCRATCH,
    _LONG_HUB,
    _LONG_SHADOW_RETURN,
    _LOOKUP_OPERAND_OFFSET,
    _LOOKUP_REJOIN_POINTER,
    _LOWER_MASK_RETURN,
    _MARKER_HANDOFF_MIX,
    _MIDDLE_BRIDGE_CELL,
    _MIDDLE_MASK,
    _ONE_HUB,
    _ONES_CELL,
    _PALETTE_LAST_ENTRY,
    _PALETTE_POINTER_CELL,
    _PALETTE_WALK,
    _PAYLOAD_POINTER_CELL,
    _PREFIX_NEIGHBOR,
    _PREFIX_RETURN,
    _PREFIX_SHADOW,
    _READOUT_POINTER_CELL,
    _READOUT_REGISTER,
    _REJOIN_SEED_CELL,
    _RESET_FIRST_LINK,
    _RESET_ONES_CELL,
    _RESIDUE_MASK_CELL,
    _ROTATION_SEED_CELL,
    _SELECTOR_POINTER_CELL,
    _SELECTOR_ROTATION_CELL,
    _SHADOW_ROTATION_CELL,
    _SHADOW_ROTATION_OFFSET,
    _SHORT_HUB,
    _SKIP_SPILL_CELL,
    _SPILL_JOIN_WORDS,
    _STAGED_MASK,
    _SUFFIX_SAVE_CELL,
    _TWOS_CELL,
    _ZERO_CELL,
)
from .route_emitter import _KnownRoute, _RouteEmitter
from .startup_routes import _startup

# The indirect payload and palette writes land beyond the startup prefix.
_PAYLOAD_ADDRESSES = range(_PACKED_PREFIX, _WORDS)


class _Marker(NamedTuple):
    start: int
    code: _KnownRoute
    dispatch: range


@cache
def _marker_handoff() -> _Marker:
    code = _startup().marker_route()
    start = code.destination
    code.return_walked(_ROTATION_SEED_CELL)
    code.jump()
    code.crazy(_MARKER_HANDOFF_MIX)

    def write_long_hub() -> None:
        code.return_walked(_GROUP_RETURN)
        code.jump()
        code.crazy(_LONG_HUB)

    write_long_hub()
    code.jump_cold("i", via=_LONG_HUB + 2)
    code.jump_walked()
    code.jump()
    code.crazy(_LONG_HUB)
    code.jump_cold("i", via=_LONG_HUB + 1)
    code.reset()
    code.jump(_ROTATION_SEED_CELL)
    code.crazy(_MARKER_HANDOFF_MIX)
    write_long_hub()
    code.jump_cold("i", via=_LONG_HUB + 1)
    code.reset()
    code.jump(_ONES_CELL)
    code.jump_cold("o", via=_PREFIX_NEIGHBOR)
    code.jump_walked()
    code.rotate()
    code.jump_hub(_ONE_HUB)
    code.crazy(_ONE_HUB)
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.jump_walked()
    code.jump_walked()
    code.jump()
    code.crazy(_ONE_HUB)
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.jump_hub(_SHORT_HUB)
    code.crazy(_SHORT_HUB)
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.jump_hub(_SHORT_HUB)
    code.crazy(_SHORT_HUB)
    code.jump_cold("i", via=_SHORT_HUB + 1)
    code.jump_walked()
    code.jump()
    code.return_walked(_INPUT_MASK_LANDING)
    code.crazy()
    code.rotate()
    code.short()
    code.return_walked(_ROTATION_SEED_CELL)
    code.jump()
    code.jump_walked()
    code.rotate(_SHADOW_ROTATION_CELL)
    code.jump()
    code.jump_cold("o", via=_LONG_SHADOW_RETURN)
    code.rotate(_SHADOW_ROTATION_CELL)
    # Move each walked glyph into the high trits before its hub mix.
    for _ in range(_SOURCE_TRITS - 2):
        code.long()
        code.reset()
        code.jump(_ROTATION_SEED_CELL)
        code.jump_walked()
        code.rotate(_SHADOW_ROTATION_CELL)
    code.long()
    code.jump_hub(_ONE_HUB)
    code.crazy(_ONE_HUB)
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.jump_walked()
    code.rotate()
    for _ in range(_SOURCE_TRITS - 1):
        code.jump_hub(_ONE_HUB)
        code.jump_cold("*", via=_ONE_HUB + 1)
        code.jump_walked()
        code.rotate()
    code.jump_hub(_SHORT_HUB)
    code.crazy(_SHORT_HUB)
    code.jump_cold("i", via=_SHORT_HUB + 1)
    code.return_walked(_ROTATION_SEED_CELL)
    code.jump()
    code.rotate(_BRIDGE_SCRATCH)
    code.jump_walked()
    code.jump_walked()
    code.jump()
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.jump_walked()
    code.crazy()
    code.return_walked(_ROTATION_SEED_CELL, advance=1)
    code.rotate()
    for _ in range(2):
        code.jump()
        code.jump(_ONE_HUB)
        code.skip(1)
        code.jump_cold("o")
        code.rotate()
    code.return_walked(_ROTATION_SEED_CELL)
    code.rotate()
    code.mix(_READOUT_REGISTER, _MIDDLE_BRIDGE_CELL)
    code.rotate(_BRIDGE_SCRATCH)
    code.mix(_REJOIN_SEED_CELL, _SKIP_SPILL_CELL - 1)
    code.crazy()
    code.rotate(_ZERO_CELL)
    code.crazy()

    # The selected row changes the high marker address, while its
    # return path uses the same relative sequence of operations.
    code.follow(_STAGED_MASK)
    dispatch = start + code.size
    # Follow the marker glyph, then take the one-hub branch for assembly.
    code.follow()
    code.jump_to(_ONE_HUB)
    code.jump(_ONE_HUB)
    code.jump_cold("j")
    code.jump_walked()
    for offset, op in enumerate("jo"):
        code.jump_hub(_SHORT_HUB, second=bool(offset))
        code.jump(_SHORT_HUB)
        code.skip(offset)
        code.jump_cold(op)
    code.return_walked(_walked_link(_FIRST_READ_CELL), advance=1)
    code.jump_walked()
    code.return_walked(_SELECTOR_POINTER_CELL)
    code.jump_hub(_ONE_HUB)
    code.jump_code(_ONE_HUB)
    return _Marker(start, code, range(dispatch, start + code.size))


class _Guard(NamedTuple):
    start: int
    stop: int
    landing: int


def _save_lookup(code: _KnownRoute) -> int:
    """Save the lookup value and return the offset of its guard jump."""
    code.follow()
    code.skip(_LOOKUP_OPERAND_OFFSET)
    code.write_indirect("p", _PAYLOAD_ADDRESSES)
    guard = code.size
    code.jump_to(_COLUMN_TAP_RETURN)
    code.jump_hub(_ONE_HUB, second=True)
    code.jump_cold("*", via=_ONE_HUB + 1)

    return guard


def _through_shadow(code: _RouteEmitter) -> None:
    code.return_walked(_HIGH_ADDRESS_CELL)
    code.follow(_INPUT_SCRATCH)
    code.jump_to(_INPUT_MASK_LANDING)
    code.jump_walked(_INPUT_MASK_CELL)


def _lookup_guard(source: bytearray, incoming: _KnownRoute) -> _Guard:
    start = incoming.destination
    source[start - 1] = _char_for("j", start - 1)
    code = incoming.branch(incoming.pointer)
    code.jump_walked(_COLUMN_RETURN)
    code.jump(_LOOKUP_REJOIN_POINTER)
    code.return_walked(_FIFTH_GROUP_SCRATCH)
    guard_start = start + _save_lookup(code)
    _through_shadow(code)
    code.short()
    code.jump(_FIRST_GROUP_SCRATCH)
    code.jump_walked(_PREFIX_RETURN)
    code.return_walked(_FIFTH_GROUP_SCRATCH)
    guard = _Guard(guard_start, start + code.size, code.pointer)
    code.follow()
    code.skip(_LOOKUP_OPERAND_OFFSET)
    code.jump_code()
    code.write_dispatch(source, start)
    return guard


def _lookup_rejoin(
    source: bytearray, incoming: _KnownRoute
) -> tuple[_Guard, _KnownRoute]:
    start = incoming.destination
    code = incoming.branch(incoming.pointer)
    code.return_walked(_INPUT_FOLD_CELL + 1, advance=1)
    code.rotate()
    code.long()
    code.reset()
    code.jump(_TWOS_CELL)
    code.return_walked(_FIFTH_GROUP_SCRATCH)
    guard_start = start + _save_lookup(code)
    code.jump()
    code.jump_walked(_PREFIX_SHADOW)
    for _ in range(2):
        code.jump_hub(_ONE_HUB)
        code.jump_cold("*", via=_ONE_HUB + 1)
        code.jump()
        code.jump_walked(_PREFIX_RETURN)
    code.return_walked(_FIFTH_GROUP_SCRATCH)
    guard = _Guard(guard_start, start + code.size, code.pointer)
    _save_lookup(code)
    _through_shadow(code)
    code.jump_hub(_SHORT_HUB)
    code.rotate(_SHORT_HUB)
    code.jump_cold("i", via=_SHORT_HUB + 1)
    code.jump(_FIRST_GROUP_SCRATCH)
    code.jump_walked(_PREFIX_SHADOW)
    code.rotate()
    code.long()
    code.reset()
    code.crazy(_SUFFIX_SAVE_CELL)
    code.jump(_SPILL_JOIN_WORDS[0])
    code.return_walked(_INPUT_MASK_POINTER + 1)
    code.short()
    code.crazy(_MIDDLE_MASK)
    code.jump()
    code.jump_cold("i", via=_LONG_HUB + 2)
    code.crazy()
    for _ in range(2):
        code.return_walked(_HIGH_ADDRESS_CELL)
        code.skip(_SHADOW_ROTATION_OFFSET)
        code.rotate()
    code.reset()
    code.rotate(_TWOS_CELL)
    code.return_walked(_HIGH_ADDRESS_CELL)
    code.reset()
    code.crazy()
    code.rotate(_INPUT_RETURN_CELL)
    code.jump_walked(_LOWER_MASK_RETURN)
    code.short()
    code.jump_walked()
    code.crazy()
    code.jump_walked()
    code.short()
    code.jump_walked()
    code.rotate()
    code.jump_walked()
    code.long()
    code.reset()
    code.jump(_READOUT_POINTER_CELL)
    code.rotate(_RESET_ONES_CELL + 1)
    code.return_walked(_LOOKUP_REJOIN_POINTER, advance=1)
    code.jump()
    code.crazy()
    code.jump_walked()
    code.jump()
    code.jump_walked(_PREFIX_NEIGHBOR)
    code.rotate()
    code.return_walked(_HIGH_ADDRESS_CELL)
    code.skip(_SHADOW_ROTATION_OFFSET)
    code.rotate()
    code.reset()
    code.jump(_TWOS_CELL)
    code.jump_walked()
    code.crazy()
    code.crazy(_HIGH_ADDRESS_CELL)
    for _ in range(2):
        code.return_walked(_HIGH_ADDRESS_CELL)
        code.rotate()
    code.reset()
    code.jump()
    code.crazy()
    code.jump_walked()
    code.jump()
    code.jump_walked(_PREFIX_NEIGHBOR)
    code.rotate()
    code.reset()
    code.jump()
    code.crazy()
    code.jump_walked(_BRIDGE_SCRATCH + 1)
    code.jump()
    code.crazy()
    code.jump_code(_SKIP_SPILL_CELL)
    code.write_dispatch(source, start)
    return guard, code


def _palette_return(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start = _PALETTE_LAST_ENTRY
    code = incoming.branch(None)
    code.skip(_PALETTE_WALK)
    code.write_indirect("*", _PAYLOAD_ADDRESSES)
    # The palette glyph selects the early jumps. Follow the one-hub and
    # prefix-return path to assemble their common instruction sequence.
    code.follow()
    code.jump_to(_ONE_HUB)
    for _ in range(3):
        code.follow()
    code.jump_to(_PREFIX_RETURN)
    code.jump_walked()
    code.jump_walked()
    code.jump_walked()
    code.long()
    code.return_walked(_HIGH_ADDRESS_CELL)
    code.return_walked(_HIGH_ADDRESS_CELL, advance=1)
    code.jump()
    code.jump_walked(_PREFIX_NEIGHBOR)
    code.jump_walked(_RESET_FIRST_LINK)
    code.jump_hub(_ONE_HUB, second=True)
    code.jump_cold("*", via=_ONE_HUB + 2)
    code.jump()
    code.jump_walked(_PREFIX_RETURN)
    code.jump_walked(_INPUT_MASK_LINK)
    code.crazy(_SELECTOR_ROTATION_CELL)
    code.jump_hub(_SHORT_HUB)
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.rotate(code.hub_operand(_LONG_HUB))
    code.short()
    code.crazy(_LOOKUP_REJOIN_POINTER)
    code.jump()
    code.jump_hub(_LONG_HUB)
    code.jump_cold("i", via=_LONG_HUB + 2)
    code.rotate()
    code.reset()
    code.jump_walked()
    code.jump()
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.rotate(code.hub_operand(_LONG_HUB))
    code.jump()
    code.jump_cold("i", via=_LONG_HUB + 2)
    code.crazy()
    code.reset()
    code.jump(_READOUT_POINTER_CELL)
    code.rotate(_COLUMN_DISPATCH_CELL)
    code.return_walked(_ROTATION_SEED_CELL - 1)
    code.jump(_READOUT_POINTER_CELL)
    code.crazy()
    code.return_walked(_MIDDLE_MASK, advance=1)
    code.jump_code()
    code.write_dispatch(source, start)
    return code


def _shadow_payload(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start = incoming.destination
    code = incoming.branch(incoming.pointer)
    code.rotate()
    code.jump_walked()
    code.crazy(_MIDDLE_MASK)
    code.return_walked(_ONES_CELL - 1)

    def payload_transform() -> None:
        # Follow the shared navigation after the payload write.
        code.rotate()
        code.follow(_PAYLOAD_POINTER_CELL)
        code.write_indirect("p", _PAYLOAD_ADDRESSES)
        code.skip(2)
        code.jump_to(_ROTATION_SEED_CELL)
        code.jump()
        code.jump_walked(_PREFIX_RETURN)
        code.jump_walked()
        code.jump_walked()
        code.jump()
        code.jump_walked(_PREFIX_RETURN)
        code.jump_hub(_ONE_HUB)
        code.jump_cold("*", via=_ONE_HUB + 1)
        code.return_walked(_RESIDUE_MASK_CELL)
        code.jump()
        code.jump_walked(_PREFIX_RETURN)
        code.jump_walked()
        code.jump_hub(_ONE_HUB)
        code.jump_cold("*", via=_ONE_HUB + 1)
        code.jump()
        code.jump_walked(_PREFIX_RETURN)
        code.jump_hub(_ONE_HUB)
        code.jump_cold("*", via=_ONE_HUB + 2)

    def return_from_palette() -> None:
        code.jump_to(_FOLD_RETURN)
        for repeat in range(3):
            code.jump()
            code.jump_to(_marker_handoff().code.landing(_LONG_HUB), via=_LONG_HUB)
            if repeat < 2:
                code.jump_cold("j")
        code.skip(1)
        code.jump_cold("j")
        code.jump_hub(_LONG_HUB)
        code.jump_cold("i", via=_LONG_HUB + 2)
        code.jump_hub(_ONE_HUB)

    code.rotate(_ONES_CELL)
    payload_transform()
    code.reset()
    code.rotate(_ONES_CELL)
    payload_transform()
    code.crazy()
    code.reset()
    code.rotate(_ONES_CELL)
    code.rotate()
    code.return_walked(_HIGH_ADDRESS_CELL)
    code.return_walked(_RESIDUE_MASK_CELL)
    code.crazy()
    code.reset()
    code.crazy(_PALETTE_POINTER_CELL)
    code.return_walked(_HIGH_ADDRESS_CELL)
    code.reset()
    code.rotate(_ONES_CELL)
    code.jump()
    code.jump_walked()
    code.rotate(_HIGH_ADDRESS_CELL)
    for _ in range(2):
        code.return_walked(_RESIDUE_MASK_CELL)
        code.crazy()
    code.reset()
    code.follow(_PALETTE_POINTER_CELL)
    code.write_indirect("p", _PAYLOAD_ADDRESSES)
    return_from_palette()
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.short()
    code.jump_hub(_ONE_HUB)
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.reset()
    code.follow(_PALETTE_POINTER_CELL)
    code.write_indirect("p", _PAYLOAD_ADDRESSES)
    return_from_palette()
    code.follow(_ONE_HUB)
    code.follow()
    code.skip(1)
    code.jump_to(_PREFIX_RETURN)
    code.jump_walked(_PREFIX_NEIGHBOR)
    code.jump_walked()
    code.short()
    code.jump_walked()
    code.jump()
    code.jump_walked(_PREFIX_RETURN)
    code.short()
    code.rotate(_walked_link(_ONES_CELL - 1))
    code.jump_hub(_SHORT_HUB)
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.crazy(code.hub_operand(_LONG_HUB))
    for _ in range(2):
        code.jump_hub(_SHORT_HUB)
        code.jump_cold("v", via=_SHORT_HUB + 2)
        code.rotate(code.hub_operand(_LONG_HUB))
    code.crazy(_ROTATION_SEED_CELL)
    code.crazy(_ONES_CELL)
    code.follow(_PALETTE_POINTER_CELL)
    code.write_indirect("p", _PAYLOAD_ADDRESSES)
    return_from_palette()
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.short()
    code.jump_hub(_SHORT_HUB)
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.rotate(code.hub_operand(_LONG_HUB))
    code.rotate(_ROTATION_SEED_CELL)
    code.follow(_PALETTE_POINTER_CELL)
    code.jump_code()
    code.write_dispatch(source, start)
    return code


def _write_marker_handoff(source: bytearray) -> None:
    marker = _marker_handoff()
    marker.code.write(source, marker.start, marker.dispatch.stop)
    source[marker.dispatch.stop] = _char_for("j", marker.dispatch.stop)
