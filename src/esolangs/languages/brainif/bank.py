"""BrainIf lookup: two kept values and a tree, into a dictionary of four-row words.

The first one to three inputs (:func:`_kept`) are kept as one cell's value and
up to five more as another's; a tree reads the rest but two.  Each leaf tries
the second value, a line a group, and the group's lines jump by the first to the
word its four rows hold, whose code reads the last two.  A value with no line in
its group falls to the next group that has one, so a line that would repeat it
is left out, and each group stands above the one it agrees with most.

A word keeps a read line only for the first values that reach it
(:data:`_SPARSE`).  Words that share their 49-pair may stand one after another
above that pair's code, a 49 falling through them (:data:`_CHAINED`), and a
pair's code may fall into the ending it names, the 0 ending last in the program
(:data:`_INTO_OUTS`); the bank is the shortest of those layouts.  Random n=8,
48 tables: 0.887 of the size before them (2026-12-28).
"""

from collections import Counter

from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.brainif._assembly import _climb, _resolve

#: The inputs the first value keeps, the most the second does, and a word's.
_KEPT, _SECOND, _WORD = 3, 5, 2
#: Read over either digit.
_READ = ["if 48 increment", "if 49 input"]
#: A word reads only for the first values that reach it: off, for every value.
#: Never longer (random n=8 0.978 alone; guard product_bit n=8 1.169 without).
_SPARSE = True
#: Race chained words: those sharing a 49-pair stand above its code, and a 49
#: falls through to it.  Random n=8 0.927 alone; guard product_bit n=6 1.105.
_CHAINED = True
#: Race pairs that fall into the ending they name, the 0 ending at the tail.
#: Random n=8 0.979 alone; guard "ignored 0" n=6 1.055 without.
_INTO_OUTS = True
#: Which ending a pair may fall into, by preference: the pair of that digit
#: twice, else one with the digit second, else first.
_FALLS = (("1", ("11", "01", "10")), ("0", ("00", "10", "01")))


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
    """Return the shortest layout keeping ``first`` and ``second`` inputs.

    ``skips[k]`` ignored inputs stand before input ``k`` of ``table``.  The
    layouts are a fixed list: words chained or standalone, and pairs falling
    into the endings with the 0 ending last, falling into them, or not.
    """
    dispatch, reached = _dispatch(table, skips, first, second)
    layouts = [
        (chained, falls, tail)
        for chained in ((True, False) if _CHAINED else (False,))
        for falls, tail in (
            ((True, True), (True, False), (False, False))
            if _INTO_OUTS
            else ((False, False),)
        )
    ]
    built = (
        _layout(table, skips, dispatch, reached, first, chained=c, falls=f, tail=t)
        for c, f, t in layouts
    )
    return min(built, key=len)


def _dispatch(
    table: str, skips: list[int], first: int, second: int
) -> tuple[list[str], dict[str, set[int]]]:
    """Return the dispatch's lines and the first values that reach each word.

    The first value's reads leave a 49, where the second counts from; a tree
    reads the inputs between, and its leaves jump by both values to the words.
    """
    n = len(table).bit_length() - 1
    height = n - first - _WORD - second
    words = [table[at : at + 4] for at in range(0, len(table), 4)]
    reached: dict[str, set[int]] = {}
    out = ["@start", "if 0 move right", *_keep(first, 0, skips)]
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
            # A value left out falls to the same word in the group below.
            for i, word in enumerate(group):
                reached.setdefault(word, set()).add(i)
            lines = (f"if {i} goto @w{w}" for i, w in enumerate(group) if i not in gone)
            leaf = [f"if {49 + value} move right", *lines, *leaf]
            below = group
        out.extend(leaf)

    tree(height, 0, [49, 48])
    return out, reached


def _entry(word: str, reached: dict[str, set[int]], first: int, skip: int) -> list[str]:
    """Return a word's label and reads.

    The first value is below 48: the first read that matches it leaves a
    digit, which skips the others.
    """
    values = sorted(reached[word]) if _SPARSE else range(1 << first)
    return [f"@w{word}", *(f"if {value} input" for value in values), *_READ * skip]


def _falls(pairs: list[str]) -> dict[str, str]:
    """Return the ending each pair falls into, by :data:`_FALLS`."""
    into: dict[str, str] = {}
    for out, preferred in _FALLS:
        pair = next((p for p in preferred if p in pairs and p not in into), None)
        if pair is not None:
            into[pair] = out
    return into


def _layout(
    table: str,
    skips: list[int],
    dispatch: list[str],
    reached: dict[str, set[int]],
    first: int,
    *,
    chained: bool,
    falls: bool,
    tail: bool,
) -> str:
    """Return one layout: the words, the pairs' code, the endings, ``dispatch``."""
    n = len(table).bit_length() - 1
    words = [table[at : at + 4] for at in range(0, len(table), 4)]
    # Words come first, the most named first, so most lines that name one
    # have two digits to write.
    if chained or falls:
        named = (line.split("goto @w")[1] for line in dispatch if "goto @w" in line)
        count = Counter(named)
    else:
        count = Counter(words)
    count.update(dict.fromkeys(words, 0))
    order = [word for word, _ in count.most_common()]
    # A read over a skipped input would fire on a 49 falling through.
    chain = chained and skips[n - 2] == 0
    pairs = sorted({word[at : at + 2] for word in words for at in (0, 2)})
    into = _falls(pairs) if falls else {}

    def pair_code(pair: str) -> list[str]:
        code = [f"@p{pair}", *_READ, *_READ * skips[n - 1]]
        for value, digit in zip((48, 49), pair, strict=True):
            if into.get(pair) != digit:
                code.append(f"if {value} goto @{digit}")
        return code

    leave = "last" if tail else "end"
    one = ["@1", "if 48 increment", "if 49 output", f"if 49 goto @{leave}"]
    zero = ["@0", "if 49 move right", *_climb(), "@last", "if 48 output"]
    zero += [] if tail else ["if 48 goto @end"]
    segments: dict[str, list[str]] = {}
    for pair in pairs:
        segment: list[str] = []
        if chain:
            # The word whose 0-pair is this pair too goes last and jumps nowhere.
            group = [w for w in order if w[2:] == pair]
            group.sort(key=lambda w: w[:2] == pair)
            for word in group:
                segment += _entry(word, reached, first, skips[n - 2])
                if word[:2] != pair:
                    segment.append(f"if 48 goto @p{word[:2]}")
        segment += pair_code(pair)
        segment += {"1": one, "0": zero}.get(into.get(pair, ""), [])
        segments[pair] = segment
    lines = ["if 0 goto @start"]
    if not chain:
        for word in order:
            lines += _entry(word, reached, first, skips[n - 2])
            lines += [f"if 48 goto @p{word[:2]}", f"if 49 goto @p{word[2:]}"]
    last = next((p for p in pairs if into.get(p) == "0"), None) if tail else None
    if _CHAINED or _INTO_OUTS:
        # The pairs most named stand nearest the words.
        weight = {p: -sum(c for w, c in count.items() if w[2:] == p) for p in pairs}
        pairs = sorted(pairs, key=weight.__getitem__)
    lines += [line for pair in pairs if pair != last for line in segments[pair]]
    if last is None and not tail and "0" not in into.values():
        lines += zero
    if "1" not in into.values():
        lines += one
    lines += dispatch
    if last is not None:
        lines += segments[last]
    elif tail:
        lines += zero
    return _resolve([*lines, "@end"])
