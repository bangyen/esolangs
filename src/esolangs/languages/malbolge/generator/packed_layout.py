"""Shared addresses of the packed decoder's code and operand regions."""

from esolangs.languages.malbolge.interpreter import _XLAT2

from .isa import _ALL1, _SOURCE_BYTES, _char_for

# Spill navigation and column dispatch.
_SPILL_DISPATCH = 5024
_SPILL_BRANCH = 5046

_BANK = 3**6
_SPILL_MARKER_BASE = 57592
_COLUMN_COUNT = 3**5
_HIGH_OPERAND_OFFSET = 79
_COLUMN_MARKER_BASE = 51031
_COLUMN_MARKER_STRIDE = 3

# Lookup operands and the hubs that classify their glyphs.
_MIN_COLUMN_MARKER = 83
_PREFIX_WALK_LIMIT = 12_000
_ENCRYPTED_PREFIX_WORDS = range(_ALL1, _ALL1 + 4)
# The three encrypted return operands immediately follow the all-ones cell.
_PREFIX_RETURN, _PREFIX_NEIGHBOR, _PREFIX_SHADOW = _ENCRYPTED_PREFIX_WORDS[1:]
_SPILL_SELECTOR = _ENCRYPTED_PREFIX_WORDS.stop
_MIDDLE_SLOT_OPERAND = 41391
_LOOKUP = range(5213, 5548)
_ONE_HUB = 41551
_SHORT_HUB = 45925
_LONG_HUB = 54673

# Printer entries and taps are indexed by the same output slot.
_PRINTERS = (4513, 4663, 4585)
_TAPS = (139, 127, 130)

# Pointer cells whose every jump leaves D at one landing.  104 of the 116
# change value between jumps (16 recorded runs), so only the value a jump
# reads is fixed.  Other jump operands land in several places, so their calls
# name the landing.
_POINTERS = {
    0: 34,
    1: 86,
    2: 63,
    3: 60,
    4: 82,
    8: 52,
    34: _PREFIX_RETURN,
    38: 35,
    39: 72,
    41: 36,
    42: 59,
    43: _SHORT_HUB,
    45: 112,
    46: _PREFIX_RETURN,
    48: 126,
    54: 40,
    58: 90,
    59: 118,
    61: 100,
    64: 85,
    65: 47,
    69: 99,
    71: 107,
    72: 125,
    75: _LONG_HUB,
    77: 74,
    78: 62,
    79: 95,
    80: 119,
    81: 55,
    85: 66,
    92: 75,
    93: 113,
    95: 86,
    96: _LONG_HUB,
    97: _SHORT_HUB,
    98: 82,
    99: 44,
    100: 77,
    103: 93,
    106: 45,
    108: 91,
    110: 73,
    111: 42,
    113: 88,
    118: _PREFIX_RETURN,
    119: 37,
    121: _ONE_HUB,
    128: _PREFIX_RETURN,
    129: 0,
    132: 35,
    133: 72,
    135: 36,
    138: 108,
    139: 112,
    140: _PREFIX_RETURN,
    142: 126,
    144: 69,
    145: 121,
    147: _PREFIX_RETURN,
    148: 40,
    149: _PREFIX_RETURN,
    150: 1,
    152: 90,
    154: 51097,
    156: 98,
    159: 47,
    161: 110,
    162: 58,
    163: 99,
    166: 125,
    168: 48,
    169: 49,
    171: 74,
    175: 55,
    178: 50,
    181: 105,
    183: 51,
    188: 34,
    189: 86,
    191: 60,
    193: 44,
    196: 52,
    198: 1,
    199: 92,
    200: 45,
    204: 73,
    206: 81,
    208: 124,
    210: 102,
    231: 79,
    236: 126,
    237: 86,
    4263: 49,
    4332: 74,
    5336: 121,
    11787: 126,
    15309: 82,
    24908: 43,
    24909: 70,
    31388: 49,
    31389: 48,
    _ONE_HUB + 1: 36,
    _ONE_HUB + 2: 35,
    42308: 126,
    42362: 37,
    _SHORT_HUB: 24908,
    _SHORT_HUB + 1: 45,
    _SHORT_HUB + 2: 121,
    51098: 43,
    _LONG_HUB: 31388,
    _LONG_HUB + 1: 39,
    _LONG_HUB + 2: 38,
    _LONG_HUB + 4: 100,
    _LONG_HUB + 5: 70,
    57614: 107,
}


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
    return 5113 + 3 * _char_for("p", 19745 + high - raw) - marker
