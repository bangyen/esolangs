"""A function tree picks one word of rows, held as a Gaussian integer.

A word of ``2H`` rows is ``z``, whose binary digit ``2^(H-1-k)`` has row ``2k``
as its real part and row ``2k + 1`` as its imaginary one.  The last input picks
the part, and a loop drops the top digit and doubles until the one wanted
leads.  All words share that reader
([ablations.gaussian_words]).
"""

from esolangs.generation.helpers import subtree_ids

_ONE = "ici*"
_REAL, _IMAGINARY = 0, 1
#: A digit: its axis and its sign.
_Unit = tuple[int, int]
#: Every way to turn and reflect the held value, shortest first.
_TURNS = ("", "c", "i*", "i*c", "ci*", "ci*c", "i*i*", "ci*i*")


def suffix_bits(inputs: int) -> int:
    """Fit a word of at most 16n rows, so a run takes O(n) steps."""
    return min(inputs - 1, inputs.bit_length() + 3)


def _turn(state: tuple[_Unit, _Unit], code: str) -> tuple[_Unit, _Unit]:
    """Follow the digit ``i+`` adds now, and the one it would after ``i*``."""
    now, then = state
    for token in code.replace("i*", "t"):
        flipped = now[0], -now[1]
        now, then = (then, flipped) if token == "t" else (flipped, then)
    return now, then


def _number(real: str, imaginary: str, lean: int) -> str:
    """Push ``real + imaginary * i`` by signed binary digits.

    The stack holds z turned or reflected, so that ``i+``, the one cheap
    addition, adds a digit of either axis and sign.  With ``x`` in (-2, 2)
    the rest of an axis in units of its next digit, that digit is x's sign once
    four more bits put ``|x|`` at ``(9 + cost)/16``, ``cost`` the 2 to 5
    characters it takes to add, and 0 before: at most 15/16 is left to the
    digits below, enough as they sum to 1.  ``lean`` is the free sign the
    state starts with.
    """
    axes = "0" + real + "0000", "0" + imaginary + "0000"
    rest = [0, 0]
    state: tuple[_Unit, _Unit] | None = None
    code: list[str] = []
    for k in range(len(real) + 1):
        if state is not None:
            code.append(":+")
        first = _REAL if state is None else state[0][0]
        for axis in (first, 1 - first):
            bits = axes[axis]
            rest[axis] = 2 * rest[axis] + int(bits[k])
            x = 16 * rest[axis] + int(bits[k + 1 : k + 5], 2)
            digit = axis, -1 if x < 0 else 1
            turn = ""
            if state is not None:
                turn = "" if state[0][0] == axis else "i*"
                if _turn(state, turn)[0] != digit:
                    turn += "c"
            if abs(x) < 11 + len(turn):
                continue
            rest[axis] -= digit[1]
            if state is None:
                state = digit, (1 - axis, lean)
                code.append("i")
            else:
                state = _turn(state, turn)
                code.append(turn + "i+")
    assert state is not None
    upright = (_IMAGINARY, 1), (_REAL, 1)
    code.append(next(turn for turn in _TURNS if _turn(state, turn) == upright))
    return "".join(code)


def _word(rows: str) -> str:
    """Push one word; all ones is 1 + i in units of 2^H, which doubling keeps."""
    if "1" not in rows:
        return "iic+"
    code = min((_number(rows[::2], rows[1::2], lean) for lean in (1, -1)), key=len)
    if "0" not in rows:
        # 2^H is 2 squared bl(H) - 1 times, as H is a power of two.
        doublings = (len(rows) // 2).bit_length() - 1
        ones = "i" + _ONE + "+" + _ONE + ":+" + ":*" * doublings + "*"
        return min(code, ones, key=len)
    return code


def reader(gaps: list[int], k: int) -> str:
    """Read the last ``k`` inputs and print their digit of the word on top."""
    tail = gaps[-k - 1 :]
    index = ":+".join(
        "B$" * gap + "B" + "+" * (i > 0) for i, gap in enumerate(tail[:-2])
    )
    return "".join(
        (
            ")" + index,
            "B$" * tail[-2],
            "(icB^*:c+",  # Twice the real part of z or of -iz, below 2 over 2^H.
            "B$" * tail[-1],
            _ONE + ":+/" + ":*" * (k - 1) + "*",
            "))",
            f"[(({_ONE}<p]",
            f"[((:{_ONE}<ii**+:+)ii*+:)?]",
            "(:)?",
        )
    )


def word_lookup(table: str, gaps: list[int], k: int) -> str:
    """Build the program for an essential table.

    ``gaps[i]`` ignored inputs come before input i, the last after them all.
    """
    high = len(gaps) - 1 - k
    ids = subtree_ids(table)
    out: list[str] = []
    pending: list[tuple[int, int] | str] = [(0, 0)]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            out.append(item)
            continue
        depth, index = item
        if depth == high or ids[depth][index] < 2:
            drained = sum(gaps[depth:high]) + high - depth
            start = index << (high - depth + k)
            out.append("B$" * drained + _word(table[start : start + (1 << k)]))
            continue
        zero, one = (depth + 1, 2 * index), (depth + 1, 2 * index + 1)
        out.append("B$" * gaps[depth])
        if ids[zero[0]][zero[1]] == ids[one[0]][one[1]]:
            out.append("B$")
            pending.append(zero)
        else:
            out.append("[")
            pending.extend(("]B?", one, "][", zero))
    return "".join(out) + reader(gaps, k)
