"""Malbolge's machine helpers: address arithmetic and rendering."""

from __future__ import annotations

from collections.abc import Iterable

from esolangs.languages.malbolge.interpreter import _XLAT1, _XLAT2, _crazy

_ENCODING_PERIOD = len(_XLAT1)
_SOURCE_BYTES = range(ord("!"), ord("~") + 1)
_NOP_OFFSET = _XLAT1.index("o")

_TRITS_PER_DIGIT = 2
_DIGIT_RADIX: int = 3**_TRITS_PER_DIGIT
_WORD_TRITS = 10
_SOURCE_TRITS = sum(3**i <= _SOURCE_BYTES[-1] for i in range(_WORD_TRITS))
_WORDS: int = 3**_WORD_TRITS
_ASCII_BIT_TRITS = sum(3**k <= ord("1") for k in range(_WORD_TRITS))
#: Weight of the top trit, which ``_rot`` moves the low trit to.
_ROTATE = _WORDS // 3
#: The all-1 and all-2 words, and the constants cells 5..7 hold: 0, all-1, all-2.
_ALL2 = _WORDS - 1
_ALL1 = _ALL2 // 2
_CONSTS = (0, _ALL1, _ALL2)
# With A = all-2, crazy fixes 0 and swaps 1 and 2 on each operand trit.
_ZERO_OPERAND = _crazy(_ALL2, ord("0"))
_ONE_OPERAND = _crazy(_ALL2, ord("1"))
#: The eight instructions a source cell can hold.
_ACTIVE = "ji*p</vo"


def _f(address: int) -> int:
    """Return the unique NOP character at ``address``."""
    return _SOURCE_BYTES.start + ((_NOP_OFFSET - address) % _ENCODING_PERIOD)


def _g(address: int) -> int:
    """Return a cell's value after the instruction pointer has executed it."""
    return ord(_XLAT2[_f(address) - _SOURCE_BYTES.start])


def _char_for(op: str, address: int) -> int:
    """Return a source character that deciphers to ``op`` at ``address``."""
    return _SOURCE_BYTES.start + ((_XLAT1.index(op) - address) % _ENCODING_PERIOD)


def _glyph_address(op: str, glyph: int, start: int) -> int:
    """Return the first address from start where glyph decodes to op."""
    return start + (_char_for(op, start) - glyph) % _ENCODING_PERIOD


#: ``value -> addresses with that ``g`` value``; ``g`` has period 94 and
#: every value in 33..126 occurs, so each value has one or two addresses.
_G_ADDRESSES: dict[int, tuple[int, ...]] = {}
for _address in range(_SOURCE_BYTES.stop):
    _G_ADDRESSES.setdefault(_g(_address), ())
    _G_ADDRESSES[_g(_address)] += (_address,)


def _program(code: dict[int, str]) -> dict[int, int]:
    """Return each code cell's source character."""
    return {a: _char_for(op, a) for a, op in code.items()}


def _render(program: dict[int, int], words: int = _WORDS) -> str:
    """Return the first ``words`` cells: ``program``, every other cell an ``o``."""
    return "".join(chr(program.get(a, _char_for("o", a))) for a in range(words))


def _progression(value: int, lo: int, hi: int) -> range:
    """Return the addresses in ``lo <= a < hi`` with ``g(a) == value``.

    ``g`` has period 94, so they are ``lo + (r - lo) % 94`` and every 94th
    after it, ``r`` being the value's first address.
    """
    return range(
        lo + (_G_ADDRESSES[value][0] - lo) % _ENCODING_PERIOD, hi, _ENCODING_PERIOD
    )


def _first_free(
    value: int | None, lo: int, hi: int, blocked: Iterable[int] = ()
) -> int:
    """Take the low available bit of a contiguous or periodic address mask."""
    if value is None:
        candidates = ((1 << (hi - lo)) - 1) << lo
    else:
        members = _progression(value, lo, hi)
        # A geometric series puts a bit at each step of the progression.
        stride = 1 << members.step
        candidates = ((stride ** len(members) - 1) // (stride - 1)) << members.start
    unavailable = 0
    for address in blocked:
        if lo <= address < hi:
            unavailable |= 1 << address
    free = candidates & ~unavailable
    if not free:
        raise AssertionError(f"no address for value {value}")
    return (free & -free).bit_length() - 1


def _printable_slot(prefix: int, slots: dict[int, int]) -> int:
    """Assign trits 0 and 4 to the next cell sharing trits 1 through 3."""
    slot = slots.get(prefix, 0)
    upper, bottom = divmod(slot, 2)
    word: int = (
        prefix + bottom + 3**_ASCII_BIT_TRITS * (upper + (prefix < _SOURCE_BYTES.start))
    )
    assert word in _SOURCE_BYTES, (prefix, slot)
    slots[prefix] = slot + 1
    return word


def _rot(value: int) -> int:
    return value // 3 + (value % 3) * _ROTATE


def _known_write(op: str, accumulator: int | None, word: int | None) -> int | None:
    """Return the known word written by rotate or crazy, propagating unknown inputs."""
    if word is None:
        return None
    if op == "*":
        return _rot(word)
    return None if accumulator is None else _crazy(accumulator, word)


def _walked_link(target: int) -> int:
    """Return the printable jump landing whose walked glyph points to target."""
    return _progression(
        target - 1, _SOURCE_BYTES.start + 1, _SOURCE_BYTES.stop + 1
    ).start
