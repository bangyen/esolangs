"""Hub setup and initial dispatch for the packed Malbolge decoder."""

from functools import cache
from itertools import groupby
from typing import NamedTuple

from esolangs.languages.malbolge.descriptor import _PACKED_PREFIX
from esolangs.languages.malbolge.interpreter import _crazy

from .isa import (
    _ALL1,
    _ASCII_BIT_TRITS,
    _DIGIT_RADIX,
    _ENCODING_PERIOD,
    _SOURCE_BYTES,
    _char_for,
    _g,
    _glyph_address,
    _rot,
    _walked_link,
)
from .packed_layout import (
    _BRIDGE_SCRATCH,
    _COLUMN_DISPATCH_CELL,
    _COLUMN_RETURN,
    _COLUMN_TAP_RETURN,
    _DIGIT_MASK_CELL,
    _DIGIT_ROTATION_LINK,
    _FIFTH_GROUP_RETURN,
    _FIFTH_GROUP_SCRATCH,
    _FIRST_DIGIT_ROTATION,
    _FIRST_MIX_RETURN,
    _FIRST_ONES_CELL,
    _FIRST_ONES_LINK,
    _FIRST_ONES_RETURN,
    _FIRST_READ_CELL,
    _FOLD_RETURN,
    _FOLD_RETURN_LINK,
    _FOLD_SCRATCH,
    _FOLD_SCRATCH_POINTER,
    _FOURTH_READ_CELL,
    _GROUP_MIX_CELL,
    _GROUP_MIX_LANDING,
    _GROUP_MIX_RETURN,
    _GROUP_RETURN,
    _HIGH_ADDRESS_CELL,
    _HIGH_NAVIGATION_CELL,
    _HIGH_NAVIGATION_LANDING,
    _INPUT_FOLD_CELL,
    _INPUT_FOLD_SCRATCH,
    _INPUT_MASK_CELL,
    _INPUT_MASK_LANDING,
    _INPUT_MASK_POINTER,
    _INPUT_MASK_READ,
    _INPUT_SCRATCH,
    _INPUT_SCRATCH_RETURN,
    _LONG_HUB,
    _LOOKUP_MASK_CELL,
    _LOOKUP_REJOIN_CELL,
    _LOOKUP_STRIDE,
    _LOWER_EXIT_CELL,
    _LOWER_FOLD_SOURCE,
    _MARKER_HANDOFF_MIX,
    _MARKER_SEED_CELL,
    _MIDDLE_BRIDGE_CELL,
    _MIDDLE_EXIT_CELL,
    _MIDDLE_MASK,
    _MIDDLE_REJOIN_CELL,
    _MIDDLE_SELECTOR_TURNS,
    _NAVIGATION_DESTINATION,
    _NAVIGATION_RETURN,
    _ONE_HUB,
    _ONE_HUB_SEED,
    _ONES_CELL,
    _PALETTE_POINTER_CELL,
    _PREFIX_NEIGHBOR,
    _PREFIX_RETURN,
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
    _SKIP_SPILL_CELL,
    _SPILL_DISPATCH_CELL,
    _SPILL_HUBS,
    _SPILL_JOIN_WORDS,
    _SPILL_SETUP_MIX,
    _SPILL_WORD,
    _STAGED_MASK,
    _SUFFIX_HANDOFF_MIX,
    _SUFFIX_RESTORE_MIX,
    _SUFFIX_SAVE_CELL,
    _SUFFIX_SCRATCH,
    _TWOS_CELL,
    _TWOS_RETURN,
    _UPPER_FOLD_SOURCE,
    _WALKED_TWOS_CELL,
    _ZERO_CELL,
    _register_before_return,
    _rotate_word,
)
from .route_emitter import _KnownRoute, _StartupEmitter
from .startup_input import _fold_input

# Reset leaves two forward steps before the first selector jump.
_FIRST_INPUT_LANDING = _SELECTOR_ROTATION_CELL - 2


def _save_suffix_and_readout(code: _StartupEmitter) -> None:
    code.crazy()
    code.crazy(_SUFFIX_SAVE_CELL)
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.return_to_rotation_seed()
    code.crazy(_SUFFIX_SCRATCH)
    code.return_walked(_INPUT_MASK_CELL, advance=1, links=2)
    code.jump()
    code.crazy(_SUFFIX_HANDOFF_MIX)
    code.return_walked(_ROTATION_SEED_CELL)
    code.crazy(_SUFFIX_SCRATCH)
    code.crazy(_SUFFIX_RESTORE_MIX)
    code.crazy(_SUFFIX_SAVE_CELL)
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.return_to_rotation_seed()
    code.rotate()
    code.rotate()
    code.jump()
    code.jump(_PREFIX_NEIGHBOR)
    code.jump_walked()
    code.jump(_FIRST_MIX_RETURN)
    code.crazy()
    code.jump(_NAVIGATION_DESTINATION + 1)
    code.jump()
    code.rotate()
    code.jump(_NAVIGATION_DESTINATION + 1)
    code.crazy(_DIGIT_MASK_CELL)
    code.jump()
    code.return_walked(_INPUT_MASK_CELL, advance=2, links=1)
    code.jump()
    code.crazy()
    code.crazy()
    code.return_to_staged_word()
    code.crazy(_LOWER_FOLD_SOURCE)
    code.return_to_staged_word()
    code.crazy(_SPILL_WORD)
    code.walk(_SPILL_JOIN_WORDS[1])


def _seed_address_rotations(code: _StartupEmitter) -> None:
    """Set the rotation seed before the paired rotations at C1959."""
    code.jump()
    code.return_walked(_ROTATION_SEED_CELL)
    code.crazy(_UPPER_FOLD_SOURCE)
    code.crazy(_FOLD_SCRATCH + 1)
    code.rotate(_MIDDLE_REJOIN_CELL)
    code.mix(_MIDDLE_BRIDGE_CELL, _LOOKUP_MASK_CELL)
    code.mix(_REJOIN_SEED_CELL, _LOOKUP_REJOIN_CELL)
    code.rotate(_SPILL_SETUP_MIX)
    code.rotate(_SKIP_SPILL_CELL)
    code.rotate(_LOWER_FOLD_SOURCE)
    code.return_to_staged_word()
    code.rotate()
    code.walk(_UPPER_FOLD_SOURCE)


def _rotate_address_pair(code: _StartupEmitter) -> None:
    for _ in range(3):
        code.rotate(_UPPER_FOLD_SOURCE)
        code.jump()
        code.return_to_rotation_seed()
        code.rotate()


def _apply_residue_mask(code: _StartupEmitter) -> None:
    """Stage the accumulator, negate through all-twos, then reload all-ones."""

    def stage() -> None:
        code.jump()
        code.crazy(_STAGED_MASK)

    stage()
    code.return_to_staged_word()
    code.rotate(_TWOS_CELL)
    code.jump(_PALETTE_POINTER_CELL)
    code.return_walked(_INPUT_MASK_CELL, advance=2, links=1)
    stage()
    code.jump(_STAGED_MASK + 2)
    code.jump_walked()
    code.jump_walked()
    code.rotate()
    code.jump_walked()
    code.return_walked(_RESIDUE_MASK_CELL)


def _fill_hub(code: _StartupEmitter, mask: int, *, before: int | None = None) -> None:
    stop = mask.bit_length() if before is None else before
    for cell in range(code.pointer, stop):
        if mask >> cell & 1:
            code.crazy(cell)


def _fill_one_hub(code: _StartupEmitter, mask: int) -> None:
    """Skip the gaps via reset operands and the primed all-ones cell."""
    _fill_hub(code, mask & -mask)
    code.jump_walked()
    code.jump()
    code.jump_walked()
    # Fill through the last selected cell before each jump resumes the walk.
    _fill_hub(code, mask, before=code.landing(_PREFIX_RETURN))
    code.jump()
    code.jump()
    resume = _SELECTOR_POINTER_CELL
    _fill_hub(code, mask, before=resume)
    code.jump_walked()
    code.return_walked(resume)
    _fill_hub(code, mask)


def _stage_residue_word(code: _StartupEmitter) -> None:
    """Stage the accumulator in D203 and return to the address registers."""
    code.return_walked(_INPUT_MASK_POINTER)
    code.jump()
    code.jump_walked()
    code.jump(_INPUT_MASK_CELL)
    code.crazy(_STAGED_MASK)
    code.return_to_staged_word()
    code.jump()


def _finish_address_rotations(code: _StartupEmitter) -> None:
    """Continue at C1992 after the paired rotations."""
    code.jump(_PALETTE_POINTER_CELL)
    code.jump_walked()
    code.return_walked(_ROTATION_SEED_CELL)
    code.rotate()
    code.mix(_TWOS_CELL, _SUFFIX_SCRATCH)
    code.crazy(_SUFFIX_SAVE_CELL)
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.return_to_rotation_seed()
    code.jump()
    code.rotate(_MIDDLE_REJOIN_CELL)
    code.rotate(_MIDDLE_BRIDGE_CELL)
    code.mix(_REJOIN_SEED_CELL, _LOOKUP_REJOIN_CELL)
    code.rotate(_SPILL_SETUP_MIX)
    code.rotate(_SKIP_SPILL_CELL)
    code.rotate()
    code.jump_walked()
    code.jump_walked()
    code.crazy(_GROUP_MIX_RETURN)
    code.jump_walked()
    code.rotate(_GROUP_MIX_RETURN)
    code.return_walked(_INPUT_MASK_POINTER)
    code.jump()
    code.return_walked(_WALKED_TWOS_CELL, advance=1, links=1)
    code.rotate()
    code.jump_walked()
    code.return_walked(_GROUP_MIX_RETURN, advance=1)
    code.crazy()
    code.jump(_INPUT_MASK_LANDING)
    code.return_walked(_walked_link(_FIRST_READ_CELL), advance=1)
    code.jump_walked()
    code.return_walked(_GROUP_MIX_RETURN, advance=1)
    code.rotate()
    code.jump_walked()
    code.rotate(_GROUP_MIX_RETURN)
    code.jump_walked()
    code.rotate(_GROUP_MIX_RETURN)
    _stage_residue_word(code)
    code.rotate(_MIDDLE_REJOIN_CELL)
    code.mix(_MIDDLE_BRIDGE_CELL, _MIDDLE_EXIT_CELL)
    code.crazy(_SPILL_SETUP_MIX)
    code.rotate(_SKIP_SPILL_CELL)
    code.rotate()
    code.jump_walked()
    code.jump_walked()
    code.crazy(_GROUP_MIX_RETURN)
    code.return_walked(_INPUT_MASK_POINTER)
    code.jump()
    code.jump_walked()
    code.walk(_INPUT_MASK_CELL)


def _stage_address_residues(code: _StartupEmitter) -> None:
    """Stage the next residue mask between the passes at C2177 and C2293."""
    code.jump()
    code.jump(_GROUP_RETURN)
    code.crazy()
    _stage_residue_word(code)
    code.rotate(_MIDDLE_BRIDGE_CELL)
    code.rotate(_REJOIN_SEED_CELL)
    code.mix(_MIDDLE_EXIT_CELL, _SKIP_SPILL_CELL)
    code.rotate()
    code.jump_walked()
    code.return_walked(_RESIDUE_MASK_CELL, advance=1)
    code.crazy()
    code.return_walked(_RESIDUE_MASK_CELL)
    code.rotate()
    code.jump()
    code.return_walked(_WALKED_TWOS_CELL, advance=2)
    code.rotate()
    code.return_walked(_RESIDUE_MASK_CELL, advance=1, links=3)
    code.crazy()
    code.return_walked(_RESIDUE_MASK_CELL)
    code.rotate()
    code.return_walked(_RESIDUE_MASK_CELL)
    code.rotate()
    code.jump()
    code.jump_walked()
    code.jump()
    code.walk(_INPUT_MASK_CELL)


def _reload_residue_mask(code: _StartupEmitter) -> None:
    """Reload the mask between the passes at C2293 and C2325."""
    code.crazy(_RESIDUE_MASK_CELL)
    code.jump()
    code.jump_walked()
    code.jump()
    code.walk(_INPUT_MASK_CELL)


def _prime_pointer(
    code: _StartupEmitter,
    *returns: int,
    at: int | None = None,
    follow: int = 0,
) -> None:
    """Apply the mask twice with the intervening pointer return."""
    cell = code.pointer if at is None else at

    def approach(target: int) -> None:
        while code.pointer > target:
            previous = code.pointer
            code.jump()
            assert code.pointer < previous

    assert code.accumulator == _ALL1
    code.crazy(cell)
    for operand in returns:
        approach(operand)
        code.jump(operand)
    for _ in range(follow):
        code.jump()
    approach(cell)
    code.crazy(cell)
    assert code.memory[cell] == code.accumulator == _ALL1


def _prime_to_return(
    code: _StartupEmitter, count: int, *returns: int, follow: int = 0
) -> None:
    """Prime consecutive cells through the shared return immediately after them."""
    shared = code.pointer + count
    for _ in range(count):
        _prime_pointer(code, shared, *returns, follow=follow)


def _prime_hub_operands(code: _StartupEmitter) -> None:
    """Prime the low pointer cells before the three hub fills."""
    _prime_pointer(code, _INPUT_SCRATCH_RETURN)
    code.jump()
    code.jump_walked()
    _prime_pointer(code, _FOLD_RETURN)
    code.jump(_FOLD_RETURN)
    _prime_pointer(code, _walked_link(_MIDDLE_MASK), _FOLD_RETURN)
    code.jump_walked()
    _prime_pointer(code, _FOLD_RETURN, _FOLD_RETURN_LINK + 1)
    code.return_walked(_GROUP_RETURN)
    code.skip(1)
    _prime_to_return(code, 2)
    code.return_walked(_FIRST_ONES_RETURN, advance=1)
    code.jump_walked()
    _prime_pointer(code)
    _prime_pointer(code, at=_RESET_FIRST_LINK + 1)
    code.walk(_DIGIT_ROTATION_LINK)
    _prime_to_return(code, 2, _walked_link(_DIGIT_ROTATION_LINK))
    code.jump()
    code.return_walked(_FOLD_SCRATCH_POINTER)
    code.skip(1)
    _prime_to_return(code, 3)
    _prime_pointer(code, _INPUT_MASK_POINTER, _SHADOW_ROTATION_CELL - 1)
    _prime_pointer(code, _GROUP_RETURN, at=_g(_FIFTH_GROUP_SCRATCH) + 1)
    code.jump(_INPUT_MASK_LANDING)
    code.jump()
    _prime_pointer(code, _FIRST_DIGIT_ROTATION + 1)
    selector_link = _walked_link(_SELECTOR_POINTER_CELL)
    selector_return = _SELECTOR_POINTER_CELL + 1
    selector_tail = _g(selector_return) + 2
    _prime_pointer(code, selector_return, selector_tail, _walked_link(code.pointer))
    _prime_pointer(code, at=_NAVIGATION_DESTINATION, follow=1)
    _prime_pointer(code, _FIRST_MIX_RETURN)
    code.walk(_FIRST_MIX_RETURN)
    _prime_to_return(code, 3)
    _prime_pointer(code)
    _prime_pointer(
        code, _walked_link(selector_link - 1), selector_link, selector_return
    )
    code.jump()
    _prime_pointer(code, selector_link, selector_return, selector_tail)
    code.jump()
    _prime_pointer(code, _FIFTH_GROUP_RETURN, at=_g(_ONES_CELL - 1) + 1)
    code.jump_walked()
    _prime_pointer(code, _FIRST_READ_CELL, at=_FIFTH_GROUP_RETURN)
    code.skip(1)
    for _ in range(3):
        _prime_pointer(code, selector_link)
    code.walk(_GROUP_MIX_LANDING)
    for _ in range(2):
        _prime_pointer(
            code, _g(_INPUT_FOLD_CELL + 1) + 1, _walked_link(_GROUP_MIX_LANDING - 1)
        )
    code.jump_walked()
    _prime_pointer(
        code, _INPUT_MASK_CELL, _register_before_return(_INPUT_MASK_LANDING - 1) + 1
    )
    _prime_pointer(
        code, _FIFTH_GROUP_RETURN, _INPUT_MASK_POINTER, at=_INPUT_MASK_CELL + 1
    )
    code.jump_walked()
    shadow_link = _SHADOW_ROTATION_CELL - 1
    _prime_pointer(
        code,
        _HIGH_NAVIGATION_CELL + 1,
        shadow_link,
        _g(shadow_link) + 2,
        at=_HIGH_NAVIGATION_LANDING + 1,
    )
    code.jump_walked(_HIGH_NAVIGATION_CELL + 1)
    code.jump_walked()
    _prime_pointer(code, _walked_link(_ROTATION_SEED_CELL), follow=1)
    _prime_pointer(code, at=_FOLD_RETURN, follow=2)
    _prime_pointer(code, _FOURTH_READ_CELL, _walked_link(_HIGH_ADDRESS_CELL), follow=1)
    code.return_walked(_ONES_CELL - 1)
    _prime_pointer(code, _PALETTE_POINTER_CELL, _MIDDLE_MASK)
    code.jump()
    code.jump(_PREFIX_RETURN)
    _prime_pointer(code, _INPUT_MASK_POINTER + 1, follow=1)
    _prime_pointer(code, _INPUT_MASK_POINTER + 1, at=_INPUT_MASK_POINTER, follow=1)
    _prime_to_return(code, 2, follow=1)
    _prime_pointer(code, at=_HIGH_NAVIGATION_CELL + 1, follow=2)
    code.crazy()
    code.jump_walked()
    code.jump()
    code.jump(_WALKED_TWOS_CELL)
    code.jump_walked()
    code.jump(_HIGH_ADDRESS_CELL)
    code.crazy(_NAVIGATION_RETURN)
    code.jump_walked()
    _prime_pointer(code, selector_link, selector_return, selector_tail)
    code.jump_walked()
    _prime_pointer(code, _SHADOW_ROTATION_CELL + 2, at=_g(_INPUT_FOLD_CELL + 1) + 1)
    _prime_pointer(code, at=_SHADOW_ROTATION_CELL + 1)
    _prime_pointer(
        code, _walked_link(_TWOS_RETURN), _walked_link(_ROTATION_SEED_CELL), follow=1
    )
    code.return_walked(_SELECTOR_POINTER_CELL, advance=1, links=1)
    _prime_pointer(
        code,
        _NAVIGATION_DESTINATION,
        _PREFIX_SHADOW,
        _INPUT_FOLD_SCRATCH + 1,
        selector_link,
        at=_SELECTOR_POINTER_CELL + 1,
    )
    code.jump(_NAVIGATION_DESTINATION)
    code.jump(_PREFIX_RETURN)
    code.jump_walked(_g(_HIGH_ADDRESS_CELL) + 1)
    _prime_pointer(
        code, _walked_link(_HIGH_ADDRESS_CELL), at=_FOURTH_READ_CELL - 1, follow=1
    )
    code.crazy()
    code.return_walked(_INPUT_MASK_POINTER, advance=2, links=1)
    code.walk(_g(_HIGH_ADDRESS_CELL) + 1)


def _prepare_short_hub(code: _StartupEmitter) -> None:
    code.jump_walked()
    code.crazy(_FOURTH_READ_CELL)
    code.crazy()
    code.return_walked(_FIRST_READ_CELL - 1)
    code.return_walked(_GROUP_MIX_CELL)
    code.return_walked(_GROUP_RETURN)
    code.crazy()
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.return_to_rotation_seed()
    code.jump()
    code.mix(_MIDDLE_BRIDGE_CELL, _LOOKUP_MASK_CELL)
    code.rotate()
    code.rotate()
    code.rotate(_ZERO_CELL)
    code.return_walked(_ROTATION_SEED_CELL, advance=3, links=1)
    code.crazy(_COLUMN_DISPATCH_CELL)
    code.mix(_MARKER_HANDOFF_MIX + 1, _ONE_HUB_SEED)
    code.return_walked(_ONES_CELL - 1, links=1)
    code.mix(_TWOS_CELL, _COLUMN_DISPATCH_CELL)
    code.jump_walked()
    code.rotate(_WALKED_TWOS_CELL)
    code.jump(_SELECTOR_POINTER_CELL + 1)
    code.jump(_PREFIX_RETURN)
    code.return_to_rotation_seed()
    code.jump()
    code.crazy(_ONE_HUB_SEED)
    code.crazy(_SPILL_SETUP_MIX)
    code.crazy(_SKIP_SPILL_CELL)
    code.return_walked(_ROTATION_SEED_CELL, advance=3, links=1)
    code.rotate(_MARKER_SEED_CELL)
    code.return_walked(_ROTATION_SEED_CELL)
    code.crazy(_READOUT_POINTER_CELL)
    code.rotate(_MARKER_SEED_CELL)
    code.return_walked(_ROTATION_SEED_CELL)
    code.rotate(_MARKER_SEED_CELL)
    code.rotate(_COLUMN_DISPATCH_CELL)
    code.return_walked(_ROTATION_SEED_CELL - 1)
    code.crazy(_READOUT_REGISTER)
    code.mix(_COLUMN_DISPATCH_CELL, _MIDDLE_REJOIN_CELL)
    code.jump_walked()
    code.rotate(_MARKER_SEED_CELL)
    code.rotate(_COLUMN_DISPATCH_CELL)
    code.return_walked(_FIRST_ONES_LINK, advance=1)
    code.jump_walked()
    code.jump_walked(_FIRST_ONES_RETURN)


def _prepare_one_hub(code: _StartupEmitter) -> None:
    """Continue after the short-hub fill and prepare the fill at C3627."""
    code.jump(_ONES_CELL - 1)
    code.jump(_PREFIX_NEIGHBOR)
    code.jump_walked()
    code.jump_walked(_FIRST_ONES_RETURN)
    code.mix(_DIGIT_ROTATION_LINK, _FIRST_DIGIT_ROTATION)
    code.jump()
    code.jump_cold("v", via=_SHORT_HUB + 2)
    code.rotate(_COLUMN_TAP_RETURN + 2)
    code.jump(_ROTATION_SEED_CELL - 1)
    code.crazy()
    code.mix(_FOLD_RETURN_LINK, _walked_link(_DIGIT_ROTATION_LINK))
    code.jump()
    code.return_walked(_INPUT_MASK_LANDING)
    code.mix(_INPUT_MASK_LANDING, _INPUT_MASK_READ)
    code.jump_walked()
    code.mix(_HIGH_NAVIGATION_CELL + 1, _NAVIGATION_RETURN)
    code.jump_walked()
    code.rotate()
    code.jump_walked()
    code.crazy()
    code.jump_walked()
    code.return_walked(_INPUT_MASK_POINTER)
    code.mix(_INPUT_MASK_POINTER, _INPUT_MASK_POINTER + 1)
    code.jump_walked(_g(_HIGH_ADDRESS_CELL) + 1)
    code.mix(_FOLD_RETURN, _FOLD_RETURN + 1)
    code.jump()
    code.mix(_COLUMN_TAP_RETURN + 2, _ROTATION_SEED_CELL - 2)
    code.jump(_ROTATION_SEED_CELL)
    code.crazy(_LOWER_EXIT_CELL)
    code.crazy(_MIDDLE_BRIDGE_CELL)
    code.rotate(_LOOKUP_MASK_CELL)
    code.rotate()
    code.rotate()
    code.return_walked(_RESIDUE_MASK_CELL - 1)
    code.jump(_HIGH_ADDRESS_CELL)
    code.return_to_rotation_seed()
    code.jump()
    code.mix(_LOWER_EXIT_CELL, _BRIDGE_SCRATCH)
    code.rotate(_REJOIN_SEED_CELL)
    code.mix(_MIDDLE_EXIT_CELL, _LOOKUP_REJOIN_CELL)
    code.rotate(_ONE_HUB_SEED)
    code.mix(_SPILL_SETUP_MIX, _SKIP_SPILL_CELL)
    code.return_walked(_ROTATION_SEED_CELL, advance=3, links=1)
    code.jump()
    code.mix(_LOWER_EXIT_CELL, _MIDDLE_BRIDGE_CELL)
    code.crazy(_MIDDLE_EXIT_CELL)
    code.rotate()
    code.rotate(_ONE_HUB_SEED)
    code.jump_walked(_SPILL_SETUP_MIX - 1)
    code.jump_walked(_walked_link(_ROTATION_SEED_CELL))
    code.jump()
    code.crazy(_MIDDLE_BRIDGE_CELL)
    code.crazy(_LOOKUP_MASK_CELL)
    code.rotate()
    code.rotate()
    code.rotate()
    code.rotate(_ONE_HUB_SEED)
    code.jump_walked()
    code.jump()
    code.jump(_PREFIX_NEIGHBOR)
    code.jump_walked()
    code.jump_walked(_FIRST_ONES_RETURN)


def _prepare_long_hub(code: _StartupEmitter) -> None:
    """Continue after the one-hub fill and prepare the fill at C3949."""
    code.jump(_TWOS_CELL)
    code.jump_walked()
    code.rotate(_RESIDUE_MASK_CELL)
    code.jump()
    code.jump_walked()
    code.crazy()
    code.mix(_FOLD_RETURN, _FOURTH_READ_CELL)
    code.rotate()
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.jump()
    code.jump_cold("o", via=_ONE_HUB)
    code.crazy(_HIGH_NAVIGATION_LANDING + 1)
    code.mix(_HIGH_NAVIGATION_CELL + 1, _GROUP_MIX_CELL - 1)
    code.rotate(_GROUP_MIX_RETURN)
    code.return_walked(_walked_link(_FIFTH_GROUP_SCRATCH))
    code.jump_walked()
    code.crazy(_FIFTH_GROUP_RETURN)
    code.mix(_GROUP_MIX_LANDING, _g(_INPUT_FOLD_CELL + 1) + 1)
    code.rotate(_SHADOW_ROTATION_CELL + 2)
    code.jump(_g(_FIFTH_GROUP_RETURN) + 1)
    code.return_walked(_SELECTOR_POINTER_CELL + 1, advance=1)
    code.crazy()
    code.mix(_FIRST_ONES_CELL, _COLUMN_TAP_RETURN)
    code.crazy(_READOUT_REGISTER)
    code.crazy(_BRIDGE_SCRATCH)
    code.rotate(_LOOKUP_MASK_CELL)
    code.rotate()
    code.mix(_MIDDLE_EXIT_CELL, _SKIP_SPILL_CELL)
    code.rotate()
    code.return_walked(_ROTATION_SEED_CELL, advance=3, links=1)
    code.jump()
    code.crazy(_SPILL_DISPATCH_CELL)
    code.jump_walked()
    code.jump_walked()
    code.rotate(_TWOS_CELL)
    code.jump(_PALETTE_POINTER_CELL)
    code.jump_walked()
    code.return_walked(_ROTATION_SEED_CELL)
    code.jump()
    code.crazy(_SPILL_DISPATCH_CELL)
    code.jump_walked()
    code.jump_walked()
    code.jump()
    code.crazy(_LOWER_EXIT_CELL)
    code.crazy()
    code.rotate(_SPILL_DISPATCH_CELL)
    code.jump_walked()
    code.jump_walked()
    code.crazy(_READOUT_REGISTER)
    code.rotate(_SPILL_DISPATCH_CELL)
    code.jump_walked()
    code.jump_walked()
    code.jump()
    code.rotate(_SPILL_DISPATCH_CELL)
    code.jump_walked()
    code.jump_walked()
    code.jump(_ONES_CELL - 1)
    code.jump_cold("*", via=_ONE_HUB + 2)


def _enter_dispatch(code: _StartupEmitter) -> None:
    """Continue after the long-hub fill and emit the jump at C4242."""
    ones = _ONES_CELL
    dispatch = _MARKER_SEED_CELL
    code.rotate(dispatch)
    code.rotate(_READOUT_REGISTER)
    code.rotate(_MARKER_HANDOFF_MIX)
    code.return_walked(_GROUP_RETURN)
    code.crazy()
    code.jump_walked(_FIRST_ONES_LINK)
    code.rotate()
    code.jump_walked()
    code.crazy(_DIGIT_ROTATION_LINK)
    code.return_walked(_ROTATION_SEED_CELL)
    code.rotate(ones)
    code.jump(_PALETTE_POINTER_CELL)
    code.return_walked(_FIRST_READ_CELL)
    code.crazy(_GROUP_MIX_LANDING)
    code.jump()
    code.jump_cold("i", via=_SHORT_HUB + 1)
    code.return_walked(_ROTATION_SEED_CELL)
    code.rotate(ones)
    code.jump()
    code.return_walked(_INPUT_FOLD_CELL)
    code.crazy(_INPUT_MASK_POINTER)
    code.return_to_rotation_seed()
    code.rotate(ones)
    code.jump(_PALETTE_POINTER_CELL)
    code.return_to_all_twos()
    code.crazy(_NAVIGATION_DESTINATION)
    code.rotate(_FIRST_ONES_CELL)
    code.jump_walked()
    code.jump_walked(_RESET_FIRST_LINK)
    code.crazy(_GROUP_MIX_CELL)
    code.jump()
    code.jump_cold("i", via=_LONG_HUB + 1)
    code.reset()
    code.rotate(ones)
    code.jump(_PALETTE_POINTER_CELL)
    code.jump_walked()
    code.return_walked(_ROTATION_SEED_CELL)
    code.jump()
    code.jump_walked()
    code.crazy(_SHADOW_ROTATION_CELL + 2)
    code.return_walked(_SELECTOR_POINTER_CELL, advance=1, links=1)
    code.mix(_FIRST_ONES_CELL, _COLUMN_TAP_RETURN + 2)
    code.rotate(dispatch)
    code.return_walked(_FIRST_READ_CELL, links=1)
    code.jump()
    code.jump_cold("i", via=_SHORT_HUB + 1)
    code.return_walked(_ROTATION_SEED_CELL)
    code.jump_code(dispatch)


def _write_reset_seed(source: bytearray) -> int:
    """Build the reset constants and return the PC after the first pointer jump."""
    pc = 0

    def place(op: str, glyph: int) -> None:
        nonlocal pc
        pc = _glyph_address(op, glyph, pc)
        source[pc] = glyph
        pc += 1

    # The first operand sets the high trit. The second fills the lower trits
    # with twos. Applying that same mask to itself gives the all-ones word.
    high_place = 3 ** (_ASCII_BIT_TRITS - 1)
    place("p", 2 * high_place + 1)
    place("p", 2 * high_place - 1)
    source[_RESET_ONES_CELL] = _char_for("p", _RESET_ONES_CELL)
    # Both seeds rotate to the same low quotient with opposite high trits.
    source[_RESET_ROTATED_CELL] = _char_for("*", _RESET_ROTATED_CELL)
    pc = _RESET_ROTATED_CELL + 1
    place("*", ord("0"))
    # Keep the printable prefix 11 in ternary and clear the next trit.
    # A low digit 22 leaves just that digit in A. The adjacent glyph
    # makes A all ones except for its low 2, which digit 10 clears.
    prefix = _SOURCE_BYTES[-1] // high_place * high_place
    place("p", _SOURCE_BYTES[-1])
    place("p", prefix + _DIGIT_RADIX - 1)
    place("p", _char_for("p", pc))
    place("p", prefix + 3)
    place("j", _FIRST_INPUT_LANDING - 1)
    return pc


class _Startup(NamedTuple):
    prefix: bytes
    hub_masks: dict[int, int]
    memory: dict[int, int | None]
    accumulator: int | None

    def marker_route(self) -> _KnownRoute:
        return _KnownRoute(
            _MARKER_SEED_CELL + 1, self.hub_masks, self.memory.copy(), self.accumulator
        )

    def routes_to(self, cell: int, hub: int) -> bool:
        return bool(self.hub_masks[hub] >> cell & 1)


def _primed_hubs(code: _StartupEmitter) -> dict[int, int]:
    """Classify all-ones operands by their position in the three hub fills."""
    period = _ENCODING_PERIOD // 2
    # The two halves of the printable alphabet share hub labels. Advancing
    # the third ternary place visits consecutive members of each primed group.
    stride = 3**3
    cells = range(_SOURCE_BYTES.start, _SOURCE_BYTES.stop + 1)
    primed = {
        cell
        for cell in cells
        if cell != _FIRST_ONES_CELL and code.memory.get(cell) == _ALL1
    }
    # Start in the gap left by the first input's all-ones operand.
    orbit = ((_FIRST_ONES_CELL + i * stride) % period for i in range(period))
    residues = {cell % period for cell in primed}
    entries = {
        _INPUT_SCRATCH % period: _SHORT_HUB,
        _GROUP_RETURN % period: _LONG_HUB,
        (_g(_COLUMN_RETURN) + 1) % period: _ONE_HUB,
    }
    masks = {}
    for occupied, run in groupby(orbit, key=residues.__contains__):
        if occupied:
            group = set(run)
            (entry,) = entries.keys() & group
            masks[entries[entry]] = sum(
                1 << cell for cell in primed if cell % period in group
            )
    return masks


@cache
def _startup() -> _Startup:
    """Assemble the prefix and retain its initialized operands and code pointers."""
    source = bytearray(_char_for("o", pc) for pc in range(_PACKED_PREFIX))
    start = _write_reset_seed(source)
    code = _StartupEmitter(source, start, _FIRST_INPUT_LANDING)
    # The high hubs are cold NOPs until the marker handoff writes them.
    code.memory.update((hub, _char_for("o", hub)) for hub in _SPILL_HUBS)
    _fold_input(code)
    _save_suffix_and_readout(code)
    _seed_address_rotations(code)
    _rotate_address_pair(code)
    _finish_address_rotations(code)
    _apply_residue_mask(code)
    _stage_address_residues(code)
    _apply_residue_mask(code)
    _reload_residue_mask(code)
    _apply_residue_mask(code)
    _prime_hub_operands(code)
    _prepare_short_hub(code)
    masks = _primed_hubs(code)
    _fill_hub(code, masks[_SHORT_HUB])
    _prepare_one_hub(code)
    _fill_one_hub(code, masks[_ONE_HUB])
    _prepare_long_hub(code)
    _fill_hub(code, masks[_LONG_HUB])
    _enter_dispatch(code)
    code.write(source, start, _PACKED_PREFIX)

    return _Startup(
        bytes(source),
        masks,
        code.memory,
        code.accumulator,
    )


def _write_startup(source: bytearray, palette: range) -> None:
    startup = _startup()
    source[: len(startup.prefix)] = startup.prefix
    # Printable operands descend cyclically twice for the suffix dispatch.
    for address in palette:
        source[address] = _char_for("v", address)

    # The shadow jumps through this cold glyph to the walked link for
    # the high-address cell. The adjacent palette path mixes the same word.
    glyph = _walked_link(_HIGH_ADDRESS_CELL) - 1
    source[_glyph_address("p", glyph, _PACKED_PREFIX)] = glyph


def _unaligned_lookup_origin() -> int:
    """Follow the zero-glyph case through the lower and middle folds."""
    mask = _startup().memory[_LOOKUP_MASK_CELL]
    assert mask is not None
    # Rotating the zero glyph into all-ones leaves all-ones on the lower fold.
    lower = _crazy(_rot(mask), _ALL1)
    middle = _crazy(_rot(_SHORT_HUB - 1), _rotate_word(lower, _MIDDLE_SELECTOR_TURNS))
    return _crazy(middle, _ALL1) + 1


_LOOKUP_BASELINE = _unaligned_lookup_origin()
# Put the saved operand in the middle lane, leaving one output lane on either side.
_LOOKUP_OPERAND_OFFSET = (_LOOKUP_STRIDE // 2 - _LOOKUP_BASELINE) % _LOOKUP_STRIDE
_LOOKUP_ORIGIN = _LOOKUP_BASELINE + _LOOKUP_OPERAND_OFFSET
