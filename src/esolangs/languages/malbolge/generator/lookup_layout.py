"""Lookup addresses derived from the initialized packed decoder."""

from .isa import _SOURCE_BYTES, _char_for
from .packed_layout import _LOOKUP_STRIDE as _LOOKUP_STRIDE
from .packed_layout import _high_cell
from .printers import _MIN_COLUMN_MARKER, _PALETTE_CENTER, _TAPS
from .startup_routes import _LOOKUP_ORIGIN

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
