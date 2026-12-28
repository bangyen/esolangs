"""The last digit's tail: the pair cell less the bit tested, and the answer printed.

The head ends on a zero helper H, the row's pair cell P left of it holding its
cell value less the raw last digit, a zero print cell F right.  One loop on H
adds to P and F together (``share``); P is then offset by ``c``, tested by
``[+[`` (zero at 0 or 255) or ``[-[`` (zero at 0 or 1), and a mark ``+`` on a 48
or ``-`` on a 49 in F prints the answer.  Each choice of ``c``, test and mark
asks the four pair patterns for their own cell values (``free``): every
pattern's cheapest value whose two rows test as their bits.  The tables race
the fixed list of tails.
"""

from functools import cache
from itertools import product

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.generation.raw_index import signed
from esolangs.languages.brainfuck.wrap import units

#: The pair patterns, first row's bit first.
PATTERNS = ("00", "10", "01", "11")
#: A cell's values, the cheapest first, ``+`` before ``-``.
_VALUES = sorted(range(-4, 5), key=lambda value: (abs(value), -value))
#: Each test's opening, and the values of P it leaves at zero.
_TESTS = {"[+[": (0, 255), "[-[": (0, 1)}
#: The pair cells of the shipped decode, which sort first among equals.
_SHIPPED = {"00": 0, "10": 1, "11": 2, "01": -1}
#: The one shared loop on H: start 1, step 5 (51 passes to wrap), adding 1 to P
#: and to F a pass.  From a deterministic enumeration that finishes
#: (notes/size-round-27/brainfuck/proto.py ``tail_options``, no seed): every
#: loop of start, step and both amounts each in -8..8 (17**4 = 83,521) that
#: wraps, and the shipped add-and-copy tails for k in 40..55, each with the
#: offsets, tests and marks above, the shortest tail kept for every cell map;
#: all 14 kept came from this loop.
_SHARED = ("+[<+>>+<+++++]<", 51, 51)

type Tail = tuple[str, dict[str, int]]


def _cell_map(offset: int, zero: tuple[int, ...], mark: str) -> dict[str, int] | None:
    """Each pattern's cheapest cell value E, ``E - x + offset`` tested per row."""
    found = {}
    for pattern in PATTERNS:
        for value in _VALUES:
            if all(
                (((value - x + offset) % 256) in zero)
                == ((pattern[x] == "1") == (mark == "-"))
                for x in (0, 1)
            ):
                found[pattern] = value
                break
        else:
            return None
    return found


#: Whether a tail may ask the patterns for other cells than the shipped decode's
#: (``free``); tests/plain.py switches it off.
FREE = True


def tails() -> tuple[Tail, ...]:
    """Every cell map's shortest tail, shortest first."""
    return _tails(free=FREE)


@cache
def _tails(*, free: bool) -> tuple[Tail, ...]:
    pre, to_cell, to_print = _SHARED
    found: dict[tuple[tuple[str, int], ...], Tail] = {}
    for (test, zero), mark in product(_TESTS.items(), "+-"):
        fix = units(signed(_ASCII_ZERO + (mark == "-") - to_print))
        for offset in range(-4, 5):
            emap = _cell_map(offset, zero, mark)
            if emap is None or not (free or _plain(emap)):
                continue
            code = pre + units(signed(offset + _ASCII_ZERO - to_cell)) + test
            code += f"[-]>>{mark}<<]]>>" + fix + "."
            key = tuple(sorted(emap.items()))
            if key not in found or (len(code), code) < (
                len(found[key][0]),
                found[key][0],
            ):
                found[key] = (code, emap)
    return tuple(
        sorted(found.values(), key=lambda o: (len(o[0]), o[1] != _SHIPPED, o[0]))
    )


def _plain(emap: dict[str, int]) -> bool:
    """Whether the cells are the shipped decode's, up to signs: 0, 1, 1, 2."""
    return (
        emap["00"] == 0
        and abs(emap["11"]) == 2
        and abs(emap["10"]) == 1
        and abs(emap["01"]) == 1
    )
