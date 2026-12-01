"""Shared addresses of the packed decoder's code and operand regions."""

from esolangs.languages.malbolge.interpreter import _XLAT2, _crazy

from .isa import (
    _ALL1,
    _ALL2,
    _ASCII_BIT_TRITS,
    _DIGIT_RADIX,
    _ENCODING_PERIOD,
    _SOURCE_BYTES,
    _SOURCE_TRITS,
    _TRITS_PER_DIGIT,
    _WORD_TRITS,
    _WORDS,
    _char_for,
    _g,
    _glyph_address,
    _progression,
    _rot,
    _walked_link,
)

# The three encrypted return operands immediately follow the all-ones cell.
_PREFIX_RETURN = _ALL1 + 1
_PREFIX_NEIGHBOR = _PREFIX_RETURN + 1
_PREFIX_SHADOW = _PREFIX_NEIGHBOR + 1
_ENCRYPTED_PREFIX_WORDS = range(_ALL1, _PREFIX_SHADOW + 1)
# The cold prefix return reaches the first of two input-fold words.
# Two walked jumps through their neighboring pointer land just before the mask.
_INPUT_FOLD_CELL = _char_for("o", _PREFIX_RETURN) + 1
_INPUT_MASK_POINTER = _INPUT_FOLD_CELL + 2
_INPUT_MASK_LINK = _g(_INPUT_MASK_POINTER) + 1
_INPUT_MASK_LANDING = _g(_INPUT_MASK_LINK) + 1
_INPUT_MASK_CELL = _INPUT_MASK_LANDING + 1
_INPUT_MASK_READ = _INPUT_MASK_CELL + 1
_INPUT_MASK_RETURN = _INPUT_MASK_READ + 1
# The fifth input group reads at the return and mixes the next word.
_FIFTH_GROUP_SCRATCH = _INPUT_MASK_RETURN + 1
_FIFTH_GROUP_RETURN = _FIFTH_GROUP_SCRATCH + 1
# The first read's walked glyph points just beyond the input mask. Rotating
# the first digit seed leaves D on the first of two walked links to that read.
_FIRST_READ_CELL = _walked_link(_INPUT_MASK_READ)
_FIRST_DIGIT_ROTATION = _walked_link(_walked_link(_FIRST_READ_CELL)) - 1
_SPILL_SELECTOR = _ENCRYPTED_PREFIX_WORDS.stop

# Working words the startup prepares for the three spill folds.
_ONES_CELL = _SOURCE_BYTES.stop + 1
_TWOS_CELL = _ONES_CELL + 1
# After the printable region the reset mixes the all-ones seed, then
# rotates the first of its two ASCII operands.
_RESET_ONES_CELL = _glyph_address("p", 3**_ASCII_BIT_TRITS - 1, _ONES_CELL)
_RESET_ROTATED_CELL = _glyph_address("*", ord("0") + 2, _RESET_ONES_CELL + 1)
# After the first digit rotation, one forward step reaches the walked
# return to all-twos. The zero mix skips one cell before jumping to it.
_TWOS_RETURN = _FIRST_DIGIT_ROTATION + 2
_WALKED_TWOS_CELL = _g(_TWOS_RETURN) + 1
_ZERO_CELL = _progression(_TWOS_RETURN - 1, _ONES_CELL, _WORDS).start - 2
_SELECTOR_POINTER_CELL = _WALKED_TWOS_CELL + 1
_SELECTOR_ROTATION_CELL = _g(_SELECTOR_POINTER_CELL) + 1
# The first selector jump follows its walked glyph to the tap mask.
_TAP_MASK_CELL = _g(_SELECTOR_ROTATION_CELL) + 1
# After the sixth read, startup jumps through the tap mask's neighbor and steps
# once to mix the rotation seed.
_RESET_SECOND_LINK = _TAP_MASK_CELL + 1
_ROTATION_SEED_CELL = _g(_RESET_SECOND_LINK) + 2


# The prologue jumps through the cell before the first digit rotation,
# then through its walked destination to build all-ones.
_DIGIT_ROTATION_LINK = _FIRST_DIGIT_ROTATION - 1
_FIRST_ONES_LINK = _g(_DIGIT_ROTATION_LINK) + 1
_FIRST_ONES_CELL = _g(_FIRST_ONES_LINK) + 1
_FIRST_ONES_RETURN = _FIRST_ONES_CELL + 1
# Startup skips a cell after the first mix. The fifth fold reaches that
# same return by jumping through the neighbor of its navigation destination.
_FIRST_MIX_RETURN = _FIRST_ONES_RETURN + 1
# The fifth read advances to the scratch word also reached by that return.
_INPUT_SCRATCH = _g(_FIRST_ONES_RETURN) + 1
_INPUT_SCRATCH_RETURN = _INPUT_SCRATCH + 1
# Reset follows two links to the rotation seed's predecessor. The sixth
# read steps past the second link to the pointer to its fold scratch.
_RESET_FIRST_LINK = _walked_link(_RESET_SECOND_LINK)
_FOLD_SCRATCH_POINTER = _RESET_SECOND_LINK + 1
_INPUT_FOLD_SCRATCH = _g(_FOLD_SCRATCH_POINTER) + 1
# Shorter guard walks fail to generate the 17-input table from seed 821.
_LOOKUP_OPERAND_OFFSET = 8
# After the palette rotation, move the entire glyph just below the top
# trit, into the lower mask's uninterrupted band of twos.
_LOWER_SELECTOR_TURNS = _SOURCE_TRITS
# Leave the low trit for the lookup lane and account for the palette rotation.
_LOOKUP_LANE_TRITS = 1
_MIDDLE_SELECTOR_TURNS = _WORD_TRITS - _LOOKUP_LANE_TRITS - 1 - _LOWER_SELECTOR_TURNS
# The digit fold steps from all-twos to its mask and then the palette pointer.
_DIGIT_MASK_CELL = _TWOS_CELL + 1
_PALETTE_POINTER_CELL = _DIGIT_MASK_CELL + 1
# The final group reads at the pointer. The suffix mixes the next cell,
# rotates the upper fold source and jumps through the readout pointer.
_SUFFIX_SCRATCH = _PALETTE_POINTER_CELL + 1
_UPPER_FOLD_SOURCE = _SUFFIX_SCRATCH + 1
_READOUT_POINTER_CELL = _UPPER_FOLD_SOURCE + 1
# Jumping to the spill skip leaves D on zero for its first data jump.
_SKIP_SPILL_CELL = _ZERO_CELL - 1
# Both spill setup rotations walk two cells between this mix and the skip word.
_SPILL_SETUP_MIX = _SKIP_SPILL_CELL - 3
_MIDDLE_MASK = _walked_link(_ROTATION_SEED_CELL)
# The first group steps past the middle-mask pointer, follows its link
# and mixes the word reached by the second jump.
_FOLD_RETURN = _MIDDLE_MASK + 1
_FOLD_RETURN_LINK = _g(_FOLD_RETURN) + 1
_FIRST_GROUP_SCRATCH = _g(_FOLD_RETURN_LINK) + 1
# Before the first write, jumping through the staged mask and stepping twice
# reaches the walked pointer back to the rotation seed.
_STAGED_MASK = _progression(_MIDDLE_MASK - 3, _ZERO_CELL + 1, _WORDS).start
# The first input group writes both fold sources and then the staged mask.
_LOWER_FOLD_SOURCE, _MIDDLE_FOLD_SOURCE = range(_STAGED_MASK - 2, _STAGED_MASK)


def _register_before_return(target: int) -> int:
    """Return the register before the first walked link above printable landings."""
    return _progression(target - 1, _ONES_CELL, _WORDS).start - 1


# The short fill walks two cells after its jump to rotate the all-twos word.
_COLUMN_DISPATCH_CELL = _register_before_return(_WALKED_TWOS_CELL - 2)
_ONE_HUB_SEED = _register_before_return(_INPUT_FOLD_CELL)
_SPILL_DISPATCH_CELL = _register_before_return(_MIDDLE_MASK)
# The fourth group follows the word after the suffix read to all-twos.
# The marker seed rotation leaves a one-cell walk back to the suffix read.
_SUFFIX_READ_CELL = _register_before_return(_WALKED_TWOS_CELL)
_MARKER_SEED_CELL = _SUFFIX_READ_CELL - 2
# Mix the suffix with the next walked glyph, then with the first tilde to
# recover its ASCII byte. The return uses the first of two scratch words.
_SUFFIX_SAVE_CELL = _progression(_SOURCE_BYTES[-1], _SUFFIX_READ_CELL + 2, _WORDS).start
_FOLD_SCRATCH = _SUFFIX_SAVE_CELL + 1
_SPILL_WORD = _FOLD_SCRATCH + 2
# The column tap jumps through the cell preceding the saved suffix,
# then follows its walked destination to the one hub.
_COLUMN_TAP_RETURN = _g(_SUFFIX_SAVE_CELL - 1) + 1
# The middle bridge follows the next walked link and steps once to
# the return operand for the register just before all-ones.
_BRIDGE_SCRATCH = _register_before_return(_walked_link(_ONES_CELL - 1) - 1)
# After the bridge mix, one forward step reaches the scratch rotation.
_MIDDLE_BRIDGE_CELL = _BRIDGE_SCRATCH - 2
# The middle rejoin jumps through the next cell. The lower exit takes one
# extra forward step to use the same link to the rotation seed's neighbor.
_MIDDLE_REJOIN_CELL = _register_before_return(_ROTATION_SEED_CELL - 1)
_LOWER_EXIT_CELL = _MIDDLE_REJOIN_CELL - 1


def _rotate_word(word: int, turns: int) -> int:
    for _ in range(turns):
        word = _rot(word)
    return word


def _return_hub(seed_cell: int) -> int:
    """Rotate the walked seed three times and apply the hub fill to an all-ones cell."""
    rotated = _rotate_word(_g(seed_cell), 3)
    fill = _crazy(rotated, _ALL2)
    return _crazy(fill, _ALL1) + 1


_SHORT_HUB = _return_hub(_COLUMN_DISPATCH_CELL)
_ONE_HUB = _return_hub(_ONE_HUB_SEED)
_LONG_HUB = _return_hub(_SPILL_DISPATCH_CELL)
# The cold rotation just beyond the one hub returns to the high-address word.
_HIGH_ADDRESS_CELL = _char_for("*", _ONE_HUB + 1) + 1
_RESIDUE_MASK_CELL = _HIGH_ADDRESS_CELL - 1
# The residue jump reaches the fourth read. Its neighbor returns to the
# word directly after the first group's other scratch register.
_FOURTH_READ_CELL = _g(_RESIDUE_MASK_CELL) + 1
_GROUP_RETURN = _FOURTH_READ_CELL + 1
_GROUP_MIX_RETURN = _g(_GROUP_RETURN) + 1
_GROUP_MIX_CELL = _GROUP_MIX_RETURN - 1
_GROUP_MIX_LANDING = _g(_GROUP_MIX_RETURN) + 1
# The marker mixes before a one-cell walk and a return to the long-hub pointer.
_MARKER_HANDOFF_MIX = _register_before_return(_GROUP_RETURN) - 1

# Each return hub dispatches one two-trit axis of the spill bank.
_SPILL_HUBS = (_SHORT_HUB, _ONE_HUB, _LONG_HUB)
# The join folds three consecutive words after the spill word, then mixes
# adjacent pairs across the payload pointer, column marker and scratch.
_SPILL_JOIN_WORDS = range(_SPILL_WORD + 1, _SPILL_WORD + 1 + len(_SPILL_HUBS))
_PAYLOAD_POINTER_CELL = _SPILL_JOIN_WORDS.stop
_COLUMN_MARKER_CELL = _PAYLOAD_POINTER_CELL + 1
_COLUMN_SCRATCH = _COLUMN_MARKER_CELL + 1
# The two marker-mix operands straddle the readout register. Rotating the
# second advances to the return pointer immediately before column dispatch.
_MARKER_MIX_SOURCE, _READOUT_REGISTER, _MARKER_MIX_TARGET, _COLUMN_RETURN = range(
    _COLUMN_SCRATCH + 1, _COLUMN_DISPATCH_CELL
)
_SPILL_RADIX = _DIGIT_RADIX
_BANK_TRITS = _TRITS_PER_DIGIT * len(_SPILL_HUBS)
_BANK: int = 3**_BANK_TRITS
# The marker jump advances into the penultimate bank.
_SPILL_MARKER_BASE = _WORDS - 2 * _BANK + 1
# Both masks start with the walked rotation-seed pointer one glyph period apart.
_HIGH_MASK_CELL = _MIDDLE_MASK + _ENCODING_PERIOD
# The input fold overwrites the glyph before the suffix read. The handoff
# uses its untouched copy one encoding period later.
_SUFFIX_HANDOFF_MIX = _SUFFIX_READ_CELL - 1 + _ENCODING_PERIOD
# The first read builds all-ones here, skipping one cell to return
# through the high mask between its two mixes.
_INPUT_RETURN_CELL = _HIGH_MASK_CELL - 2
# From the suffix scratch the next walked input-mask link supplies
# the operand for the mix back into the saved suffix.
_SUFFIX_RESTORE_MIX = _progression(
    _INPUT_MASK_CELL - 1, _SUFFIX_SCRATCH + 1, _WORDS
).start

# The cold '*' lands one cell before the tap mask. Its glyph is one lower
# because the data jump increments the pointer.
_LONG_TAP_RETURN = _glyph_address("*", _TAP_MASK_CELL - 2, _LONG_HUB)
_LONG_SHADOW_RETURN = _LONG_TAP_RETURN - 1
# The cold shadow jump advances D, then one forward step reaches the rotation.
_SHADOW_ROTATION_CELL = _char_for("o", _LONG_SHADOW_RETURN) + 2
# Rotating payload dispatch advances to the walked link to the long-hub pointer.
_PAYLOAD_DISPATCH_CELL = _register_before_return(_SHADOW_ROTATION_CELL + 1)


def _project_high_operand(word: int) -> int:
    """Apply the payload route's four masks and advance to its operand."""
    high = _rot(_crazy(_ALL2, _g(_HIGH_MASK_CELL)))
    tap = _crazy(_ALL2, _g(_TAP_MASK_CELL))
    high = _crazy(_ALL2, _crazy(0, high))
    tap = _crazy(_ALL2, _crazy(0, tap))
    for mask in (high, tap, _crazy(_ALL1, high), tap):
        word = _crazy(mask, word)
    return word + 1


_HIGH_OPERAND_OFFSET = _project_high_operand(0)
# The low trits erased by the masks span one column band.
_COLUMN_COUNT = _WORDS - (_project_high_operand(_ALL2) - _HIGH_OPERAND_OFFSET)
_COLUMN_TRITS = sum(3**i < _COLUMN_COUNT for i in range(_WORD_TRITS))

# Lookup operands and the hubs that classify their glyphs.
# The middle rejoin rotates the word reached through the walked shadow.
# On the alias path, its jump reaches the left operand. Two walks and
# the rotation then advance D to the coupled right operand.
_SHADOW_ROTATION_OFFSET = 2
_LEFT_OPERAND = _rot(_g(_g(_PREFIX_SHADOW) + 1)) + 1
_RIGHT_OPERAND = _LEFT_OPERAND + _SHADOW_ROTATION_OFFSET + 1
# Rotating the input mask and reading the next bit advances D twice.
# Its walked jump lands two forward steps before the high navigation word.
_HIGH_NAVIGATION_LANDING = _g(_INPUT_MASK_RETURN) + 1
_HIGH_NAVIGATION_CELL = _HIGH_NAVIGATION_LANDING + 2
# The navigation mix skips one word to jump back to the low input cells.
_NAVIGATION_RETURN = _HIGH_NAVIGATION_CELL + 2
_NAVIGATION_DESTINATION = _g(_NAVIGATION_RETURN) + 1
# The lower mask mix advances to the walked return just past high navigation.
_LOWER_MASK = _register_before_return(_HIGH_NAVIGATION_CELL + 1)
_LOWER_MASK_RETURN = _LOWER_MASK + 1


def _high_navigation_words() -> range:
    """Return the three jump destinations produced by the third input fold."""
    # The operand holds crazy(input, walked glyph). A has twos above the ASCII
    # trits and low digit 00 or 02. The latter gives both endpoints.
    accumulator = _ALL2 - (3**_ASCII_BIT_TRITS - 1) + 2
    walked = _g(_HIGH_NAVIGATION_CELL)

    def landing(bit: str) -> int:
        return _crazy(accumulator, _crazy(ord(bit), walked)) + 1

    return range(landing("1"), landing("0") + 1)


_HIGH_NAVIGATION_WORDS = _high_navigation_words()


# The palette writes its rejoin pointer, then follows the adjacent walked link.
_LOOKUP_REJOIN_POINTER = _walked_link(_ONES_CELL - 1) - 1
# The shadow rotates the link's walked glyph, mixes it with the long hub
# and rotates twice. Two further rotations feed the palette rejoin.
_SHADOW_RETURN_SEED = _rotate_word(
    _crazy(_rot(_g(_LOOKUP_REJOIN_POINTER + 1)), _LONG_HUB - 1), 2
)
_COLD_SHORT_RETURN = _rot(_SHADOW_RETURN_SEED) + 1
_PALETTE_JUMP_BIAS = _crazy(_SHADOW_RETURN_SEED, _ALL1)
_MIDDLE_SLOT_OPERAND = _rot(_PALETTE_JUMP_BIAS) + 1
_LOOKUP_REJOIN_CELL = (
    _crazy(_rot(_COLD_SHORT_RETURN - 1), _g(_LOOKUP_REJOIN_POINTER)) + 1
)
_MIDDLE_EXIT_CELL = _LOOKUP_REJOIN_CELL - 1
_REJOIN_SEED_CELL = _MIDDLE_EXIT_CELL - 1
# The lookup mask mix advances directly to the rejoin seed rotation.
_LOOKUP_MASK_CELL = _REJOIN_SEED_CELL - 1

# Consecutive primary suffixes decrement the printer-select trit.
_SUFFIX_TRITS = tuple(-slot % 3 for slot in range(3))
_PRIMARY_SLOTS = len(_SUFFIX_TRITS)
_PRIMARY_MASK = (1 << _PRIMARY_SLOTS) - 1
_ROWS_PER_PREFIX = _PRIMARY_SLOTS + 1  # The final row uses a spill slot.

# The shadow starts D at the printer band minus the raw glyph and jumps
# through C = bias - high. Both pointers advance until the palette rotation.
_PALETTE_LAST_ENTRY = _PALETTE_JUMP_BIAS - _SOURCE_BYTES.start + 1
# The shortest walk within the selector proof budget. Three steps pass
# the sample lookup but exceed the decision-diagram node limit.
_PALETTE_WALK = 6


def _word_column(word: int) -> int:
    """Return the payload word's column within its address band."""
    return (word - 1) % _COLUMN_COUNT


def _high_cell(word: int) -> int:
    """Return the high lookup operand for the payload word's band."""
    return (word - 1) // _COLUMN_COUNT * _COLUMN_COUNT + _HIGH_OPERAND_OFFSET


def _lookup_glyph(word: int, raw: int) -> int:
    """Return the operand glyph after any encryption in the decoder prefix."""
    return (
        ord(_XLAT2[raw - _SOURCE_BYTES.start])
        if word in _ENCRYPTED_PREFIX_WORDS
        else raw
    )
