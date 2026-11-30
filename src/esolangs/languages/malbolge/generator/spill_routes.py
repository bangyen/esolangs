"""Arithmetic and low pointer routes for the three packed spill axes."""

from __future__ import annotations

from .packed_layout import (
    _LONG_HUB,
    _ONE_HUB,
    _PREFIX_NEIGHBOR,
    _PREFIX_RETURN,
    _SHORT_HUB,
    _SPILL_FOLDS,
)
from .route_emitter import _RouteEmitter


def _lower_return(code: _RouteEmitter, target: int) -> None:
    pointer = code.pointer
    if pointer <= target:
        return
    if pointer >= 202:
        code.jump_walked(208)
    elif pointer >= 199:
        code.jump_walked(200)
        code.jump_walked(48)
    elif pointer == 168:
        code.jump_walked(168)
        code.jump_walked(48)
    elif pointer >= 148:
        code.jump(151, 43)
        code.jump_walked(48)
    else:
        assert pointer == 144
        code.jump_walked(144)
        code.jump_walked(72)


def _mid_return(code: _RouteEmitter, target: int) -> None:
    pointer = code.pointer
    if pointer == 49:
        code.jump(52, 127)
    elif pointer <= target:
        return
    elif pointer >= 199:
        if target == 48:
            code.jump_walked(200)
        else:
            code.jump_walked(208)
    elif pointer == 168:
        code.jump_walked(168)
        code.jump(52, 127)
    elif pointer >= 150:
        code.jump(151, 43)
        code.jump(52, 127)
    elif target == 48:
        code.jump(131, 106)
        code.jump_walked(106)
    else:
        assert target == 126
        code.jump_walked(135)
        code.jump_walked(39)
        code.jump_walked(72)


def _upper_return(code: _RouteEmitter, target: int) -> None:
    pointer = code.pointer
    if pointer <= target:
        return
    if pointer >= 199:
        code.jump_walked(200)
        code.jump_walked(48)
    elif pointer == 168:
        code.jump_walked(168)
        code.jump_walked(48)
    elif pointer >= 148:
        code.jump(151, 43)
        code.jump_walked(48)
    elif pointer >= 137:
        code.jump_walked(142)
    else:
        code.jump(131, 106)
        code.jump_walked(106)
        code.jump_walked(48)


def _lower_fold(source: bytearray) -> None:
    start, pointer, end = _SPILL_FOLDS[1], _ONE_HUB + 1, 12263
    code = _RouteEmitter(pointer)
    code.jump(_ONE_HUB + 1)
    code.reset()
    code.walk(201)
    code.return_to = _lower_return
    mask, word = 143, 149
    ones, twos, zero = 128, 129, 198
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


def _middle_fold(source: bytearray) -> None:
    start, pointer, end = _SPILL_FOLDS[0], _SHORT_HUB + 1, 25431
    code = _RouteEmitter(pointer)
    code.jump(_SHORT_HUB + 1)
    code.jump_walked(48)
    code.walk(202)
    code.return_to = _mid_return
    mask, word, seed = 48, 149, 126
    ones, twos, zero = 128, 129, 198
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


def _upper_fold(source: bytearray) -> None:
    start, pointer, end = _SPILL_FOLDS[2], _LONG_HUB + 1, 32026
    code = _RouteEmitter(pointer)
    code.jump(_LONG_HUB + 1)
    code.reset()
    code.return_to = _upper_return
    seed = 126
    ones, twos, zero = 128, 129, 198
    mask, word = 136, 149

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


def _lower_entry(source: bytearray) -> None:
    start, pointer, end = 11667, 50, 11776
    code = _RouteEmitter(pointer)
    code.short(50)
    code.jump_walked()
    code.jump_walked(113)
    code.rotate_selector(5)
    code.long(89)
    code.reset()
    code.rotate(142)
    code.rotate(184)
    code.jump_code(186)
    code.write(source, start, end)


def _middle_entry(source: bytearray) -> None:
    start, pointer, end = 24814, 66, 24907
    code = _RouteEmitter(pointer)
    code.crazy()
    code.short(70)
    code.jump_walked()
    code.jump(landing=0)
    code.jump_walked(2)
    code.crazy(66)
    code.short(70)
    code.crazy(46)
    code.short(50)
    code.crazy(46)
    code.crazy(48)
    code.short(50)
    code.crazy(48)
    code.short(57)
    code.return_to_readout()
    code.rotate(170)
    code.jump_code(180)
    code.write(source, start, end)


def _middle_exit(source: bytearray) -> None:
    start, pointer, end = 25437, 187, 25514
    code = _RouteEmitter(pointer)
    code.walk(189)
    code.jump_walked()
    code.crazy(88)
    code.rotate_selector(3)
    code.long(89)
    code.rotate(40)
    code.jump_walked()
    code.rotate(37)
    code.reset()
    code.jump(landing=104)
    code.jump(105, _PREFIX_RETURN)
    code.jump(_PREFIX_RETURN, 93)
    code.jump_walked()
    code.jump_walked()
    code.crazy()
    code.long(89)
    code.reset()
    code.jump(129)
    code.jump_walked(1)
    code.crazy()
    code.jump(89, _LONG_HUB)
    code.rotate(_LONG_HUB)
    code.jump(_LONG_HUB + 1)
    code.jump(51, 187)
    code.jump_code()
    code.write(source, start, end)


def _lower_exit(source: bytearray) -> None:
    start, pointer, end = 12271, 165, 12389
    code = _RouteEmitter(pointer)
    code.jump_walked(166)
    code.jump(landing=104)
    code.crazy(105)
    code.long(109)
    code.reset()
    code.jump(landing=104)
    code.crazy(105)
    code.return_to_all_twos()
    code.crazy(115)
    code.short(117)
    code.jump_walked()
    code.crazy(115)
    code.crazy(118)
    for target in (118, 61):
        code.jump_walked()
        code.jump_walked(38)
        code.jump(landing=_PREFIX_RETURN)
        if target == 118:
            code.jump(_PREFIX_NEIGHBOR, 59)
            code.jump_walked()
        else:
            code.jump(_PREFIX_RETURN, 60)
        code.crazy(target)
    code.jump(landing=_LONG_HUB)
    code.jump(_LONG_HUB + 2)
    code.jump_walked()
    code.jump(landing=_PREFIX_RETURN)
    code.jump(_PREFIX_RETURN, 60)
    code.crazy(61)
    code.long(62)
    code.reset()
    code.crazy(126)
    code.jump(landing=_ONE_HUB)
    code.jump(_ONE_HUB + 1)
    code.reset()
    code.crazy(126)
    code.jump(134, 157)
    code.crazy()
    code.jump_walked(159)
    code.return_to_readout()
    code.crazy()
    code.rotate()
    code.jump_walked()
    code.jump(52, 127)
    code.rotate(128)
    code.jump()
    code.jump_walked()
    code.rotate()
    code.jump(landing=_PREFIX_RETURN)
    code.jump(_PREFIX_RETURN, 60)
    code.jump_code(61)
    code.write(source, start, end)


def _write_spill_routes(source: bytearray) -> None:
    """Emit the three spill-axis folds and their hub routes."""
    _lower_entry(source)
    _lower_fold(source)
    _lower_exit(source)
    _middle_entry(source)
    _middle_fold(source)
    _middle_exit(source)
    _upper_fold(source)
