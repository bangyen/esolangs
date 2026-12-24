"""Lay the table out two rows a cell and walk it with the raw input index."""

from collections import Counter
from collections.abc import Callable
from itertools import pairwise, product

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.raw_index import PRINT, add, raw_bias, read, sum_inputs

#: A pair of rows as a level modulo four: level ``h`` answers input ``b`` as
#: whether ``h - b`` is 1 or 2 modulo four.
_LEVEL = {"00": 0, "10": 1, "11": 2, "01": 3}
#: Most pairs between two empty cells.
WIDEST = 32
#: Most inputs summed at once, so that the index fits a byte.
SUMMED = 8
#: Print ``49 - r`` for the answer ``r`` under the head: ``1 - r`` lands one cell
#: right, and the answer's emptied cell counts the 48 onto it.
FLIPPED_PRINT = (
    ">+<[->-<]>" + add(_ASCII_ZERO).translate(str.maketrans("<>", "><")) + "."
)


def _ladder(offset: int, top: int) -> str:
    """Flip the cell right of a count to whether count plus ``offset`` is 1 or 2.

    Modulo four, for counts up to ``top``.  It ends on the count.
    """
    answers = [(count + offset) % 4 in (1, 2) for count in range(top + 1)]
    code = ">+<" if answers[0] else ""
    for before, after in pairwise(answers):
        code += "[-" + (f">{'+' if after else '-'}<" if before != after else "")
    return code + "]" * top


def layout(groups: list[str], *, wrap: bool) -> tuple[str, int, str]:
    """Lay pairs out last first, an empty cell between groups; end past the last.

    Also return how many leading groups it leaves out and the decoder, which
    starts on a cell less the last input and ends there, its answer one cell
    right.  Cells are four neighbouring values round zero.  Groups of zero
    cells at the far end are cells the tape has anyway.  With ``wrap`` so are
    those at the near one: an index below it wraps round past the far end.
    """
    width = len(groups[0])
    best = None
    for blank in _LEVEL:
        skip, stop = 0, len(groups)
        while skip < stop - 1 and groups[stop - 1] == blank * (width // 2):
            stop -= 1
        while wrap and skip < stop - 1 and groups[skip] == blank * (width // 2):
            skip += 1
        counts = Counter(
            block[at : at + 2]
            for block in groups[skip:stop]
            for at in range(0, width, 2)
        )
        counts[blank] += 0
        for low in range(-3, 1):
            offset = (_LEVEL[blank] + low - 1) % 4
            cells = {
                pair: low + (level - offset - 1) % 4 for pair, level in _LEVEL.items()
            }
            lift = 1 - low
            decoder = "+" * lift + _ladder(offset, lift + max(cells[p] for p in counts))
            size = len(decoder) + stop - skip
            size += sum((abs(cells[p]) + 1) * count for p, count in counts.items())
            if best is None or size < best[0]:
                best = size, skip, stop, cells, decoder
    assert best is not None
    _, skip, stop, cells, decoder = best
    codes = {p: ("+" if v > 0 else "-") * abs(v) + ">" for p, v in cells.items()}
    text = ">".join(
        "".join(codes[block[at : at + 2]] for at in range(width - 2, -1, -2))
        for block in reversed(groups[skip:stop])
    )
    return text, skip, decoder


def _halve(half: int, stride: int) -> str:
    """Read a bit; on a one, move the group's far ``half`` pairs over its near."""
    code, left, right = read(stride) + "[-", "<" * half, ">" * half
    for _ in range(half):
        code += f"<[-]{left}[-{right}+{left}]{right}"
    return code + right + "]"


def _walk(stride: int) -> str:
    """Spend the cell's count moving that many strides left."""
    return f"[-[-{'<' * stride}+{'>' * stride}]{'<' * stride}]"


def gapped_lookup(
    table: str,
    places: list[int],
    n: int,
    group: int,
    *,
    flip: bool = False,
    wrap: bool = False,
) -> str:
    """Look up ``table`` over the inputs ``places``, ``group`` pairs to a gap.

    The first inputs walk to a gap, any past a byte's worth each move to
    another, the next halve its pairs, and the last picks a row of the one
    left.  ``flip`` lays the groups out in reverse.
    """
    return _gapped(table, places, n, group, flip=flip, wrap=wrap)[1]


def _gapped(
    table: str,
    places: list[int],
    n: int,
    group: int,
    *,
    flip: bool,
    wrap: bool,
    carried: bool = False,
) -> tuple[int, str]:
    """Return how far right the cells reach and :func:`gapped_lookup`'s text.

    ``carried`` finds input 0's byte already in the index, negated for
    ``flip``, and does not read it.
    """
    halvings = group.bit_length() - 1
    moves = max(0, len(places) - 1 - halvings - SUMMED)
    stride = group + 1
    lead = places[: len(places) - 1 - halvings - moves]
    groups = [table[at : at + 2 * group] for at in range(0, len(table), 2 * group)]
    if flip:
        # Within a block that the later moves pick from, the order stays.
        block = 1 << moves
        blocks = [groups[at : at + block] for at in range(0, len(groups), block)]
        groups = [each for block_ in reversed(blocks) for each in block_]
    cells, skip, decoder = layout(groups, wrap=wrap)
    bias = _carried_bias if carried else raw_bias
    before, after = bias(len(lead), skip, flip=flip)
    code = cells + before
    reads = [place - carried for place in lead[carried:]]
    code += sum_inputs(reads, double=True, flip=flip) if reads else ""
    code += after
    code += _walk(stride << moves)
    steps = [
        f"{read(stride)}[-{'<' * (stride << rank)}]" for rank in reversed(range(moves))
    ]
    steps += [_halve(group >> rank + 1, stride) for rank in range(halvings)]
    steps.append(read(stride) + "[-<->]")
    at = lead[-1]
    for step, place in zip(steps, places[len(lead) :], strict=True):
        code += "," * (place - at - 1) + step
        at = place
    code += ("," * (n - 1 - at) + "[-]") * (at < n - 1)
    return cells.count(">"), f"{code}<{decoder}>{add(_ASCII_ZERO, stride)}."


def split_lookup(tables: tuple[str, ...]) -> str:
    """Look up a bit from the first inputs, then each later table by the last.

    Each lookup is laid out left of all the ones before wrote, and the one
    before's answer, left as its digit, is moved to where it would sum its
    first input (:func:`~esolangs.generation.projection.split_chains`).
    """

    def stages(table: str, *, carried: bool) -> list[tuple[int, int, bool, str]]:
        return _split_stage(table, len(table).bit_length() - 1, carried=carried)

    # Cells past a reach: the temporaries of the constant and the print.
    first, *later = tables
    reach, _, _, code = min(
        stages(first, carried=False), key=lambda s: 3 * s[0] + len(s[3])
    )
    for at, table in enumerate(later, 1):
        # A further table's carry crosses this one's reach three times.
        onward = 3 * (at < len(later))
        other, stride, flip, text = min(
            stages(table, carried=True),
            key=lambda s: (1 + onward) * s[0] + 6 * s[1] + len(s[3]),
        )
        away = reach + other + 2 * stride + 4
        carry = away - other
        move = "<" * carry + "+-"[flip] + ">" * carry
        code = f"{code[:-1]}[-{move}]{'<' * away}{text}"
        reach = other
    return code


def _split_stage(
    table: str, n: int, *, carried: bool
) -> list[tuple[int, int, bool, str]]:
    """Return each lookup's reach, stride, flip and text."""
    kept = essential_inputs(table, n)
    places = kept if len(kept) > 1 else list(range(n))
    values = read_at(table, places, n)
    found = []
    for halvings in range(min(WIDEST.bit_length(), len(places) - 1)):
        for flip, wrap in product((False, True), repeat=2):
            if wrap and len(places) - 1 - halvings > SUMMED:
                continue
            reach, code = _gapped(
                values,
                places,
                n,
                1 << halvings,
                flip=flip,
                wrap=wrap,
                carried=carried,
            )
            found.append((reach, (1 << halvings) + 1, flip, code))
    return found


def _carried_bias(width: int, skip: int, *, flip: bool) -> tuple[str, str]:
    """Return :func:`~.raw_index.raw_bias` with the first digit already in.

    What goes before it is then doubled once fewer.
    """
    total = (_ASCII_ZERO + 1 if flip else -_ASCII_ZERO) * ((1 << width) - 1) - skip
    step = 1 << (width - 1)
    return min(
        (
            (add(before), add(total - before * step))
            for before in range(-(128 // step) - 1, 128 // step + 2)
        ),
        key=lambda parts: len(parts[0] + parts[1]),
    )


def lookups(table: str, places: list[int], n: int) -> list[str]:
    """Return the lookups with each width of group and order.

    Those that wrap round, for up to 255 strides, go last.
    """
    return [
        gapped_lookup(table, places, n, 1 << halvings, flip=flip, wrap=wrap)
        for wrap in (False, True)
        for flip in (False, True)
        for halvings in range(min(WIDEST.bit_length(), len(places) - 1))
        if not wrap or len(places) - 1 - halvings <= SUMMED
    ]


def counted_lookup(
    table: str,
    places: list[int],
    n: int,
    spell: Callable[[str, list[bool], list[int], int, str], str],
) -> str | None:
    """Walk one answer for each number of inputs matching a row.

    The row is all ones for a symmetric table and the odd one out where all
    other rows agree.  ``spell`` takes the answers by count, whether each of
    ``places`` counts ones or zeros, the places, ``n`` and the print.  The
    complemented answers race under :data:`FLIPPED_PRINT`.
    """
    width = len(places)
    row = (1 << width) - 1
    outputs = symmetric_outputs(table, width)
    if outputs is None:
        ones = table.count("1")
        if ones not in (1, len(table) - 1):
            return None
        odd = "01"[ones == 1]
        row = table.index(odd)
        outputs = "10"[ones == 1] * width + odd
    matches = [bool(row >> i & 1) for i in reversed(range(width))]
    flipped = outputs.translate(str.maketrans("01", "10"))
    return min(
        (
            spell(answers, counts, places, n, tail)
            for plain, tail in ((outputs, PRINT), (flipped, FLIPPED_PRINT))
            for answers, counts in (
                (plain, matches),
                (plain[::-1], [not match for match in matches]),
            )
        ),
        key=len,
    )


def classed_lookup(
    truth_table: str,
    n: int,
    spell: Callable[[str, list[bool], list[int], int, str, list[int]], str],
) -> list[str]:
    """Walk one answer for each weighted sum; a negative weight counts zeros.

    Inputs the table cannot tell apart share a weight, and the weighted sum
    of the set ones indexes the answers; ``spell`` takes those weights last.
    An index past a byte is left out.
    """
    programs = []
    for signed, _, outputs in signed_sums(input_weights(truth_table, n)):
        if len(outputs) > 255:
            continue
        places = [i for i, weight in enumerate(signed) if weight]
        matches = [weight > 0 for weight in signed if weight]
        weights = [abs(weight) for weight in signed if weight]
        flipped = outputs.translate(str.maketrans("01", "10"))
        programs += [
            spell(answers, matches, places, n, tail, weights)
            for answers, tail in ((outputs, PRINT), (flipped, FLIPPED_PRINT))
        ]
    return programs


def match_offset(matches: list[bool], weights: list[int] | None = None) -> int:
    """Return what turns the signed sum of raw inputs into how many match."""
    return sum(
        weight * (-_ASCII_ZERO if match else _ASCII_ZERO + 1)
        for match, weight in zip(matches, weights or [1] * len(matches), strict=True)
    )


def add_each(
    places: list[int], matches: list[bool], weights: list[int] | None = None
) -> str:
    """Add each raw input to the cell its weight over, or take it off."""
    code, at = ">", 0
    for match, place, weight in zip(
        matches, places, weights or [1] * len(places), strict=True
    ):
        code += "," * (place - at + 1) + f"[-<{'+-'[not match] * weight}>]"
        at = place + 1
    return code + "<"


def counted(
    outputs: str,
    matches: list[bool],
    places: list[int],
    n: int,
    tail: str,
    weights: list[int] | None = None,
) -> str:
    """Walk to the answer for how many inputs equal their bit of ``matches``."""
    if weights is not None:
        total = add_each(places, matches, weights)
    elif len(set(matches)) == 1:
        total = sum_inputs(places, double=False, flip=not matches[0])
    else:
        total = add_each(places, matches)
    # Empty cells at the far end are on the tape anyway.
    code = "".join("+" * int(bit) + ">>" for bit in reversed(outputs)).lstrip(">")
    code = code[:-1] + add(match_offset(matches, weights)) + total
    return f"{code}{rest(places, n)}{_walk(2)}<{tail}"


def copy_input(place: int, n: int, bias: int) -> str:
    """Print the raw input at ``place``, or 97 less it."""
    trailing = n - 1 - place
    code = "," * (place + 1) + ("<" + "," * trailing + ">") * (trailing > 0)
    flip = "[->-<]>" + add(2 * _ASCII_ZERO + 1)
    return code + flip * bias + "."


def parity_lookup(places: list[int], n: int, bias: int) -> str:
    """Spend the raw inputs' sum by two, stepping off a cell left if it is odd.

    The head then reaches the preset 1 or the 0 beside it.
    """
    code = "+>>" + sum_inputs(places, double=False) + "+" * bias
    return f"{code}{rest(places, n)}[-[->]<]<{PRINT}"


def rest(places: list[int], n: int) -> str:
    """Read the inputs past the last of ``places`` two cells right."""
    trailing = n - 1 - places[-1]
    return (">>" + "," * trailing + "<<") * (trailing > 0)
