"""Place the packed printers and bound their incoming marker jumps."""

from .isa import _SOURCE_BYTES, _char_for

# The suffix selects trit four in the printer band. Walking to the tap
# advances C and D together, so the same tap locates the printer entry.
_PRINTER_BAND = 2 * 3**7
_SUFFIX_TRITS = (0, 2, 1)
# Start past every printable marker. Moving down one suffix band adds
# the next ternary place, so taps share a lookup lane and their pairwise
# distances are distinct. Equal gaps break the short-zero lookup for '/'.
_TAPS: tuple[int, ...] = tuple(
    _SOURCE_BYTES.stop + sum(3**place for place in range(1, 3 - trit))
    for trit in _SUFFIX_TRITS
)
_PRINTERS = tuple(
    _PRINTER_BAND + suffix_trit * 3**4 + tap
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
