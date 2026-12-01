"""Place the packed printers and bound their incoming marker jumps."""

from esolangs.languages.malbolge.interpreter import _crazy

from .decoder_tail import _marker_handoff
from .isa import _ALL1, _ENCODING_PERIOD, _SOURCE_BYTES, _char_for
from .packed_layout import (
    _ONE_HUB,
    _PALETTE_JUMP_BIAS,
    _PALETTE_LAST_ENTRY,
    _PALETTE_WALK,
    _SUFFIX_TRITS,
)

# With zero suffix and marker, the final two mixes expose the printer band.
_ONE_HUB_WORD = _marker_handoff().code.memory[_ONE_HUB]
assert _ONE_HUB_WORD is not None
_PRINTER_BAND = _crazy(_crazy(0, _ONE_HUB_WORD), _ALL1)
_PALETTE_CENTER = (
    _PRINTER_BAND + _PALETTE_LAST_ENTRY + _PALETTE_WALK - _PALETTE_JUMP_BIAS
)
_PALETTE = range(
    _PALETTE_CENTER - (_ENCODING_PERIOD - 1),
    _PALETTE_CENTER + _ENCODING_PERIOD + 1,
)

# Start past every printable marker. Moving down one suffix band adds
# the next ternary place, so taps share a lookup lane and their pairwise
# distances are distinct. Equal gaps break the short-zero lookup for '/'.
_TAPS: tuple[int, ...] = tuple(
    _SOURCE_BYTES.stop + sum(3**place for place in range(1, 3 - trit))
    for trit in _SUFFIX_TRITS
)


def _suffix_place(hub_word: int) -> int:
    """Return the top place in the low field preserved by both hub mixes."""
    place = 1
    assert hub_word % 3 == 1
    while hub_word // (3 * place) % 3 == 1:
        place *= 3
    return place


# The suffix selects the top trit of the field. C and D walk together to the tap.
_SUFFIX_PLACE = _suffix_place(_ONE_HUB_WORD)
_PRINTERS = tuple(
    _PRINTER_BAND + suffix_trit * _SUFFIX_PLACE + tap
    for suffix_trit, tap in zip(_SUFFIX_TRITS, _TAPS, strict=True)
)

_PRINTER_HUB_WALK = "ooo"
_SHORT = ("ojojjjo*oopp", "ojojjooojo*oopp")
_LONG = ("ojoooooooojojojjooojo*oopp", "ojoooooooojojojjjo*oopp")


def _printer_ops(body: str) -> str:
    return "j" + _PRINTER_HUB_WALK + "j" + body + "<v"


_PRINTER_BODIES = (_SHORT, _LONG, _LONG)
# Shorter installed printers expose these instructions after their halt.
_PRINTER_TAILS = {
    _PRINTERS[0] + len(_printer_ops(_SHORT[0])): "oopp<v",
    _PRINTERS[-1] + len(_printer_ops(_LONG[1])): "p<v",
}


def _write_printer_tails(source: bytearray) -> None:
    for start, ops in _PRINTER_TAILS.items():
        for pc, op in enumerate(ops, start):
            source[pc] = _char_for(op, pc)


def _write_printer(source: bytearray, pc: int, body: str) -> None:
    """Install the shared lookup entry and output halt around a printer body."""
    for k, op in enumerate(_printer_ops(body), pc):
        source[k] = _char_for(op, k)


def _install_printers(source: bytearray, polarity: int) -> None:
    """Install the three printers for the selected polarity."""
    for slot, pc in enumerate(_PRINTERS):
        printer = _PRINTER_BODIES[slot][polarity >> slot & 1]
        _write_printer(source, pc, printer)


def _minimum_column_marker() -> int:
    """Keep each suffix jump beyond the preceding printer's last instruction."""
    # The jump encrypts its target before advancing. Marker 82 encrypts
    # the first printer's final halt, even though execution starts past it.
    minimum = previous_stop = 0
    for entry, tap, bodies in sorted(
        zip(_PRINTERS, _TAPS, _PRINTER_BODIES, strict=True)
    ):
        minimum = max(minimum, previous_stop - (entry - tap))
        body_ends = (entry + len(_printer_ops(body)) for body in bodies)
        previous_stop = max(end + len(_PRINTER_TAILS.get(end, "")) for end in body_ends)
    return minimum


_MIN_COLUMN_MARKER = _minimum_column_marker()
