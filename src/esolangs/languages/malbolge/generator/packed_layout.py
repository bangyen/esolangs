"""Shared addresses of the packed decoder's code and operand regions."""

from esolangs.languages.malbolge.interpreter import _XLAT2, _crazy

from .isa import (
    _ALL1,
    _ALL2,
    _ASCII_BIT_TRITS,
    _DIGIT_RADIX,
    _ENCODING_PERIOD,
    _SOURCE_BYTES,
    _char_for,
    _g,
    _rot,
)

# Working words the startup prepares for the three spill folds.
_ONES_CELL = _SOURCE_BYTES.stop + 1
_TWOS_CELL = _ONES_CELL + 1
_ZERO_CELL = 198
# The first input fold builds all-twos here. Its next walked cell
# points to the register rotated by each selector fold.
_WALKED_TWOS_CELL = 112
_SELECTOR_ROTATION_CELL = _g(_WALKED_TWOS_CELL + 1) + 1
_ROTATION_SEED_CELL = 126
_SPILL_WORD = 149
_READOUT_REGISTER = 157
# Operand pointers and code jump cells prepared by the packed decoder.
_HIGH_ADDRESS_CELL = 36
_COLUMN_MARKER_CELL = 154
_PAYLOAD_POINTER_CELL = 153
_PALETTE_POINTER_CELL = 131
_READOUT_POINTER_CELL = 134
_SKIP_SPILL_CELL = 197
_LOWER_EXIT_CELL = 164
_MIDDLE_REJOIN_CELL = 165
_MIDDLE_BRIDGE_CELL = 180
_LOOKUP_REJOIN_CELL = 187
_MIDDLE_EXIT_CELL = _LOOKUP_REJOIN_CELL - 1
_STAGED_MASK = 203
_SPILL_DISPATCH_CELL = 167
_MARKER_SEED_CELL = 136
_COLUMN_DISPATCH_CELL = 160
_PAYLOAD_DISPATCH_CELL = 209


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
_ONE_HUB = _return_hub(96)
_LONG_HUB = _return_hub(73)

# Each return hub dispatches one two-trit axis of the spill bank.
_SPILL_HUBS = (_SHORT_HUB, _ONE_HUB, _LONG_HUB)
_SPILL_RADIX = _DIGIT_RADIX
_BANK = _SPILL_RADIX ** len(_SPILL_HUBS)
# The upper four trits are 2221; the low three digits carry the bank residue.
_SPILL_MARKER_BASE = (3**4 - 2) * _BANK + 1
_COLUMN_COUNT = 3**5
_HIGH_OPERAND_OFFSET = 79
_COLUMN_MARKER_BASE = 51031
_COLUMN_MARKER_STRIDE = 3

# Lookup operands and the hubs that classify their glyphs.
_MIN_COLUMN_MARKER = 83
_ENCRYPTED_PREFIX_WORDS = range(_ALL1, _ALL1 + 4)
# The three encrypted return operands immediately follow the all-ones cell.
_PREFIX_RETURN, _PREFIX_NEIGHBOR, _PREFIX_SHADOW = _ENCRYPTED_PREFIX_WORDS[1:]
_SPILL_SELECTOR = _ENCRYPTED_PREFIX_WORDS.stop
# The middle rejoin rotates the word reached through the walked shadow.
# On the alias path, its jump reaches the left operand. Two walks and
# the rotation then advance D to the coupled right operand.
_SHADOW_ROTATION_OFFSET = 2
_LEFT_OPERAND = _rot(_g(_g(_PREFIX_SHADOW) + 1)) + 1
_RIGHT_OPERAND = _LEFT_OPERAND + _SHADOW_ROTATION_OFFSET + 1
_HIGH_NAVIGATION_CELL = 68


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
_LONG_HIGH_ALIAS = 52811


# The shadow route rotates the largest walked glyph, mixes it into the
# long-hub operand, then rotates twice before mixing into all-ones.
_SHADOW_RETURN_SEED = _rotate_word(_crazy(_rot(_SOURCE_BYTES[-1]), _LONG_HUB - 1), 2)
_COLD_SHORT_RETURN = _rot(_SHADOW_RETURN_SEED) + 1
_MIDDLE_SLOT_OPERAND = _rot(_crazy(_SHADOW_RETURN_SEED, _ALL1)) + 1

# The suffix selects trit four in the printer band. Walking to the tap
# advances C and D together, so the same tap locates the printer entry.
_TAPS = (139, 127, 130)
_PRINTERS = tuple(
    2 * 3**7 + suffix_trit * 3**4 + tap
    for suffix_trit, tap in zip((0, 2, 1), _TAPS, strict=True)
)
_PRIMARY_SLOTS = len(_TAPS)
_PRIMARY_MASK = (1 << _PRIMARY_SLOTS) - 1
_ROWS_PER_PREFIX = _PRIMARY_SLOTS + 1  # The final row uses a spill slot.

# Column lookup computes its glyph from the difference of the high and low
# operands. Multiplication by the stride preserves the three marker lanes.
# The palette pointer lands at the midpoint plus high minus raw. Both
# operands are printable, so the difference spans one period on either side.
_PALETTE_START = 4255
_PALETTE = range(_PALETTE_START, _PALETTE_START + 2 * _ENCODING_PERIOD)
_PALETTE_CENTER = _PALETTE_START + _ENCODING_PERIOD - 1
_LOOKUP_ORIGIN = 5113
_LOOKUP_STRIDE = 3
_LOOKUP_CENTER_LANE = _LOOKUP_ORIGIN % _LOOKUP_STRIDE
_LOOKUP_TAP_LANE = (_LOOKUP_ORIGIN + _TAPS[0]) % _LOOKUP_STRIDE


def _lookup_center(glyph: int) -> int:
    return _LOOKUP_ORIGIN + _LOOKUP_STRIDE * glyph


# A guard follows the cell immediately after the restored lookup center.
_GUARD_OPERANDS = range(
    _lookup_center(_SOURCE_BYTES.start) + 1,
    _lookup_center(_SOURCE_BYTES.stop) + 1,
    _LOOKUP_STRIDE,
)

# Enclose every legal glyph, marker and printer tap in the lookup image.
_LOOKUP = range(
    _lookup_center(_SOURCE_BYTES.start) - _SOURCE_BYTES[-1] + min(_TAPS),
    _lookup_center(_SOURCE_BYTES[-1]) - _MIN_COLUMN_MARKER + max(_TAPS) + 1,
)


def _word_column(word: int) -> int:
    """Return the payload word's column within its address band."""
    return (word - 1) % _COLUMN_COUNT


def _column_marker(column: int) -> int:
    """Return the marker before the column's short-hub companion."""
    return _COLUMN_MARKER_BASE + _COLUMN_MARKER_STRIDE * column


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


def _lookup_base(word: int, raw: int, marker: int) -> int:
    """Return the payload's lookup address before adding a printer tap."""
    high = _char_for("p", _high_cell(word))
    glyph = _char_for("v", _PALETTE_CENTER + high - raw)
    return _lookup_center(glyph) - marker
