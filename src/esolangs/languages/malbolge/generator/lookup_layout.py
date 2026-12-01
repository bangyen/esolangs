"""Lookup addresses derived from the initialized packed decoder."""

from functools import cache

from .isa import _ACTIVE, _ENCODING_PERIOD, _SOURCE_BYTES, _char_for
from .packed_layout import (
    _COLUMN_TAP_RETURN,
    _HIGH_NAVIGATION_WORDS,
    _LONG_HUB,
    _ONE_HUB,
    _SHORT_HUB,
    _SPILL_SELECTOR,
    _high_cell,
    _lookup_glyph,
    _word_column,
)
from .packed_layout import _LOOKUP_STRIDE as _LOOKUP_STRIDE
from .printers import _MIN_COLUMN_MARKER, _PALETTE_ORIGIN, _PRINTER_HUB_WALK, _TAPS
from .route_emitter import _RouteEmitter
from .startup_routes import _LOOKUP_ORIGIN, _startup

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


@cache
def _palette_center(markers: range) -> int:
    """Invert the native tap glyphs to choose the earliest shared palette alignment."""
    startup = _startup()
    # Both guards walk from the column return to the second one-hub operand.
    route = _RouteEmitter(_COLUMN_TAP_RETURN, startup.hub_masks)
    guard_offset = 1 + route.hub_operand(_ONE_HUB, second=True) - route.pointer
    guard_glyphs = {
        glyph
        for glyph in _SOURCE_BYTES
        if any(
            startup.routes_to(glyph + guard_offset, hub) for hub in startup.hub_masks
        )
    }
    inverse_stride = pow(_LOOKUP_STRIDE, -1, _ENCODING_PERIOD)

    def phases(
        word: int, op: str, marker_op: str, tap: int, hubs: tuple[int, ...]
    ) -> int:
        raw = _lookup_glyph(word, _char_for(op, word))
        high = _char_for("p", _high_cell(word))
        initial = _char_for("v", _PALETTE_ORIGIN + high - raw)
        marker = _char_for(marker_op, markers[_word_column(word)])
        first = _lookup_center(_SOURCE_BYTES.start) - marker + tap
        mask = 0
        for native in _SOURCE_BYTES:
            if not any(
                startup.routes_to(native + 1 + len(_PRINTER_HUB_WALK), hub)
                for hub in hubs
            ):
                continue
            for instruction in _ACTIVE:
                # Invert the lookup stride to locate this native glyph in the lane.
                delta = (
                    (_char_for(instruction, first) - native)
                    * inverse_stride
                    % _ENCODING_PERIOD
                )
                if (
                    first + _LOOKUP_STRIDE * delta in _GUARD_OPERANDS
                    and native not in guard_glyphs
                ):
                    continue
                glyph = _SOURCE_BYTES.start + delta
                mask |= 1 << ((initial - glyph) % _ENCODING_PERIOD)
        return mask

    # High navigation needs a short zero at its first tap. Both occupied
    # spill taps must accept either bit under the cold halt marker.
    mask = (1 << _ENCODING_PERIOD) - 1
    for w in _HIGH_NAVIGATION_WORDS:
        for op in _ACTIVE:
            mask &= phases(w, op, "/", _TAPS[0], (_SHORT_HUB,))
    for tap in _TAPS[1:]:
        for hubs in ((_ONE_HUB,), (_SHORT_HUB, _LONG_HUB)):
            mask &= phases(_SPILL_SELECTOR, "i", "v", tap, hubs)
    assert mask
    return _PALETTE_ORIGIN + (mask & -mask).bit_length() - 1


def _lookup_base(word: int, raw: int, marker: int, markers: range) -> int:
    """Return the payload's lookup address before adding a printer tap."""
    high = _char_for("p", _high_cell(word))
    glyph = _char_for("v", _palette_center(markers) + high - raw)
    return _lookup_center(glyph) - marker
