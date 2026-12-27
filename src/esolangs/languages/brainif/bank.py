"""BrainIf lookup: two kept values and a tree, into a dictionary of four-row words.

The first one to three inputs (:func:`_kept`) are kept as one cell's value and
up to five more as another's; a tree reads the rest but two.  Each leaf tries
the second value, a line a group, and the group's lines jump by the first to the
word its four rows hold, whose code reads the last two.  A value with no line in
its group falls to the next group that has one, so a line that would repeat it
is left out, and each group stands above the one it agrees with most.
"""

from collections import Counter

from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.brainif._assembly import _climb, _resolve

#: The inputs the first value keeps, the most the second does, and a word's.
_KEPT, _SECOND, _WORD = 3, 5, 2
#: Read over either digit.
_READ = ["if 48 increment", "if 49 input"]


def _keep(bits: int, base: int, skips: list[int]) -> list[str]:
    """Count ``bits`` inputs, the first over a 0, into the cell on the right.

    The pointer moves there on a 1 only: a 0 is below ``base`` or above every
    value, so no line fires on it.  ``skips[at]`` ignored inputs before input
    ``at`` are each read over the last.
    """
    out = ["if 0 input"]
    for at in range(bits):
        weight = 1 << (bits - 1 - at)
        values = range(base, base + (1 << bits), 2 * weight)
        out += [*(_READ if at else []), *_READ * skips[at], "if 49 move right"]
        out += [f"if {v + i} increment" for v in values for i in range(weight)]
        out += [f"if {v + weight} move left" for v in values]
    return out


def _kept(n: int) -> list[tuple[int, int]]:
    """Return the inputs the first and the second value may keep, of ``n``.

    Below eleven inputs a first value of one or two inputs races three: a word
    then lands on 2 or 4 lines, not 8, and small banks have few words (n=8
    random: 0.835 of the size over 48 tables; alone, n=10 palindrome 1.12).
    """
    kept = [(_KEPT, min(_SECOND, n // 2 - _WORD))]
    if n < 11:
        first = max(1, min(_KEPT, (n - 5) // 2))
        kept.append((first, min(_SECOND, n - first - _WORD - (2 if n < 10 else 3))))
    return kept


def _repeats(group: list[str], below: list[str]) -> list[int]:
    """Return the first values whose lines ``group`` leaves out above ``below``."""
    return [i for i, word in enumerate(group) if word == below[i]]


def word_bank(table: str) -> str | None:
    """Return the shortest bank of ``table``, or None below six inputs.

    An ignored input before the last essential one is read over the input
    before it, and the bank is built on the rest.
    """
    n = len(table).bit_length() - 1
    tables = [(table, [0] * n)]
    used = essential_inputs(table, n)
    if used and len(used) <= used[-1]:
        kept = [*used, *range(used[-1] + 1, n)]
        before = [b - a - 1 for a, b in zip([-1, *used], used, strict=False)]
        tables.append((read_at(table, kept, n), [*before, *[0] * (n - 1 - used[-1])]))
    banks = [
        _bank(projected, skips, *kept)
        for projected, skips in tables
        for kept in _kept(len(skips))
        if kept[1] >= 1
    ]
    return min(banks, key=len, default=None)


def _bank(table: str, skips: list[int], first: int, second: int) -> str:
    """Return the bank keeping ``first`` and ``second`` inputs as its two values.

    ``skips[k]`` ignored inputs stand before input ``k`` of ``table``.
    """
    n = len(table).bit_length() - 1
    height = n - first - _WORD - second
    words = [table[at : at + 4] for at in range(0, len(table), 4)]
    # Words come first, so most lines that name one have two digits to write.
    out = ["if 0 goto @start"]

    def fork(zero: str, one: str) -> list[str]:
        return [f"if 48 goto @{zero}", f"if 49 goto @{one}"]

    for word, _ in Counter(words).most_common():
        # The first value is below 48: the first read that matches it leaves a
        # digit, which skips the others.
        out += [f"@{word}", *(f"if {value} input" for value in range(1 << first))]
        out += _READ * skips[n - 2]
        out += fork(word[:2], word[2:])
    for pair in sorted({word[at : at + 2] for word in words for at in (0, 2)}):
        out += [f"@{pair}", *_READ, *_READ * skips[n - 1], *fork(pair[0], pair[1])]
    out += ["@0", "if 49 move right", *_climb(), "if 48 output", "if 48 goto @end"]
    out += ["@1", "if 48 increment", "if 49 output", "if 49 goto @end"]

    # The first value's reads leave a 49, where the second counts from.
    out += ["@start", "if 0 move right", *_keep(first, 0, skips)]
    out += ["if 48 increment", "if 49 move left", *_keep(second, 49, skips[first:])]

    def tree(bits: int, at: int, digits: list[int]) -> None:
        """Read ``bits`` more inputs over ``digits``, then write the groups left."""
        if bits:
            out.extend(_READ if len(digits) > 1 else [f"if {digits[0]} input"])
            out.extend(_READ * skips[n - _WORD - bits])
            out.append(f"if 49 goto @{bits}_{at}")
            tree(bits - 1, 2 * at, [48])
            out.append(f"@{bits}_{at}")
            tree(bits - 1, 2 * at + 1, [49])
            return
        # A 49 may be the second value too, so it goes first.
        out.extend(f"if {digit} move right" for digit in digits)
        left = {
            value: words[(value << height) + at :: 1 << (height + second)]
            for value in range(1 << second)
        }
        below = [""] * (1 << first)
        leaf: list[str] = []
        while left:
            value = max(left, key=lambda value: len(_repeats(left[value], below)))
            group = left.pop(value)
            gone = _repeats(group, below)
            lines = (f"if {i} goto @{w}" for i, w in enumerate(group) if i not in gone)
            leaf = [f"if {49 + value} move right", *lines, *leaf]
            below = group
        out.extend(leaf)

    tree(height, 0, [49, 48])
    return _resolve([*out, "@end"])
