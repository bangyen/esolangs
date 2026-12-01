"""Input folds for the packed Malbolge decoder."""

from .isa import _g, _walked_link
from .packed_layout import (
    _DIGIT_MASK_CELL,
    _FIFTH_GROUP_RETURN,
    _FIFTH_GROUP_SCRATCH,
    _FIRST_DIGIT_ROTATION,
    _FIRST_GROUP_SCRATCH,
    _FIRST_ONES_CELL,
    _FIRST_ONES_LINK,
    _FIRST_ONES_RETURN,
    _FIRST_READ_CELL,
    _FOLD_RETURN,
    _FOLD_SCRATCH,
    _FOLD_SCRATCH_POINTER,
    _GROUP_MIX_CELL,
    _GROUP_RETURN,
    _HIGH_ADDRESS_CELL,
    _HIGH_NAVIGATION_CELL,
    _HIGH_NAVIGATION_LANDING,
    _INPUT_FOLD_CELL,
    _INPUT_FOLD_SCRATCH,
    _INPUT_MASK_CELL,
    _INPUT_MASK_POINTER,
    _INPUT_MASK_RETURN,
    _INPUT_RETURN_CELL,
    _INPUT_SCRATCH,
    _INPUT_SCRATCH_RETURN,
    _LOOKUP_REJOIN_CELL,
    _LOWER_FOLD_SOURCE,
    _MARKER_HANDOFF_MIX,
    _MIDDLE_FOLD_SOURCE,
    _NAVIGATION_DESTINATION,
    _NAVIGATION_RETURN,
    _ONES_CELL,
    _PALETTE_POINTER_CELL,
    _PREFIX_RETURN,
    _PREFIX_SHADOW,
    _REJOIN_SEED_CELL,
    _RESET_FIRST_LINK,
    _ROTATION_SEED_CELL,
    _SELECTOR_POINTER_CELL,
    _SELECTOR_ROTATION_CELL,
    _SHADOW_ROTATION_CELL,
    _SKIP_SPILL_CELL,
    _SPILL_WORD,
    _STAGED_MASK,
    _SUFFIX_READ_CELL,
    _SUFFIX_SCRATCH,
    _TWOS_CELL,
    _UPPER_FOLD_SOURCE,
    _WALKED_TWOS_CELL,
    _ZERO_CELL,
)
from .route_emitter import _StartupEmitter


def _write_first_read(code: _StartupEmitter) -> None:
    code.jump(_SELECTOR_ROTATION_CELL)
    code.jump_walked()
    code.jump()
    code.jump_walked()
    code.jump_walked()
    code.jump_walked()
    code.crazy()
    code.return_walked(_ONES_CELL - 1, advance=1, links=3)
    code.crazy(_INPUT_RETURN_CELL)
    code.return_walked(_ROTATION_SEED_CELL)
    code.crazy(_INPUT_RETURN_CELL)
    code.crazy(_ZERO_CELL)
    code.return_to_all_twos()
    code.crazy()
    code.jump_walked()
    code.return_walked(_FIRST_DIGIT_ROTATION, advance=1, links=1)
    code.rotate()
    code.jump()
    code.jump_walked()
    code.read()


def _first_digit(code: _StartupEmitter) -> None:
    code.jump_walked()
    code.crazy()
    code.return_walked(_FIRST_DIGIT_ROTATION, advance=2, links=1)
    rotation_seed = code.pointer
    for pass_index in range(2):
        code.rotate(rotation_seed)
        for _ in range(2):
            code.jump()
            code.return_walked(rotation_seed - 1)
            code.rotate(rotation_seed)
        code.return_walked(_WALKED_TWOS_CELL)
        code.crazy()
        if pass_index == 0:
            code.jump_walked()
            code.return_walked(rotation_seed, advance=1, links=1)
    code.rotate(_FIRST_ONES_CELL)
    code.return_walked(_ONES_CELL - 1, advance=1, links=3)
    code.crazy(_ONES_CELL)

    def return_mask(operand: int) -> None:
        code.jump(operand)
        code.return_to_rotation_seed()

    return_mask(_DIGIT_MASK_CELL)
    code.crazy(_ONES_CELL)
    code.crazy()
    return_mask(_DIGIT_MASK_CELL)
    code.crazy(_TWOS_CELL)
    return_mask(_DIGIT_MASK_CELL)
    for _ in range(2):
        code.jump(_ONES_CELL - 1)
        code.jump()
        code.crazy()
        return_mask(_HIGH_ADDRESS_CELL)
    code.crazy(_DIGIT_MASK_CELL)
    code.reset()
    code.crazy(_DIGIT_MASK_CELL)
    code.jump()
    code.return_to_all_twos()
    code.rotate()
    code.jump_walked(_SELECTOR_POINTER_CELL + 1)
    code.crazy(_TWOS_CELL)
    code.rotate()
    code.crazy(_MIDDLE_FOLD_SOURCE)
    code.jump()
    code.return_walked(_ROTATION_SEED_CELL)
    code.crazy(_MARKER_HANDOFF_MIX)
    code.crazy()
    code.mix(_REJOIN_SEED_CELL, _LOOKUP_REJOIN_CELL)
    code.rotate(_SKIP_SPILL_CELL)
    code.mix(_ZERO_CELL, _MIDDLE_FOLD_SOURCE)
    code.crazy()

    code.return_to_staged_word()
    code.crazy(_STAGED_MASK)
    code.return_to_staged_word()
    code.crazy(_SPILL_WORD)
    code.return_walked(_FIRST_READ_CELL, advance=1)
    code.jump()
    code.jump()
    code.return_walked(_ONES_CELL - 1)
    code.crazy(_SPILL_WORD)
    for _ in range(2):
        code.crazy(_LOWER_FOLD_SOURCE)
        code.return_to_staged_word()
    code.crazy(_UPPER_FOLD_SOURCE)
    code.jump()
    code.return_to_rotation_seed()
    code.crazy(_UPPER_FOLD_SOURCE)
    code.crazy(_FOLD_SCRATCH)
    code.jump_walked()
    code.jump()
    code.return_to_rotation_seed()
    code.crazy(_FOLD_SCRATCH)
    code.crazy()
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.return_walked(_ONES_CELL - 1, advance=2, links=2)
    code.crazy(_FOLD_SCRATCH + 1)
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.read()


def _through_reset_seed(code: _StartupEmitter) -> None:
    code.return_walked(_ONES_CELL - 1, advance=1)
    code.jump()
    code.jump()


def _finish_first_group(code: _StartupEmitter) -> None:
    code.jump_walked()
    code.crazy(_SHADOW_ROTATION_CELL + 1)
    code.return_to_all_twos()
    code.rotate()
    code.jump_walked()
    code.return_walked(_GROUP_MIX_CELL)
    code.crazy()
    code.jump()
    code.return_walked(_WALKED_TWOS_CELL, advance=1, links=1)
    code.rotate()
    code.jump(_NAVIGATION_DESTINATION)
    code.crazy()
    code.read()
    code.return_walked(_FIRST_GROUP_SCRATCH, advance=1)
    code.crazy()
    code.jump(_FOLD_RETURN)
    code.return_walked(_FOLD_SCRATCH_POINTER)
    code.crazy(_GROUP_MIX_CELL)
    code.jump()
    code.crazy(_SHADOW_ROTATION_CELL + 1)
    code.jump(_g(_FIFTH_GROUP_RETURN) + 1)
    code.jump_walked()
    code.crazy()
    code.return_walked(_GROUP_MIX_CELL - 1)
    code.jump()
    _through_reset_seed(code)
    code.rotate()
    code.jump()
    code.jump(_GROUP_RETURN)
    code.return_walked(_GROUP_MIX_CELL, advance=1)
    code.crazy()
    code.return_walked(_GROUP_MIX_CELL - 1)
    code.jump()
    code.jump(_FOLD_RETURN)
    code.jump()
    code.crazy()
    _through_reset_seed(code)
    code.crazy()
    code.jump()
    code.read()


def _fold_second_group(code: _StartupEmitter) -> None:
    code.crazy(_INPUT_FOLD_SCRATCH)
    code.jump_walked()
    code.jump(_g(_ONES_CELL - 1) + 1)
    code.rotate()
    code.return_walked(_INPUT_FOLD_CELL + 1, advance=1, links=1)
    code.jump_walked()
    code.crazy(_SHADOW_ROTATION_CELL + 1)
    code.jump_walked()
    code.jump_walked()
    code.jump(_NAVIGATION_DESTINATION)
    code.rotate()
    code.return_to_all_twos()
    code.rotate()
    code.jump_walked()
    code.jump(_FIRST_READ_CELL - 1)
    code.crazy(_INPUT_FOLD_SCRATCH)
    code.return_walked(_FIRST_ONES_RETURN, advance=1)
    code.jump_walked()
    code.return_walked(_HIGH_ADDRESS_CELL, advance=1)
    code.read()
    code.crazy()
    code.reset()
    code.rotate(_TWOS_CELL)
    code.jump_walked(_SUFFIX_SCRATCH)
    code.crazy(_INPUT_SCRATCH)
    code.jump_walked()
    code.jump(_HIGH_ADDRESS_CELL)
    code.read()
    code.crazy()
    code.jump()
    code.jump_walked()
    code.jump()
    code.crazy()
    code.return_walked(_FIRST_ONES_RETURN, advance=1)
    code.jump_walked()
    code.crazy()
    code.return_walked(_FOLD_SCRATCH_POINTER, advance=1)
    code.jump()
    code.crazy()
    code.jump_walked(_FIRST_ONES_LINK)
    code.rotate()
    code.jump_walked()
    code.return_walked(_FOLD_SCRATCH_POINTER, advance=1)
    code.jump()
    code.crazy()
    code.jump_walked()
    code.return_walked(_INPUT_MASK_CELL + 1)
    code.jump_walked(_INPUT_MASK_RETURN)
    code.crazy()
    code.jump(_NAVIGATION_RETURN)
    code.jump()
    code.crazy()
    code.jump_walked()
    code.jump_walked()
    code.rotate(_FIRST_ONES_CELL)
    code.jump_walked()
    code.reset()
    code.crazy(_ROTATION_SEED_CELL)
    code.jump()
    code.jump()
    code.crazy(_INPUT_SCRATCH)
    code.read()


def _rotate_input_mask(code: _StartupEmitter) -> None:
    """Follow the walked pointer pair and rotate the input mask."""
    code.jump(_INPUT_MASK_POINTER)
    code.jump_walked()
    code.rotate(_INPUT_MASK_CELL)


def _load_fold_mask(code: _StartupEmitter) -> None:
    """Rotate the all-ones word and follow the prefix return to the input fold."""
    code.jump()
    code.return_walked(_ONES_CELL - 1)
    code.rotate(_ONES_CELL)
    code.jump(_DIGIT_MASK_CELL)
    code.jump(_PREFIX_RETURN)


def _fold_third_group(code: _StartupEmitter) -> None:
    code.return_walked(_INPUT_FOLD_CELL, advance=1)
    code.crazy()
    code.jump_walked()
    code.rotate(_SHADOW_ROTATION_CELL + 1)
    code.jump(_walked_link(_INPUT_SCRATCH_RETURN))
    code.jump_walked()
    code.crazy(_INPUT_SCRATCH)
    code.jump_walked()
    code.rotate(_INPUT_SCRATCH)
    code.jump_walked()
    code.jump(_HIGH_ADDRESS_CELL)
    code.jump_walked()
    code.jump()
    code.rotate()
    code.read()
    code.crazy(_SELECTOR_ROTATION_CELL)
    code.jump()
    code.return_walked(_ONES_CELL - 1)
    code.rotate(_TWOS_CELL)
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.crazy()
    _rotate_input_mask(code)
    code.return_walked(_HIGH_NAVIGATION_LANDING + 1, advance=1)
    code.jump()
    code.rotate(_WALKED_TWOS_CELL)
    code.jump_walked()
    code.crazy()
    code.return_walked(_INPUT_MASK_POINTER, links=2)
    _rotate_input_mask(code)
    code.read()
    code.jump_walked()
    code.crazy(_HIGH_NAVIGATION_CELL)
    code.jump(_NAVIGATION_RETURN)
    code.jump(_FIRST_ONES_CELL)
    code.jump(_PREFIX_RETURN)
    code.crazy()
    code.return_walked(_SELECTOR_ROTATION_CELL, advance=1)
    code.crazy()
    code.jump_walked(_FIRST_READ_CELL - 1)
    code.crazy(_INPUT_FOLD_CELL)
    _rotate_input_mask(code)
    _load_fold_mask(code)
    code.crazy()
    code.jump(_INPUT_MASK_POINTER)
    code.jump_walked()
    code.jump()
    code.crazy(_HIGH_NAVIGATION_CELL)
    code.jump(_NAVIGATION_RETURN)
    code.jump_walked(_FIRST_ONES_RETURN)
    code.crazy()
    code.jump_walked()
    code.rotate(_INPUT_SCRATCH)
    code.jump(_RESET_FIRST_LINK + 1)
    code.jump_walked()
    code.crazy(_SELECTOR_ROTATION_CELL)
    code.read()


def _fold_fourth_group(code: _StartupEmitter) -> None:
    code.jump()
    code.crazy(_INPUT_FOLD_CELL + 1)
    _rotate_input_mask(code)
    code.rotate(_SELECTOR_ROTATION_CELL)
    code.jump()
    code.read()
    code.jump()
    code.crazy()
    code.rotate(_TWOS_CELL)
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.crazy(_INPUT_FOLD_CELL + 1)
    _rotate_input_mask(code)
    code.return_walked(_HIGH_NAVIGATION_LANDING + 1, advance=1)
    code.jump()
    code.rotate(_WALKED_TWOS_CELL)
    code.return_walked(_ONES_CELL - 1, advance=3)
    code.crazy()
    code.read()
    code.crazy(_SUFFIX_READ_CELL - 1)
    code.jump(_INPUT_RETURN_CELL)
    code.jump(_PREFIX_RETURN)
    code.crazy(_INPUT_FOLD_CELL + 1)
    code.return_to_rotation_seed()
    code.crazy(_ONES_CELL - 1)
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.crazy(_INPUT_FOLD_CELL + 1)
    _rotate_input_mask(code)
    _load_fold_mask(code)
    code.crazy(_INPUT_FOLD_CELL + 1)
    code.return_to_rotation_seed()
    code.crazy(_SUFFIX_READ_CELL - 1)
    code.return_walked(_SELECTOR_POINTER_CELL, advance=1)
    code.jump_walked()
    code.crazy()
    code.read(_FIRST_READ_CELL - 1)


def _fold_fifth_group(code: _StartupEmitter) -> None:
    code.jump()
    code.crazy()
    code.jump(_FIFTH_GROUP_SCRATCH)
    code.jump_walked()
    code.read()
    code.jump()
    code.crazy()
    code.return_walked(_SELECTOR_ROTATION_CELL, advance=1, links=3)
    code.rotate()
    code.jump()
    code.return_walked(_ONES_CELL - 1)
    code.crazy()
    code.rotate(_TWOS_CELL)
    code.jump(_PALETTE_POINTER_CELL)
    code.return_walked(_FIRST_READ_CELL)
    code.jump()
    code.crazy()
    code.jump_walked()
    code.return_walked(_WALKED_TWOS_CELL, advance=2)
    code.mix(_WALKED_TWOS_CELL, _SELECTOR_POINTER_CELL + 2)
    code.jump_walked(_FIRST_ONES_CELL - 1)
    code.rotate(_ONES_CELL - 1)
    code.jump()
    code.jump(_PREFIX_RETURN)
    _rotate_input_mask(code)
    code.return_walked(_INPUT_MASK_CELL, advance=3)
    code.rotate()
    code.skip(1)
    code.read()
    code.crazy()
    code.return_walked(_INPUT_MASK_CELL + 1)
    code.crazy()
    code.jump(_FIFTH_GROUP_RETURN)
    code.jump()
    code.return_walked(_SELECTOR_POINTER_CELL)
    code.crazy(_SELECTOR_POINTER_CELL + 2)
    code.jump(_FIRST_ONES_CELL)
    code.jump(_PREFIX_SHADOW)
    code.jump_walked()
    code.return_walked(_INPUT_MASK_CELL + 1)
    code.crazy()
    code.return_walked(_ONES_CELL - 1, advance=1, links=1)
    code.rotate(_DIGIT_MASK_CELL)
    code.jump()
    code.return_walked(_FIRST_READ_CELL)
    code.jump()
    code.crazy()
    code.crazy(_FIFTH_GROUP_SCRATCH)
    code.return_walked(_ONES_CELL - 1, advance=1, links=1)
    code.read(_PALETTE_POINTER_CELL)


def _read_suffix(code: _StartupEmitter) -> None:
    code.crazy()
    code.rotate()
    code.jump()
    code.return_to_rotation_seed()
    code.crazy()
    code.jump(_TWOS_CELL)
    code.return_walked(_FIFTH_GROUP_SCRATCH)
    code.crazy()
    code.return_walked(_ONES_CELL - 1, advance=1, links=1)
    code.crazy()
    code.mix(_TWOS_CELL, _SUFFIX_SCRATCH)
    code.read(_SUFFIX_READ_CELL)


def _fold_input(code: _StartupEmitter) -> None:
    """Fold the seventeen input bits and leave C1620/D139 after the last read."""
    _write_first_read(code)
    _first_digit(code)
    _finish_first_group(code)
    _fold_second_group(code)
    _fold_third_group(code)
    _fold_fourth_group(code)
    _fold_fifth_group(code)
    _read_suffix(code)
