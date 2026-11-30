"""Arithmetic and low pointer routes for the three packed spill axes."""

from __future__ import annotations

from .decoder_tail import _marker_handoff
from .packed_layout import (
    _HIGH_ADDRESS_CELL,
    _LONG_HUB,
    _MARKER_SEED_CELL,
    _MIDDLE_BRIDGE_CELL,
    _MIDDLE_EXIT_CELL,
    _ONE_HUB,
    _ONES_CELL,
    _PALETTE_POINTER_CELL,
    _PREFIX_NEIGHBOR,
    _PREFIX_RETURN,
    _READOUT_POINTER_CELL,
    _ROTATION_SEED_CELL,
    _SELECTOR_ROTATION_CELL,
    _SHORT_HUB,
    _SPILL_SELECTOR,
    _SPILL_WORD,
    _TWOS_CELL,
    _ZERO_CELL,
)
from .route_emitter import _KnownRoute, _RouteEmitter


def _lower_return(code: _RouteEmitter, target: int) -> None:
    pointer = code.pointer
    if pointer <= target:
        return
    if pointer >= 202:
        code.jump_walked(208)
    elif pointer >= 199:
        code.jump_walked(200)
        code.return_walked(_ROTATION_SEED_CELL)
    elif pointer == 168:
        code.return_walked(48)
        code.jump_walked()
    elif pointer >= 148:
        code.jump_walked(151)
        code.return_walked(_ROTATION_SEED_CELL)
    else:
        assert pointer == 144
        code.jump_walked(144)
        code.jump_walked(72)


def _mid_return(code: _RouteEmitter, target: int) -> None:
    pointer = code.pointer
    if pointer == 49:
        code.return_walked(_ONES_CELL - 1)
    elif pointer <= target:
        return
    elif pointer >= 199:
        if target == 48:
            code.jump_walked(200)
        else:
            code.jump_walked(208)
    elif pointer == 168:
        code.jump_walked(168)
        code.return_walked(_ONES_CELL - 1)
    elif pointer >= 150:
        code.jump_walked(151)
        code.return_walked(_ONES_CELL - 1)
    elif target == 48:
        code.jump_walked(_PALETTE_POINTER_CELL)
        code.jump_walked(106)
    else:
        assert target == 126
        code.return_walked(_HIGH_ADDRESS_CELL)
        code.jump_walked(39)
        code.jump_walked(72)


def _upper_return(code: _RouteEmitter, target: int) -> None:
    pointer = code.pointer
    if pointer <= target:
        return
    if pointer >= 199:
        code.jump_walked(200)
        code.return_walked(_ROTATION_SEED_CELL)
    elif pointer == 168:
        code.return_walked(48)
        code.jump_walked()
    elif pointer >= 148:
        code.jump_walked(151)
        code.return_walked(_ROTATION_SEED_CELL)
    elif pointer >= 137:
        code.return_walked(_ROTATION_SEED_CELL)
    else:
        code.jump_walked(_PALETTE_POINTER_CELL)
        code.jump_walked(106)
        code.return_walked(_ROTATION_SEED_CELL)


def _lower_fold(source: bytearray) -> _KnownRoute:
    marker = _marker_handoff().code
    start, pointer, end = marker.landing(_ONE_HUB), _ONE_HUB + 1, 12263
    code = marker.branch(pointer)
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.reset()
    code.walk(201)
    code.return_to = _lower_return
    mask, word = 143, _SPILL_WORD
    ones, twos, zero = _ONES_CELL, _TWOS_CELL, _ZERO_CELL
    code.mix(201, 147)
    code.mix(twos, mask)
    code.rotate(mask)
    code.mix(zero, mask)
    code.mix(twos, mask)
    code.crazy(word)
    code.mix(twos, word)
    code.mix(ones, mask)
    code.crazy(word)
    code.mix(twos, word)
    code.dispatch()
    code.write(source, start, end)
    return code


def _middle_fold(source: bytearray) -> _KnownRoute:
    marker = _marker_handoff().code
    start, pointer, end = marker.landing(_SHORT_HUB), _SHORT_HUB + 1, 25431
    code = marker.branch(pointer)
    code.jump_cold("i", via=_SHORT_HUB + 1)
    code.return_walked(_ROTATION_SEED_CELL)
    code.walk(202)
    code.return_to = _mid_return
    mask, word, seed = 48, _SPILL_WORD, _ROTATION_SEED_CELL
    ones, twos, zero = _ONES_CELL, _TWOS_CELL, _ZERO_CELL
    code.mix(202, 147)
    code.mix(zero, mask)
    code.mix(twos, mask)
    code.crazy(word)
    code.mix(twos, word)
    code.mix(ones, mask)
    code.crazy(word)
    code.mix(zero, seed)
    code.mix(twos, seed)
    code.mix(ones, seed)
    code.crazy(word)
    code.dispatch()
    code.write(source, start, end)
    return code


def _upper_fold(source: bytearray) -> _KnownRoute:
    marker = _marker_handoff().code
    start, pointer, end = marker.landing(_LONG_HUB), _LONG_HUB + 1, 32026
    code = marker.branch(pointer)
    code.jump_cold("i", via=_LONG_HUB + 1)
    code.reset()
    code.return_to = _upper_return
    seed = _ROTATION_SEED_CELL
    ones, twos, zero = _ONES_CELL, _TWOS_CELL, _ZERO_CELL
    mask, word = _MARKER_SEED_CELL, _SPILL_WORD

    code.rotate(133)
    code.crazy(147)
    for operand in (twos, zero, twos, ones):
        code.mix(operand, mask)
    code.crazy(word)
    code.mix(zero, mask)
    code.crazy(word)
    code.mix(twos, word)
    for _ in range(2):
        code.mix(twos, mask)
    code.crazy(word)
    code.mix(zero, seed)
    code.rotate(seed)
    code.mix(twos, seed)
    code.mix(ones, seed)
    for _ in range(4):
        code.rotate(seed)
    code.crazy(word)
    code.mix(ones, seed)
    code.crazy(word)
    code.dispatch()
    code.write(source, start, end)
    return code


def _lower_entry(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start, end = incoming.destination, 11776
    code = incoming.branch(incoming.pointer)
    code.short()
    code.jump_walked()
    code.jump_walked(113)
    code.rotate_selector(5)
    code.long()
    code.reset()
    code.rotate(142)
    code.rotate(184)
    code.jump_code(_MIDDLE_EXIT_CELL)
    code.write(source, start, end)
    return code


def _middle_entry(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    # Three NOPs precede the selector jump through the prepared operand.
    operand = incoming.pointer + (_SPILL_SELECTOR - _PREFIX_RETURN)
    start, end = incoming.landing(operand), 24907
    code = incoming.branch(operand + 1)
    code.crazy()
    code.short()
    code.jump_walked()
    code.jump()
    code.jump_walked(2)
    code.crazy(66)
    code.short()
    code.crazy(46)
    code.short()
    code.crazy(46)
    code.crazy(48)
    code.short()
    code.crazy(48)
    code.short(second=True)
    code.return_to_readout()
    code.rotate(170)
    code.jump_code(_MIDDLE_BRIDGE_CELL)
    code.write(source, start, end)
    return code


def _middle_exit(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start, end = incoming.destination, 25514
    code = incoming.branch(incoming.pointer)
    code.walk(189)
    code.jump_walked()
    code.crazy(_SELECTOR_ROTATION_CELL)
    code.rotate_selector(3)
    code.long()
    code.rotate(40)
    code.jump_walked()
    code.rotate(37)
    code.reset()
    code.jump_walked()
    code.jump(105)
    code.jump_walked(_PREFIX_RETURN)
    code.jump_walked()
    code.jump_walked()
    code.crazy()
    code.long()
    code.reset()
    code.jump(_TWOS_CELL)
    code.jump_walked(1)
    code.crazy()
    code.jump_hub(_LONG_HUB)
    code.rotate(_LONG_HUB)
    code.jump_cold("i", via=_LONG_HUB + 1)
    code.jump(51)
    code.jump_code()
    code.write(source, start, end)
    return code


def _lower_exit(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start, end = incoming.destination, 12389
    code = incoming.branch(incoming.pointer)
    code.jump_walked(166)
    code.jump_walked()
    code.crazy(105)
    code.long()
    code.reset()
    code.jump_walked()
    code.crazy(105)
    code.return_to_all_twos()
    code.crazy(115)
    code.short()
    code.jump_walked()
    code.crazy(115)
    code.crazy(118)
    for target in (118, 61):
        code.jump_walked()
        code.jump_walked(38)
        code.jump()
        if target == 118:
            code.jump_cold("o", via=_PREFIX_NEIGHBOR)
            code.jump_walked()
        else:
            code.jump_cold("o", via=_PREFIX_RETURN)
        code.crazy(target)
    code.jump()
    code.jump_cold("i", via=_LONG_HUB + 2)
    code.jump_walked()
    code.jump()
    code.jump_cold("o", via=_PREFIX_RETURN)
    code.crazy(61)
    code.long()
    code.reset()
    code.crazy(_ROTATION_SEED_CELL)
    code.jump()
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.reset()
    code.crazy(_ROTATION_SEED_CELL)
    code.jump(_READOUT_POINTER_CELL)
    code.crazy()
    code.jump_walked(159)
    code.return_to_readout()
    code.crazy()
    code.rotate()
    code.jump_walked()
    code.return_walked(_ONES_CELL - 1)
    code.rotate(_ONES_CELL)
    code.jump()
    code.jump_walked()
    code.rotate()
    code.jump()
    code.jump_cold("o", via=_PREFIX_RETURN)
    code.jump_code(61)
    code.write(source, start, end)
    return code


def _write_spill_folds(source: bytearray) -> _KnownRoute:
    """Emit the three spill-axis folds and their hub routes."""
    return _lower_fold(source).join(_middle_fold(source), _upper_fold(source))
