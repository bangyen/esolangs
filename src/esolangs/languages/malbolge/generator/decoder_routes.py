"""Fixed control paths through the packed decoder's payload and dispatch."""

from esolangs.languages.malbolge.interpreter import _crazy

from .decoder_tail import (
    _Guard,
    _lookup_guard,
    _lookup_rejoin,
    _palette_return,
    _shadow_payload,
)
from .isa import _ENCODING_PERIOD, _WORDS, _char_for, _g, _walked_link
from .lookup_layout import _palette_center
from .packed_layout import (
    _BANK,
    _BRIDGE_SCRATCH,
    _COLUMN_COUNT,
    _COLUMN_DISPATCH_CELL,
    _COLUMN_MARKER_CELL,
    _COLUMN_RETURN,
    _COLUMN_SCRATCH,
    _COLUMN_TAP_RETURN,
    _COLUMN_TRITS,
    _FIFTH_GROUP_RETURN,
    _FIFTH_GROUP_SCRATCH,
    _FIRST_DIGIT_ROTATION,
    _FIRST_ONES_CELL,
    _FIRST_ONES_LINK,
    _FIRST_ONES_RETURN,
    _FOLD_RETURN,
    _FOLD_RETURN_LINK,
    _FOLD_SCRATCH,
    _HIGH_ADDRESS_CELL,
    _HIGH_MASK_CELL,
    _HIGH_NAVIGATION_CELL,
    _HIGH_OPERAND_OFFSET,
    _INPUT_FOLD_CELL,
    _INPUT_FOLD_SCRATCH,
    _INPUT_MASK_LANDING,
    _INPUT_MASK_LINK,
    _INPUT_MASK_POINTER,
    _INPUT_RETURN_CELL,
    _INPUT_SCRATCH,
    _INPUT_SCRATCH_RETURN,
    _LONG_HUB,
    _LONG_SHADOW_RETURN,
    _LONG_TAP_RETURN,
    _LOOKUP_REJOIN_POINTER,
    _LOWER_EXIT_CELL,
    _LOWER_MASK_RETURN,
    _MARKER_MIX_SOURCE,
    _MARKER_MIX_TARGET,
    _MIDDLE_BRIDGE_CELL,
    _MIDDLE_REJOIN_CELL,
    _ONE_HUB,
    _ONES_CELL,
    _PALETTE_POINTER_CELL,
    _PAYLOAD_DISPATCH_CELL,
    _PAYLOAD_POINTER_CELL,
    _PREFIX_SHADOW,
    _READOUT_POINTER_CELL,
    _READOUT_REGISTER,
    _REJOIN_SEED_CELL,
    _RESET_FIRST_LINK,
    _RESET_ONES_CELL,
    _RESET_ROTATED_CELL,
    _RESIDUE_MASK_CELL,
    _ROTATION_SEED_CELL,
    _SELECTOR_POINTER_CELL,
    _SELECTOR_ROTATION_CELL,
    _SHADOW_ROTATION_CELL,
    _SHORT_HUB,
    _SPILL_DISPATCH_CELL,
    _SPILL_JOIN_WORDS,
    _SUFFIX_HANDOFF_MIX,
    _SUFFIX_RESTORE_MIX,
    _SUFFIX_SAVE_CELL,
    _TAP_MASK_CELL,
    _TWOS_CELL,
    _TWOS_RETURN,
    _WALKED_TWOS_CELL,
)
from .printers import _PALETTE_ORIGIN
from .route_emitter import _KnownRoute
from .spill_routes import _lower_entry, _lower_exit, _middle_entry, _middle_exit


def _column_readout(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start = incoming.destination
    code = incoming.branch(incoming.pointer)
    code.crazy(_RESET_ONES_CELL)
    code.jump_walked()
    code.jump()
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.rotate()
    # The first rotation above and the return loop exchange the two address fields.
    for _ in range(_COLUMN_TRITS - 1):
        code.return_walked(_HIGH_ADDRESS_CELL, advance=1)
        code.rotate()
    code.short()
    code.jump_walked()
    code.crazy(_FIRST_ONES_CELL)
    code.jump_walked()
    code.reset()
    code.crazy(_COLUMN_MARKER_CELL)
    code.rotate(_READOUT_REGISTER)
    code.jump_walked(_COLUMN_RETURN)
    code.jump()
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.rotate()
    code.reset()
    code.crazy(_COLUMN_SCRATCH)

    def from_lookup() -> None:
        code.jump_walked(_MARKER_MIX_SOURCE)
        code.jump_walked()
        code.long()
        code.reset()

    from_lookup()
    code.crazy(_PAYLOAD_POINTER_CELL)
    from_lookup()
    code.mix(_TWOS_CELL, _FOLD_SCRATCH)
    code.crazy(_SUFFIX_HANDOFF_MIX)
    code.return_walked(_ROTATION_SEED_CELL)
    code.crazy(_SUFFIX_RESTORE_MIX)
    code.crazy(_SUFFIX_SAVE_CELL)
    code.mix(_MIDDLE_REJOIN_CELL, _BRIDGE_SCRATCH)

    def rotate_readout() -> None:
        code.rotate(_PAYLOAD_DISPATCH_CELL)
        code.jump_walked()
        code.long()
        code.reset()

    rotate_readout()
    code.crazy(_LOWER_EXIT_CELL)
    rotate_readout()
    code.rotate(_PALETTE_POINTER_CELL)
    code.mix(_LOWER_EXIT_CELL, _BRIDGE_SCRATCH)
    rotate_readout()
    code.rotate(_PALETTE_POINTER_CELL)
    code.jump_code(_PAYLOAD_DISPATCH_CELL)
    code.write_dispatch(source, start)
    return code


def _middle_bridge(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start = incoming.destination
    code = incoming.branch(incoming.pointer)
    code.return_walked(_ONES_CELL - 1, advance=1, links=1)
    code.jump(_READOUT_POINTER_CELL)
    code.crazy()
    code.return_walked(_INPUT_FOLD_SCRATCH + 1)
    code.mix(_INPUT_FOLD_CELL + 1, _g(_HIGH_ADDRESS_CELL) + 1)
    code.jump()
    code.jump_walked(_PREFIX_SHADOW)
    code.jump_walked()
    code.return_walked(_INPUT_MASK_POINTER)
    code.crazy(_g(_HIGH_ADDRESS_CELL) + 1)
    code.crazy(_TAP_MASK_CELL)
    code.jump_hub(_LONG_HUB)
    code.jump_cold("*", via=_LONG_TAP_RETURN)
    code.crazy(_TAP_MASK_CELL)
    code.jump_walked()
    code.jump(_READOUT_POINTER_CELL)
    code.jump_code(_MIDDLE_REJOIN_CELL)
    code.write_dispatch(source, start)
    return code


def _middle_rejoin(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start = incoming.destination
    code = incoming.branch(incoming.pointer)
    code.jump_walked()
    code.jump_walked()
    code.return_to_all_twos()
    code.crazy()
    code.jump_walked()
    code.short()
    code.jump_walked()
    code.crazy()
    code.jump_walked()
    code.jump_hub(_LONG_HUB)
    code.jump_cold("o", via=_LONG_SHADOW_RETURN)
    code.rotate(_SHADOW_ROTATION_CELL)
    code.jump()
    code.jump_cold("i", via=_LONG_HUB + 2)
    code.jump_walked()
    code.jump()
    code.jump_walked(_PREFIX_SHADOW)
    code.rotate()
    code.jump_walked(_INPUT_MASK_LINK)
    code.long()
    code.reset()
    code.crazy(_PALETTE_POINTER_CELL)
    code.jump(_READOUT_POINTER_CELL)
    code.mix(_LOWER_EXIT_CELL, _RESET_ROTATED_CELL)
    code.jump_walked()
    code.return_walked(_ONES_CELL - 1)
    code.crazy(_PALETTE_POINTER_CELL)
    code.jump(_READOUT_POINTER_CELL)
    code.jump_code()
    code.write_dispatch(source, start)
    return code


def _join_spill_axes(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start = incoming.destination
    code = incoming.branch(incoming.pointer)
    code.jump_walked()
    code.return_walked(_ONES_CELL - 1)
    code.mix(_ONES_CELL, _SPILL_JOIN_WORDS[0])
    code.jump_walked()
    code.return_walked(_ONES_CELL - 1)
    code.crazy(_SPILL_JOIN_WORDS[0])
    for word in _SPILL_JOIN_WORDS[1:]:
        code.crazy(word)
        code.jump_walked(_PAYLOAD_POINTER_CELL)
        code.jump_walked(_FIRST_ONES_RETURN)
        code.reset()
        code.crazy(word)
    code.crazy()
    for word in range(_PAYLOAD_POINTER_CELL, _COLUMN_SCRATCH + 1):
        code.jump_walked(_COLUMN_RETURN)
        code.jump_walked(_walked_link(_ONES_CELL - 1))
        code.crazy(word)
        if word < _COLUMN_SCRATCH:
            code.crazy(word + 1)

    def to_column() -> None:
        code.return_walked(_FIRST_ONES_LINK, advance=1)
        code.jump_walked()
        code.return_walked(_INPUT_SCRATCH_RETURN, advance=1)
        code.jump_walked()

    to_column()
    code.crazy(_HIGH_ADDRESS_CELL)
    code.return_walked(_HIGH_ADDRESS_CELL, advance=1)
    code.crazy()
    code.reset()
    code.mix(_ONES_CELL, _SPILL_JOIN_WORDS[0])
    code.rotate(_READOUT_REGISTER)
    code.jump_walked(_COLUMN_RETURN)
    code.jump_walked(_walked_link(_ONES_CELL - 1))
    code.mix(_ONES_CELL, _SPILL_JOIN_WORDS[1])
    code.rotate(_MIDDLE_BRIDGE_CELL)
    code.rotate(_PAYLOAD_DISPATCH_CELL)
    code.jump_walked(_SUFFIX_HANDOFF_MIX)
    code.rotate(_FOLD_SCRATCH + 1)
    code.jump(_SPILL_JOIN_WORDS[0])
    code.return_walked(_ONES_CELL - 1, links=1)
    code.crazy(_SPILL_JOIN_WORDS[-1])
    to_column()
    code.crazy(_HIGH_ADDRESS_CELL)
    for _ in range(3):
        code.return_walked(_HIGH_ADDRESS_CELL, advance=1)
        code.rotate()
    code.reset()
    code.rotate(_COLUMN_DISPATCH_CELL)
    code.return_walked(_ROTATION_SEED_CELL - 1)
    code.mix(_COLUMN_DISPATCH_CELL, _MIDDLE_REJOIN_CELL)
    code.jump_walked()
    code.mix(_ONES_CELL, _COLUMN_DISPATCH_CELL)
    code.return_walked(_ROTATION_SEED_CELL - 1)
    code.crazy(_READOUT_REGISTER)
    code.jump_code(_COLUMN_DISPATCH_CELL)
    code.write_dispatch(source, start)
    return code


def _select_payload(
    source: bytearray, incoming: _KnownRoute
) -> tuple[_KnownRoute, range]:
    start = incoming.destination
    code = incoming.branch(incoming.pointer)
    code.jump_walked()
    code.long()
    code.reset()
    code.mix(_TWOS_CELL, _HIGH_MASK_CELL)
    code.jump_walked(_LOWER_MASK_RETURN)
    code.jump_walked(_TAP_MASK_CELL + 1)
    code.rotate(_HIGH_MASK_CELL)
    code.rotate(_SPILL_JOIN_WORDS[0])
    code.jump()
    code.return_walked(_INPUT_MASK_LANDING)
    code.long()
    code.reset()
    code.crazy(_HIGH_MASK_CELL)
    code.jump_walked(_LOWER_MASK_RETURN)
    code.jump_walked(_TAP_MASK_CELL + 1)
    code.mix(_TWOS_CELL, _HIGH_MASK_CELL)

    def write_column_and_tap() -> None:
        code.return_walked(_COLUMN_TAP_RETURN)
        code.jump()
        code.jump_cold("*", via=_ONE_HUB + 1)
        code.crazy()
        code.short()
        code.jump_walked()
        code.rotate()
        write_tap()

    def write_tap() -> None:
        code.jump_walked()
        code.jump_hub(_LONG_HUB)
        code.jump_cold("*", via=_LONG_TAP_RETURN)
        code.crazy(_TAP_MASK_CELL)

    def reverse_tap() -> None:
        code.jump_walked()
        code.jump_walked()
        code.return_to_all_twos()
        code.rotate()
        write_tap()
        code.jump_hub(_ONE_HUB)
        code.jump_cold("*", via=_ONE_HUB + 1)
        code.crazy()

    write_column_and_tap()
    code.jump_walked()
    code.crazy(_PALETTE_POINTER_CELL)
    code.crazy(_READOUT_POINTER_CELL)
    code.rotate(_SPILL_JOIN_WORDS[0])
    code.jump()
    code.return_walked(_HIGH_NAVIGATION_CELL, advance=1, links=1)
    code.crazy(_TAP_MASK_CELL)
    reverse_tap()
    code.reset()
    code.mix(_ONES_CELL, _HIGH_MASK_CELL)
    write_column_and_tap()
    reverse_tap()

    # The lookup and marker addresses vary. Only their local two-cell
    # spacing enters the emitted instructions.
    code.return_walked(_RESIDUE_MASK_CELL)
    code.follow(_HIGH_ADDRESS_CELL)
    code.write_indirect("*", range(_HIGH_OPERAND_OFFSET, _WORDS, _COLUMN_COUNT))
    code.jump_to(_INPUT_SCRATCH)
    code.jump()
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.long(second=True)
    code.jump_walked()
    code.long(second=True)
    code.reset()
    code.crazy(_ONES_CELL)
    code.rotate(_PALETTE_POINTER_CELL)
    code.mix(_SPILL_JOIN_WORDS[0], _SPILL_JOIN_WORDS[1])
    code.crazy(_BRIDGE_SCRATCH)
    code.rotate(_REJOIN_SEED_CELL)
    code.return_walked(_RESIDUE_MASK_CELL, advance=1)
    code.crazy()
    code.reset()
    # Fold column zero through the same masks as the live marker register.
    marker = 0

    def mix_marker() -> None:
        nonlocal marker
        assert code.accumulator is not None
        marker = _crazy(code.accumulator, marker)
        code.crazy(_COLUMN_MARKER_CELL)

    mix_marker()

    def save_word() -> None:
        code.crazy(_COLUMN_DISPATCH_CELL)
        code.return_walked(_ROTATION_SEED_CELL - 1)
        mix_marker()

    code.rotate(_MARKER_MIX_TARGET)
    save_word()
    code.jump_walked(_MARKER_MIX_SOURCE)
    code.mix(_SHADOW_ROTATION_CELL, _g(_FIFTH_GROUP_RETURN) + 1)
    code.return_to_all_twos()
    code.jump()
    code.jump_walked()
    code.crazy(_RESIDUE_MASK_CELL)
    code.reset()
    mix_marker()
    code.mix(_MARKER_MIX_SOURCE, _MARKER_MIX_TARGET)
    save_word()
    code.rotate(_MARKER_MIX_TARGET)
    code.jump_walked()
    code.return_walked(_ONES_CELL - 1)
    code.rotate(_ONES_CELL)
    code.rotate(_PALETTE_POINTER_CELL)
    code.follow(_COLUMN_MARKER_CELL)
    stride = _BANK // _COLUMN_COUNT
    first = marker + 1
    markers = range(first, first + _BANK, stride)
    code.write_indirect("*", markers)
    code.jump_to(_FIRST_DIGIT_ROTATION)
    code.jump()
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.crazy(_INPUT_RETURN_CELL)
    code.rotate(_HIGH_MASK_CELL)
    code.rotate(_SPILL_JOIN_WORDS[1])
    code.return_walked(_FOLD_RETURN_LINK + 1)
    code.jump(_WALKED_TWOS_CELL)
    code.jump_walked()
    code.crazy()
    code.short()
    code.jump_walked()
    code.jump()
    code.jump_walked()
    code.crazy()
    for target in (_RESIDUE_MASK_CELL, _HIGH_ADDRESS_CELL):
        code.crazy(target)
        code.return_walked(_RESIDUE_MASK_CELL)
        code.crazy(target)
    code.short()
    code.jump_walked()
    code.jump()
    code.return_walked(_FIFTH_GROUP_SCRATCH)
    code.crazy()
    code.return_walked(_FIFTH_GROUP_SCRATCH)
    code.crazy()
    code.crazy(_SELECTOR_ROTATION_CELL)
    code.return_walked(_SELECTOR_POINTER_CELL)
    code.jump_walked()
    code.crazy()
    code.long()
    code.reset()
    code.rotate(_ONES_CELL)
    code.jump()
    code.return_walked(_ONES_CELL - 1, links=1)
    code.rotate(_ONES_CELL)
    code.return_walked(_HIGH_ADDRESS_CELL)
    code.reset()
    code.rotate(_ONES_CELL)
    code.return_walked(_HIGH_ADDRESS_CELL)
    code.rotate()
    code.reset()
    code.jump(_READOUT_POINTER_CELL)
    code.jump_code(_LOWER_EXIT_CELL)
    code.write_dispatch(source, start)
    return code, markers


def _skip_spill(source: bytearray, incoming: _KnownRoute) -> _KnownRoute:
    start = incoming.destination
    code = incoming.branch(incoming.pointer)
    code.jump()
    code.jump_walked()
    code.crazy(_SELECTOR_ROTATION_CELL)
    code.jump_hub(_SHORT_HUB)
    code.crazy(_SHORT_HUB)

    def return_to_twos() -> None:
        code.jump_cold("i", via=_SHORT_HUB + 1)
        code.jump_walked()

    def rotate_twos() -> None:
        return_to_twos()
        code.rotate()

    rotate_twos()
    code.jump_walked()
    code.jump_hub(_SHORT_HUB)
    rotate_twos()
    code.jump_walked()
    code.rotate()
    code.jump_hub(_SHORT_HUB)
    rotate_twos()
    code.jump_walked()
    code.rotate()

    for second in (False, True):
        code.jump_hub(_SHORT_HUB)
        code.rotate(_SHORT_HUB)
        rotate_twos()
        if second:
            code.jump_walked()
            code.jump_hub(_SHORT_HUB)
            rotate_twos()
        code.jump_walked()
        code.crazy()
    for first in (True, False):
        code.rotate()
        code.jump()
        return_to_twos()
        code.crazy()
        if first:
            code.jump_walked()
            code.crazy()
    code.long()
    code.reset()
    code.jump(_READOUT_POINTER_CELL)
    code.rotate(_SPILL_DISPATCH_CELL)
    code.return_walked(_FOLD_RETURN)
    code.long()
    code.crazy(_RESET_FIRST_LINK + 1)
    code.jump_walked(_TWOS_RETURN)
    code.rotate()
    code.long()
    code.crazy(_RESET_FIRST_LINK + 1)
    code.jump(_LOOKUP_REJOIN_POINTER)
    code.crazy()
    code.return_walked(_FIFTH_GROUP_SCRATCH)
    code.jump_hub(_ONE_HUB)
    code.crazy(_ONE_HUB)
    code.jump_cold("*", via=_ONE_HUB + 1)
    code.reset()
    code.jump(_READOUT_POINTER_CELL)
    code.jump_code()
    code.write_dispatch(source, start)
    return code


def _write_decoder_routes(
    source: bytearray, spill: _KnownRoute
) -> tuple[tuple[_Guard, ...], range]:
    """Assemble the dispatch path in execution order and return its lookup guards."""
    column = _join_spill_axes(source, spill)
    payload = _column_readout(source, column)
    lower, markers = _select_payload(source, payload)
    selector = _lower_exit(source, lower)
    bridge = _middle_entry(source, selector)
    rejoin = _middle_bridge(source, bridge)
    shadow = _middle_rejoin(source, rejoin)
    palette = _shadow_payload(source, shadow)
    center = _palette_center(markers)
    for address in range(center - _ENCODING_PERIOD + 1, center + _ENCODING_PERIOD + 1):
        source[address] = _char_for("v", address)
    lower_entry = _palette_return(source, palette, center - _PALETTE_ORIGIN)
    middle_exit = _lower_entry(source, lower_entry)
    lookup = _middle_exit(source, middle_exit)
    rejoin_guard, skip = _lookup_rejoin(source, lookup)
    guard = _lookup_guard(source, _skip_spill(source, skip))
    return (guard, rejoin_guard), markers
