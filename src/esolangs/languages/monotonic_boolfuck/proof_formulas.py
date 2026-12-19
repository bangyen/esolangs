"""Resource bounds for the counted, shared and word layouts."""

from esolangs.languages.monotonic_boolfuck.generator import (
    _FLAT_PRINT,
    _PRINT_BLOCK,
    _WORD_PRINT,
    suffix_bits,
)


def _is_shared(source: str) -> bool:
    return source.endswith("]]>" + _PRINT_BLOCK)


def _is_flat(source: str) -> bool:
    return source.endswith(_FLAT_PRINT)


def execution_terms(n: int, source: str) -> dict[str, int]:
    """Bound the run: a word program's longest, else source plus guard retests."""
    if source.endswith(_WORD_PRINT):
        return {"E": _word_path(source)[0]}
    return {"E": len(source) + 2 * n if (_is_shared(source) or _is_flat(source)) else 0}


def _word_path(source: str) -> tuple[int, int]:
    """Return the most commands, and the most ``1`` commands, on a word program's path.

    A taken loop costs its body and three: both brackets and the retest.  A
    node is ``[one]>[zero]``, one arm taken; a reader loop stands alone.
    """
    frames = [(0, 0)]
    ones: list[tuple[int, int]] = []
    second: list[bool] = []
    for at, command in enumerate(source):
        steps, marks = frames[-1]
        if command == "[":
            second.append(source[max(at - 2, 0) : at] == "]>")
            frames.append((0, 0))
        elif command != "]":
            frames[-1] = steps + 1, marks + (command == "1")
        else:
            frames.pop()
            if source[at + 1 : at + 3] == ">[":
                ones.append((steps, marks))
                second.pop()
                continue
            if second.pop():
                # The arm not taken still runs its ``[``.
                other = ones.pop()
                steps, marks = max(steps, other[0]) + 1, max(marks, other[1])
            frames[-1] = frames[-1][0] + steps + 3, frames[-1][1] + marks
    return frames[0]


def _word_workspace(n: int, source: str) -> int:
    """Bound the tape of one path: its ones, one bit an input, all right of 0."""
    k = suffix_bits(n)
    address = _bits((2 << k) + 3 * (n - k) + 3)
    cells = _word_path(source)[1] + n
    return (cells + 1) * address + _bits(len(source)) + _bits(n) + 11


def _shared_workspace(n: int, source: str) -> int:
    """Bound a one-pass layout's tape, pointer, PC, buffers and cursor."""
    if source.endswith(_WORD_PRINT):
        return _word_workspace(n, source)
    if not (_is_shared(source) or _is_flat(source)):
        return 0
    length = len(source)
    setup_ones = source.partition("[")[0].count("1")
    return (setup_ones + 2 * n + 1) * _bits(-length) + _bits(length) + _bits(n) + 11


def _bits(value: int) -> int:
    return (value.bit_length() or 1) + (value < 0)


def _fixed_cells(n: int, width: int) -> int:
    # Absolute addresses j*width + 0,2,...,2n. All except zero also pay a sign bit.
    cells = (n + 1) ** 2
    bits = 2 * cells - 1
    cut = 2
    while cut <= n * width + 2 * n:
        whole, rest = divmod(cut, width)
        shorter = whole * (n + 1) + min(n + 1, (rest + 1) // 2)
        bits += cells - shorter
        cut *= 2
    return bits


def workspace_terms(n: int, source: str) -> dict[str, int]:
    """Price the counted maximum V and the current shared source's bound W."""
    shared = _shared_workspace(n, source)
    if n < 3:
        return {"V": 0, "W": shared}
    width = 2 * n + 3
    top = (n + 1) * width - 1
    length = 5 * n**2 + 27 * n + 16
    setup = 3 * n**2 + 8 * n + 6
    tape = _fixed_cells(n, width)
    tape += sum(_bits(k * width - top) for k in range(n + 1) if k != n - 1)
    control = _bits(length - 1) + _bits(2 - width) + 11
    for i in range(n):
        pc = setup + i * (width + 14)
        ptr = i * width + 3 + 2 * i - top
        tape += _bits(ptr)
        # The first read leaves 24 with seven bits buffered. The next move
        # keeps those buffers and can cross a cursor-width boundary.
        control = max(
            control,
            _bits(pc + 1) + _bits(ptr) + 10,
            _bits(pc + 2) + _bits(ptr + 1) + 10,
        )
    return {"V": tape + control + _bits(n), "W": shared}


def _one_zero_body(height: int) -> int:
    """Exact tree body length for a height-``height`` subtree with one zero."""
    return 4 * height * height + 27 * height + 2


def _tree_zero_max(height: int, zeros: int) -> int:
    """Exact max tree body length for ``zeros`` zeros in height ``height``."""
    level = zeros.bit_length() - 1
    extra = zeros - (1 << level)
    return (
        21 * (zeros - 1)
        + 2 * extra * _one_zero_body(height - level - 1)
        + ((1 << level) - extra) * _one_zero_body(height - level)
    )


def _word_length(n: int) -> int:
    """Length of a word program with no zeros and no subtable repeated."""
    k = suffix_bits(n)
    return (3 << n) + (20 << (n - k)) + (2 << k) + n + 12 * k - 9


def min_flat_zeros(n: int) -> int:
    """Smallest zero count Z where the max tree reaches the flat or word length."""
    target_base = (5 << n) + 13 * n + 10 if n < 5 else _word_length(n)
    zeros = 1
    while 2 + _tree_zero_max(n, zeros) < target_base - zeros:
        zeros += 1
    return zeros


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Return the zero-count deficit Z and the words' tree and reader H."""
    words = _word_length(n) - (3 << n) if n >= 5 else 0
    return {"H": words, "Z": min_flat_zeros(n)}
