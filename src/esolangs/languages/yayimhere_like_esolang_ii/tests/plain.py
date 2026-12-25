"""The simplest Yayimhere-like esolang II generator: one picker over pairs of rows.

The table is a balanced tree of pairs ``r L (r R)`` over leaves i and r.  A Church
numeral applies the picker once an input, which keeps the half its digit names.
"""

_TWO = "^^^r^hrr^^hei"
#: ``λn f x. f (n f x)`` and ``λn. n`` twice over.
_SUCCESSOR = "^^^^^hei^^^hei^^r^hrr^^rr^^^^heir^^^hei^^hei^^hei"
_DOUBLE = "^^^^rrr^^hei^^^r^hrr^^hei"
#: ``λf d j s. s (λc. c C i ONE ZERO f d j)``: the digit c, 49 or 50, swaps the
#: arms, and an arm gives f a half of d and joins the other half to j.
_PICK = (
    "^^^^hei^^^hei^ri^^^^hei^^^hei^^^heir^^^^hei^rr^^^^hei^^^heir^^rr^^^^heir^^r^"
    "^r^^^^hei^r^^^^hei^^hei^^hei^^^^hei^^^heir^^^^hei^^^hei^r^^^^hei^^heir^^^^he"
    "i^^^hei^^^heir^^r^^^^heir^^^hei^^hei^^^^heir^^^^hei^^^heir^^r^^rir^^^^hei^^h"
    "ei^^hei^^r^^^^hei^r^^^^hei^^hei^^hei^^^^hei^^^heir^^^^hei^^^hei^r^^^^hei^^he"
    "ir^^^^hei^^^hei^^^heir^^r^^^^hei^^heir^^^^heir^^^^hei^^^hei^^^heir^^r^^rir^^"
    "^^hei^^hei^^hei^^ri^^r^^rrrir"
)
#: ``λb j t. b ZERO ONE j t``: the leaf's arm prints its digit, then stops.
_PRINT = (
    "^^r^^^hei^^^^hei^^^hei^^^rr^^^^heir^^rir^^^^hei^^^r^hrr^^hei^^^^r^hrr^^hei^^"
    "^^^^hei^^^hei^^r^hrr^^rr^^^^heir^^^hei^^hei^^hei^^^^r^hrr^^hei^^^r^hrr^^hei^"
    "^^^hei^^^hei^^^rr^^^^heir^^rir^^^^^^hei^^^hei^^r^hrr^^rr^^^^heir^^^hei^^hei^"
    "^hei^^^^r^hrr^^hei^^^^r^hrr^^hei^^^^r^hrr^^hei^^^r^hrr^^hei^^rir^^r^^^hei^^^"
    "^hei^^^hei^^^rr^^^^heir^^rir^^^^r^hrr^^hei^^^^^^hei^^^hei^^r^hrr^^rr^^^^heir"
    "^^^hei^^hei^^hei^^^^^rrr^^hei^^^r^hrr^^hei^^^^^^hei^^^hei^^r^hrr^^rr^^^^heir"
    "^^^hei^^hei^^hei^^^r^hrr^^hei^^^^hei^^^hei^^^rr^^^^heir^^rir^^^^^^hei^^^hei^"
    "^r^hrr^^rr^^^^heir^^^hei^^hei^^hei^^^^r^hrr^^hei^^^^r^hrr^^hei^^^^r^hrr^^hei"
    "^^^r^hrr^^hei^^riri"
)


def _numeral(count: int) -> str:
    """Double from the top bit, adding one where a bit is set."""
    if count == 1:
        return "i"
    text = _TWO
    if count > 3:
        text = f"^{_DOUBLE}{_numeral(count // 2)}"
    return f"^{_SUCCESSOR}{text}" if count % 2 else text


def _tree(rows: str) -> str:
    if len(rows) == 1:
        return "ir"[int(rows)]
    half = len(rows) // 2
    return f"^^r{_tree(rows[:half])}^r{_tree(rows[half:])}"


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    return f"^^^^{_numeral(n)}{_PICK}{_PRINT}{_tree(table)}i"


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "four rows a leaf": ("_HELD", (0,)),
    "leaves as arguments": ("_listed", lambda *_: None),
    "state walk": ("_walked", lambda *_: None),
}
