"""Arithmetic and low pointer routes for the three packed spill axes."""

from __future__ import annotations

from .decoder_tail import _marker_handoff
from .isa import _WORD_TRITS, _g, _walked_link
from .packed_layout import (
    _BANK_TRITS,
    _COLUMN_RETURN,
    _FIFTH_GROUP_RETURN,
    _FIFTH_GROUP_SCRATCH,
    _FIRST_GROUP_SCRATCH,
    _FIRST_ONES_CELL,
    _FOLD_SCRATCH,
    _HIGH_ADDRESS_CELL,
    _HIGH_MASK_CELL,
    _HIGH_NAVIGATION_LANDING,
    _INPUT_FOLD_CELL,
    _INPUT_MASK_POINTER,
    _INPUT_SCRATCH,
    _LONG_HUB,
    _LOOKUP_MASK_CELL,
    _LOOKUP_REJOIN_POINTER,
    _LOWER_FOLD_SOURCE,
    _LOWER_MASK,
    _LOWER_SELECTOR_TURNS,
    _MARKER_SEED_CELL,
    _MIDDLE_BRIDGE_CELL,
    _MIDDLE_EXIT_CELL,
    _MIDDLE_FOLD_SOURCE,
    _MIDDLE_MASK,
    _MIDDLE_SELECTOR_TURNS,
    _ONE_HUB,
    _ONES_CELL,
    _PALETTE_POINTER_CELL,
    _PREFIX_NEIGHBOR,
    _PREFIX_RETURN,
    _READOUT_POINTER_CELL,
    _RESET_FIRST_LINK,
    _RESET_ONES_CELL,
    _RESIDUE_MASK_CELL,
    _ROTATION_SEED_CELL,
    _SELECTOR_POINTER_CELL,
    _SELECTOR_ROTATION_CELL,
    _SHORT_HUB,
    _SPILL_DISPATCH_CELL,
    _SPILL_JOIN_WORDS,
    _SPILL_SELECTOR,
    _SPILL_WORD,
    _TWOS_CELL,
    _UPPER_FOLD_SOURCE,
    _ZERO_CELL,
)
from .route_emitter import _KnownRoute, _RouteEmitter


def _lower_return(code: _RouteEmitter, target: int) -> None:
    pointer = code.pointer
    if pointer <= target:
        return
    if pointer > _LOWER_FOLD_SOURCE:
        code.return_walked(_ROTATION_SEED_CELL, advance=2)
    elif pointer > _ZERO_CELL:
        code.return_walked(_ROTATION_SEED_CELL, advance=3, links=1)
    elif pointer == _SPILL_DISPATCH_CELL + 1:
        code.return_walked(_MIDDLE_MASK)
        code.jump_walked()
    elif pointer > _FOLD_SCRATCH:
        code.jump_walked(_SPILL_JOIN_WORDS[1])
        code.jump_walked(_walked_link(_ROTATION_SEED_CELL))
    else:
        assert pointer == _LOWER_MASK + 1
        code.jump_walked()
        code.return_walked(_ROTATION_SEED_CELL - 1)


def _mid_return(code: _RouteEmitter, target: int) -> None:
    pointer = code.pointer
    if pointer == _MIDDLE_MASK + 1:
        code.return_walked(_ONES_CELL - 1)
    elif pointer <= target:
        return
    elif pointer > _ZERO_CELL:
        if target == _MIDDLE_MASK:
            code.return_walked(_MIDDLE_MASK, advance=3)
        else:
            code.return_walked(_ROTATION_SEED_CELL, advance=2)
    elif pointer == _SPILL_DISPATCH_CELL + 1:
        code.jump_walked()
        code.return_walked(_ONES_CELL - 1)
    elif pointer > _SPILL_WORD:
        code.jump_walked(_SPILL_JOIN_WORDS[1])
        code.jump_walked(_walked_link(_ONES_CELL - 1))
    elif target == _MIDDLE_MASK:
        code.jump_walked(_PALETTE_POINTER_CELL)
        code.jump_walked()
    else:
        assert target == _ROTATION_SEED_CELL
        code.return_walked(_HIGH_ADDRESS_CELL)
        code.reset()


def _upper_return(code: _RouteEmitter, target: int) -> None:
    pointer = code.pointer
    if pointer <= target:
        return
    if pointer > _ZERO_CELL:
        code.return_walked(_ROTATION_SEED_CELL, advance=3, links=1)
    elif pointer == _SPILL_DISPATCH_CELL + 1:
        code.return_walked(_MIDDLE_MASK)
        code.jump_walked()
    elif pointer > _FOLD_SCRATCH:
        code.jump_walked(_SPILL_JOIN_WORDS[1])
        code.jump_walked(_walked_link(_ROTATION_SEED_CELL))
    elif pointer > _MARKER_SEED_CELL:
        code.return_walked(_ROTATION_SEED_CELL)
    else:
        code.jump_walked(_PALETTE_POINTER_CELL)
        code.jump_walked()
        code.return_walked(_ROTATION_SEED_CELL)


def _lower_fold(source: bytearray) -> _KnownRoute:
    marker = _marker_handoff().code
    start, pointer = marker.landing(_ONE_HUB), _ONE_HUB + 1
    code = marker.branch(pointer)
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.reset()
    code.walk(_LOWER_FOLD_SOURCE)
    code.return_to = _lower_return
    mask, word = _LOWER_MASK, _SPILL_WORD
    ones, twos, zero = _ONES_CELL, _TWOS_CELL, _ZERO_CELL
    code.mix(_LOWER_FOLD_SOURCE, _FOLD_SCRATCH)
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
    code.write_dispatch(source, start)
    return code


def _middle_fold(source: bytearray) -> _KnownRoute:
    marker = _marker_handoff().code
    start, pointer = marker.landing(_SHORT_HUB), _SHORT_HUB + 1
    code = marker.branch(pointer)
    code.jump_cold("i", via=_SHORT_HUB + 1)
    code.return_walked(_ROTATION_SEED_CELL)
    code.walk(_MIDDLE_FOLD_SOURCE)
    code.return_to = _mid_return
    mask, word, seed = _MIDDLE_MASK, _SPILL_WORD, _ROTATION_SEED_CELL
    ones, twos, zero = _ONES_CELL, _TWOS_CELL, _ZERO_CELL
    code.mix(_MIDDLE_FOLD_SOURCE, _FOLD_SCRATCH)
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
    code.write_dispatch(source, start)
    return code


def _upper_fold(source: bytearray) -> _KnownRoute:
    marker = _marker_handoff().code
    start, pointer = marker.landing(_LONG_HUB), _LONG_HUB + 1
    code = marker.branch(pointer)
    code.jump_cold("i", via=_LONG_HUB + 1)
    code.reset()
    code.return_to = _upper_return
    seed = _ROTATION_SEED_CELL
    ones, twos, zero = _ONES_CELL, _TWOS_CELL, _ZERO_CELL
    mask, word = _MARKER_SEED_CELL, _SPILL_WORD

    code.rotate(_UPPER_FOLD_SOURCE)
    code.crazy(_FOLD_SCRATCH)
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
    # Move the seed mask's high zero onto the high trit of the spill bank.
    for _ in range(_WORD_TRITS - _BANK_TRITS):
        code.rotate(seed)
    code.crazy(word)
    code.mix(ones, seed)
    code.crazy(word)
    code.dispatch()
    code.write_dispatch(source, start)
    return code


def _lower_entry(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start = incoming.destination
    code = incoming.branch(incoming.pointer)
    code.short()
    code.jump_walked()
    code.jump_walked(_SELECTOR_POINTER_CELL)
    code.rotate_selector(_LOWER_SELECTOR_TURNS)
    code.long()
    code.reset()
    code.rotate(_HIGH_MASK_CELL)
    code.rotate(_LOOKUP_MASK_CELL)
    code.jump_code(_MIDDLE_EXIT_CELL)
    code.write_dispatch(source, start)
    return code


def _middle_entry(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    # Three NOPs precede the selector jump through the prepared operand.
    operand = incoming.pointer + (_SPILL_SELECTOR - _PREFIX_RETURN)
    start = incoming.landing(operand)
    code = incoming.branch(operand + 1)
    code.crazy()
    code.short()
    code.jump_walked()
    code.jump()
    code.return_walked(_INPUT_MASK_POINTER + 1)
    code.crazy(_HIGH_NAVIGATION_LANDING)
    code.short()
    code.crazy(_FIRST_GROUP_SCRATCH)
    code.short()
    code.crazy(_FIRST_GROUP_SCRATCH)
    code.crazy(_MIDDLE_MASK)
    code.short()
    code.crazy(_MIDDLE_MASK)
    code.short(second=True)
    code.return_to_readout()
    code.rotate(_RESET_ONES_CELL)
    code.jump_code(_MIDDLE_BRIDGE_CELL)
    code.write_dispatch(source, start)
    return code


def _middle_exit(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start = incoming.destination
    code = incoming.branch(incoming.pointer)
    code.return_walked(_FIFTH_GROUP_SCRATCH)
    code.crazy(_SELECTOR_ROTATION_CELL)
    code.rotate_selector(_MIDDLE_SELECTOR_TURNS)
    code.long()
    code.rotate(_RESET_FIRST_LINK + 1)
    code.jump_walked()
    code.rotate(_INPUT_SCRATCH)
    code.reset()
    code.jump_walked()
    code.jump(_g(_FIFTH_GROUP_RETURN) + 1)
    code.jump_walked(_PREFIX_RETURN)
    code.jump_walked()
    code.jump_walked()
    code.crazy()
    code.long()
    code.reset()
    code.jump(_TWOS_CELL)
    code.return_walked(_FIFTH_GROUP_SCRATCH)
    code.crazy()
    code.jump_hub(_LONG_HUB)
    code.rotate(_LONG_HUB)
    code.jump_cold("i", via=_LONG_HUB + 1)
    code.jump(_LOOKUP_REJOIN_POINTER)
    code.jump_code()
    code.write_dispatch(source, start)
    return code


def _lower_exit(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start = incoming.destination
    code = incoming.branch(incoming.pointer)
    code.return_walked(_ROTATION_SEED_CELL - 1)
    code.jump_walked()
    code.crazy(_g(_FIFTH_GROUP_RETURN) + 1)
    code.long()
    code.reset()
    code.jump_walked()
    code.crazy(_g(_FIFTH_GROUP_RETURN) + 1)
    code.return_to_all_twos()
    code.crazy(_SELECTOR_POINTER_CELL + 2)
    code.short()
    code.jump_walked()
    code.crazy(_SELECTOR_POINTER_CELL + 2)
    code.crazy(_FIRST_ONES_CELL)
    for target in (_FIRST_ONES_CELL, _INPUT_FOLD_CELL + 1):
        code.jump_walked()
        code.return_walked(_RESIDUE_MASK_CELL)
        code.jump()
        if target == _FIRST_ONES_CELL:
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
    code.crazy(_INPUT_FOLD_CELL + 1)
    code.long()
    code.reset()
    code.crazy(_ROTATION_SEED_CELL)
    code.jump()
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.reset()
    code.crazy(_ROTATION_SEED_CELL)
    code.jump(_READOUT_POINTER_CELL)
    code.crazy()
    code.jump_walked(_COLUMN_RETURN)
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
    code.jump_code(_INPUT_FOLD_CELL + 1)
    code.write_dispatch(source, start)
    return code


def _write_spill_folds(source: bytearray) -> _KnownRoute:
    """Emit the three spill-axis folds and their hub routes."""
    return _lower_fold(source).join(_middle_fold(source), _upper_fold(source))
