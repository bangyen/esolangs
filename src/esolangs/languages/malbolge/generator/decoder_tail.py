"""Marker handoff and final lookup paths for the packed decoder."""

from functools import cache
from typing import NamedTuple

from .isa import _char_for
from .packed_layout import (
    _COLUMN_DISPATCH_CELL,
    _LONG_HUB,
    _LOOKUP_REJOIN_CELL,
    _MARKER_HANDOFF,
    _MARKER_SEED_CELL,
    _ONE_HUB,
    _ONES_CELL,
    _PREFIX_NEIGHBOR,
    _PREFIX_RETURN,
    _PREFIX_SHADOW,
    _READOUT_REGISTER,
    _ROTATION_SEED_CELL,
    _SELECTOR_ROTATION_CELL,
    _SHORT_HUB,
    _SPILL_FOLDS,
    _STAGED_MASK,
    _TWOS_CELL,
    _WALKED_TWOS_CELL,
    _ZERO_CELL,
)
from .route_emitter import _RouteEmitter
from .startup_routes import _startup


@cache
def _marker_handoff() -> bytes:
    startup = _startup()
    code = startup.route(_MARKER_SEED_CELL + 1)

    def jump_primed(via: int | None = None) -> None:
        operand = code.pointer if via is None else via
        code.jump_to(startup.marker_operands[operand], via=via)

    code.return_walked(_ROTATION_SEED_CELL)
    jump_primed()
    code.crazy(173)

    def write_long_hub() -> None:
        code.jump_walked(175)
        jump_primed()
        code.crazy(_LONG_HUB)

    write_long_hub()
    code.jump_cold("i", via=_LONG_HUB + 2)
    code.jump_walked()
    jump_primed()
    code.crazy(_LONG_HUB)
    code.jump_cold("i", via=_LONG_HUB + 1)
    code.reset()
    jump_primed(_ROTATION_SEED_CELL)
    code.crazy(173)
    write_long_hub()
    code.jump_cold("i", via=_LONG_HUB + 1)
    code.reset()
    jump_primed(_ONES_CELL)
    code.jump_cold("o", via=_PREFIX_NEIGHBOR)
    code.jump_walked()
    code.rotate()
    code.jump_hub(_ONE_HUB)
    code.crazy(_ONE_HUB)
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.jump_walked()
    code.jump_walked()
    jump_primed()
    code.crazy(_ONE_HUB)
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.jump_hub(_SHORT_HUB)
    code.crazy(_SHORT_HUB)
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.jump_hub(_SHORT_HUB)
    code.crazy(_SHORT_HUB)
    code.jump_cold("i", via=_SHORT_HUB + 1)
    code.jump_walked()
    jump_primed()
    code.jump_walked(4)
    code.crazy()
    code.rotate()
    code.short()
    code.return_walked(_ROTATION_SEED_CELL)
    jump_primed()
    code.jump_walked()
    code.rotate(101)
    jump_primed()
    code.jump_cold("o", via=_LONG_HUB + 4)
    code.rotate(101)
    for _ in range(3):
        code.long()
        code.reset()
        jump_primed(_ROTATION_SEED_CELL)
        code.jump_walked()
        code.rotate(101)
    code.long()
    code.jump_hub(_ONE_HUB)
    code.crazy(_ONE_HUB)
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.jump_walked()
    code.rotate()
    for _ in range(4):
        code.jump_hub(_ONE_HUB)
        code.jump_cold("*", via=_ONE_HUB + 1)
        code.jump_walked()
        code.rotate()
    code.jump_hub(_SHORT_HUB)
    code.crazy(_SHORT_HUB)
    code.jump_cold("i", via=_SHORT_HUB + 1)
    code.return_walked(_ROTATION_SEED_CELL)
    jump_primed()
    code.rotate(182)
    code.jump_walked()
    code.jump_walked()
    jump_primed()
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.jump_walked()
    code.crazy()
    code.return_walked(_ROTATION_SEED_CELL, advance=1)
    code.rotate()
    for _ in range(2):
        jump_primed()
        code.jump_to(_SPILL_FOLDS[1], via=_ONE_HUB)
        code.jump_cold("o", via=_SPILL_FOLDS[1] + 1)
        code.rotate()
    code.return_walked(_ROTATION_SEED_CELL)
    code.rotate()
    code.mix(_READOUT_REGISTER, 180)
    code.rotate(182)
    code.mix(185, 196)
    code.crazy()
    code.mix(_ZERO_CELL, 199)

    # The selected row changes the high marker address, while its
    # return path uses the same relative sequence of operations.
    code.follow(_STAGED_MASK)
    code.jump_to(107)
    code.jump_to(_ONE_HUB)
    code.jump_to(_SPILL_FOLDS[1], via=_ONE_HUB)
    code.jump_cold("j")
    code.jump_walked()
    for offset, op in enumerate("jo"):
        code.jump_to(_SHORT_HUB, via=44)
        code.jump_to(_SPILL_FOLDS[0], via=_SHORT_HUB)
        code.jump_cold(op, via=_SPILL_FOLDS[0] + offset)
    code.return_walked(108, advance=1)
    code.jump_walked()
    code.return_walked(_WALKED_TWOS_CELL + 1)
    code.jump_hub(_ONE_HUB)
    code.jump_code(_ONE_HUB)
    return code.encoded(_MARKER_HANDOFF)


def _spill_branch() -> int:
    return _MARKER_HANDOFF + len(_marker_handoff()) - 1


class _Guard(NamedTuple):
    start: int
    stop: int
    landing: int


_LOOKUP_OPERAND_OFFSET = 8


def _save_lookup(code: _RouteEmitter) -> int:
    """Save the lookup value and return the offset of its guard jump."""
    code.follow()
    code.skip(_LOOKUP_OPERAND_OFFSET)
    code.crazy()
    guard = code.size
    code.jump_to(121)
    code.jump_hub(_ONE_HUB, second=True)
    code.jump_cold("*", via=_ONE_HUB + 1)

    return guard


def _through_shadow(code: _RouteEmitter) -> None:
    code.jump_walked(41)
    code.follow(37)
    code.jump_to(82)
    code.jump_walked(83)


def _lookup_guard(source: bytearray) -> _Guard:
    start, pointer, end = 5565, _READOUT_REGISTER + 1, 5627
    code = _startup().route(pointer)
    code.jump_walked(159)
    code.jump_to(_LOOKUP_REJOIN_CELL, via=51)
    code.jump_walked(189)
    guard_start = start + _save_lookup(code)
    _through_shadow(code)
    code.short()
    code.jump_to(_PREFIX_RETURN, via=46)
    code.jump_walked(_PREFIX_RETURN)
    code.jump_walked(95)
    guard = _Guard(guard_start, start + code.size, code.pointer)
    code.follow()
    code.skip(_LOOKUP_OPERAND_OFFSET)
    code.jump_code()
    code.write(source, start, end)
    return guard


def _lookup_rejoin(source: bytearray, start: int) -> _Guard:
    pointer, end = _LOOKUP_REJOIN_CELL + 1, 5947
    code = _startup().route(pointer)
    code.return_walked(61, advance=1)
    code.rotate()
    code.long()
    code.reset()
    code.jump_to(0, via=_TWOS_CELL)
    code.jump_walked(1)
    guard_start = start + _save_lookup(code)
    code.jump_to(_PREFIX_RETURN)
    code.jump_walked(_PREFIX_SHADOW)
    for _ in range(2):
        code.jump_hub(_ONE_HUB)
        code.jump_cold("*", via=_ONE_HUB + 1)
        code.jump_to(_PREFIX_RETURN)
        code.jump_walked(_PREFIX_RETURN)
    code.jump_walked(95)
    guard = _Guard(guard_start, start + code.size, code.pointer)
    _save_lookup(code)
    _through_shadow(code)
    code.jump_hub(_SHORT_HUB)
    code.rotate(_SHORT_HUB)
    code.jump_cold("i", via=_SHORT_HUB + 1)
    code.jump_to(_PREFIX_RETURN, via=46)
    code.jump_walked(_PREFIX_SHADOW)
    code.rotate()
    code.long()
    code.reset()
    code.crazy(146)
    code.jump_to(1, via=150)
    code.jump_walked(2)
    code.short()
    code.crazy(48)
    code.jump_to(_LONG_HUB)
    code.jump_cold("i", via=_LONG_HUB + 2)
    code.crazy()
    for _ in range(2):
        code.jump_walked(41)
        code.rotate(38)
    code.reset()
    code.rotate(_TWOS_CELL)
    code.jump_walked(135)
    code.reset()
    code.crazy()
    code.rotate(140)
    code.jump_walked(144)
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
    code.jump_to(_READOUT_REGISTER, via=134)
    code.rotate(171)
    code.return_walked(51, advance=1)
    code.jump_to(_LOOKUP_REJOIN_CELL)
    code.crazy()
    code.jump_walked()
    code.jump_to(_PREFIX_RETURN)
    code.jump_walked(_PREFIX_NEIGHBOR)
    code.rotate()
    code.jump_walked(41)
    code.rotate(38)
    code.reset()
    code.jump_to(0, via=_TWOS_CELL)
    code.jump_walked()
    code.crazy()
    code.crazy(36)
    for _ in range(2):
        code.jump_walked(41)
        code.rotate()
    code.reset()
    code.jump_to(180)
    code.crazy()
    code.jump_walked()
    code.jump_to(_PREFIX_RETURN)
    code.jump_walked(_PREFIX_NEIGHBOR)
    code.rotate()
    code.reset()
    code.jump_to(180)
    code.crazy()
    code.jump_walked(183)
    code.jump_to(_LOOKUP_REJOIN_CELL)
    code.crazy()
    code.jump_code(197)
    code.write(source, start, end)
    return guard


def _palette_return(source: bytearray) -> None:
    start, end = 6042, 6176
    code = _startup().route(None)
    code.skip(6)
    code.rotate()
    code.jump_to(74)
    code.jump_to(_ONE_HUB)
    code.jump_to(_SPILL_FOLDS[1], via=_ONE_HUB)
    code.jump_to(85)
    code.jump_walked()
    code.jump_to(_PREFIX_RETURN)
    code.jump_walked(_PREFIX_RETURN)
    code.jump_walked()
    code.jump_walked()
    code.long()
    code.jump_walked(41)
    code.return_walked(36, advance=1)
    code.jump_to(_PREFIX_RETURN)
    code.jump_walked(_PREFIX_NEIGHBOR)
    code.jump_walked(39)
    code.jump_hub(_ONE_HUB, second=True)
    code.jump_cold("*", via=_ONE_HUB + 2)
    code.jump_to(_PREFIX_RETURN)
    code.jump_walked(_PREFIX_RETURN)
    code.jump_walked(98)
    code.crazy(_SELECTOR_ROTATION_CELL)
    code.jump_hub(_SHORT_HUB)
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.rotate(122)
    code.short()
    code.crazy(51)
    code.jump_to(43)
    code.jump_hub(_LONG_HUB)
    code.jump_cold("i", via=_LONG_HUB + 2)
    code.rotate()
    code.reset()
    code.jump_walked()
    code.jump_to(_SHORT_HUB)
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.rotate(122)
    code.jump_to(_LONG_HUB)
    code.jump_cold("i", via=_LONG_HUB + 2)
    code.crazy()
    code.reset()
    code.jump_to(_READOUT_REGISTER, via=134)
    code.rotate(_COLUMN_DISPATCH_CELL)
    code.jump_walked(166)
    code.jump_to(_READOUT_REGISTER, via=134)
    code.crazy()
    code.return_walked(48, advance=1)
    code.jump_code()
    code.write(source, start, end)


def _shadow_payload(source: bytearray) -> None:
    start, pointer, end = 6185, _READOUT_REGISTER + 1, 6560
    code = _startup().route(pointer)
    code.rotate()
    code.jump_walked()
    code.crazy(48)
    code.return_walked(_ONES_CELL - 1)

    def payload_transform() -> None:
        # Follow the shared navigation after the payload write.
        code.rotate()
        code.follow(153)
        code.crazy()
        code.skip(2)
        code.jump_to(_ROTATION_SEED_CELL)
        code.jump_to(_PREFIX_RETURN)
        code.jump_walked(_PREFIX_RETURN)
        code.jump_walked()
        code.jump_walked()
        code.jump_to(_PREFIX_RETURN)
        code.jump_walked(_PREFIX_RETURN)
        code.jump_hub(_ONE_HUB)
        code.jump_cold("*", via=_ONE_HUB + 1)
        code.jump_walked(38)
        code.jump_to(_PREFIX_RETURN)
        code.jump_walked(_PREFIX_RETURN)
        code.jump_walked()
        code.jump_hub(_ONE_HUB)
        code.jump_cold("*", via=_ONE_HUB + 1)
        code.jump_to(_PREFIX_RETURN)
        code.jump_walked(_PREFIX_RETURN)
        code.jump_hub(_ONE_HUB)
        code.jump_cold("*", via=_ONE_HUB + 2)

    def return_from_palette() -> None:
        code.jump_to(49)
        for repeat in range(3):
            code.jump_to(_LONG_HUB)
            code.jump_to(_SPILL_FOLDS[2], via=_LONG_HUB)
            if repeat < 2:
                code.jump_cold("j")
        code.jump_cold("j", via=_SPILL_FOLDS[2] + 1)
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
    code.jump_walked(135)
    code.jump_walked(38)
    code.crazy()
    code.reset()
    code.crazy(131)
    code.jump_walked(135)
    code.reset()
    code.rotate(_ONES_CELL)
    code.jump_to(0)
    code.jump_walked()
    code.rotate(36)
    for _ in range(2):
        code.jump_walked(38)
        code.crazy()
    code.reset()
    code.follow(131)
    code.crazy()
    return_from_palette()
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.short()
    code.jump_hub(_ONE_HUB)
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.reset()
    code.follow(131)
    code.crazy()
    return_from_palette()
    code.jump_to(_SPILL_FOLDS[1], via=_ONE_HUB)
    code.jump_to(85)
    code.jump_to(_PREFIX_RETURN, via=86)
    code.jump_walked(_PREFIX_NEIGHBOR)
    code.jump_walked()
    code.short()
    code.jump_walked()
    code.jump_to(_PREFIX_RETURN)
    code.jump_walked(_PREFIX_RETURN)
    code.short()
    code.rotate(52)
    code.jump_hub(_SHORT_HUB)
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.crazy(122)
    for _ in range(2):
        code.jump_hub(_SHORT_HUB)
        code.jump_cold("v", via=_SHORT_HUB + 2)
        code.rotate(122)
    code.crazy(_ROTATION_SEED_CELL)
    code.crazy(_ONES_CELL)
    code.follow(131)
    code.crazy()
    return_from_palette()
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.short()
    code.jump_hub(_SHORT_HUB)
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.rotate(122)
    code.rotate(_ROTATION_SEED_CELL)
    code.follow(131)
    code.jump_code()
    code.write(source, start, end)


def _write_decoder_tail(source: bytearray, rejoin: int) -> tuple[_Guard, ...]:
    """Emit the marker handoff and the low lookup return paths."""
    stop = _spill_branch() + 1
    source[_MARKER_HANDOFF:stop] = _marker_handoff()
    source[stop] = _char_for("j", stop)
    guards = (_lookup_guard(source), _lookup_rejoin(source, rejoin))
    _palette_return(source)
    _shadow_payload(source)
    return guards
