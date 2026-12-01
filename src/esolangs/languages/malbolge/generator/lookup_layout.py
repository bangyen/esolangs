"""Lookup addresses derived from the initialized packed decoder."""

from esolangs.languages.malbolge.interpreter import _crazy

from .isa import _ALL1, _SOURCE_BYTES, _WORD_TRITS, _char_for, _rot
from .packed_layout import (
    _LOOKUP_MASK_CELL,
    _LOOKUP_OPERAND_OFFSET,
    _LOWER_SELECTOR_TURNS,
    _MIDDLE_SELECTOR_TURNS,
    _PALETTE_CENTER,
    _SHORT_HUB,
    _high_cell,
    _rotate_word,
)
from .printers import _MIN_COLUMN_MARKER, _TAPS
from .startup_routes import _startup


def _lookup_origin() -> int:
    """Follow the zero-glyph case through the lower and middle folds."""
    mask = _startup().memory[_LOOKUP_MASK_CELL]
    assert mask is not None
    # Rotating the zero glyph into all-ones leaves all-ones on the lower fold.
    lower = _crazy(_rot(mask), _ALL1)
    middle = _crazy(_rot(_SHORT_HUB - 1), _rotate_word(lower, _MIDDLE_SELECTOR_TURNS))
    return _crazy(middle, _ALL1) + 1 + _LOOKUP_OPERAND_OFFSET


_LOOKUP_ORIGIN = _lookup_origin()
# One palette rotation and both selector folds leave one left rotation.
_LOOKUP_STRIDE: int = 3 ** (
    _WORD_TRITS - 1 - _LOWER_SELECTOR_TURNS - _MIDDLE_SELECTOR_TURNS
)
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


def _lookup_base(word: int, raw: int, marker: int) -> int:
    """Return the payload's lookup address before adding a printer tap."""
    high = _char_for("p", _high_cell(word))
    glyph = _char_for("v", _PALETTE_CENTER + high - raw)
    return _lookup_center(glyph) - marker
