"""Resource bounds for the counted, shared and word layouts."""

from esolangs.languages.monotonic_boolfuck.generator import (
    _FLAT_PRINT,
    _PRINT_BLOCK,
    suffix_bits,
)
from esolangs.runtime.brackets import match_brackets


def _is_shared(source: str) -> bool:
    return source.endswith("]]>" + _PRINT_BLOCK)


def _is_flat(source: str) -> bool:
    return source.endswith(_FLAT_PRINT)


def _is_counted(n: int, source: str) -> bool:
    return f",>,,,,,,,<[{'>' * (2 * n + 3)}]" in source


def execution_terms(n: int, source: str) -> dict[str, int]:
    """C: the counted route's ceiling applies.  E: any other program's longest run.

    A tree's or word's is its longest path, a flat tape's all ones: each loop
    is retested once.  The shared route's guards retest at most two an input.
    """
    if _is_counted(n, source):
        return {"C": 1, "E": 0}
    if _is_flat(source):
        return {"C": 0, "E": len(source) + source.count("[")}
    if _is_shared(source):
        return {"C": 0, "E": len(source) + 2 * n}
    if "[,,,,,,,,>]" in source:
        # A constant's loop drains a byte and retests once an input.
        return {"C": 0, "E": len(source) + 11 * n - 10}
    return {"C": 0, "E": _word_path(source)}


def _word_path(source: str) -> int:
    """Return the most commands on a path of a word program or a tree.

    A taken loop costs its body and three: both brackets and the retest.  A
    node is ``[one]>[zero]``, one arm taken; a reader loop stands alone.
    """
    frames = [0]
    ones: list[int] = []
    second: list[bool] = []
    for at, command in enumerate(source):
        if command == "[":
            second.append(source[max(at - 2, 0) : at] == "]>")
            frames.append(0)
        elif command != "]":
            frames[-1] += 1
        else:
            steps = frames.pop()
            if source[at + 1 : at + 3] == ">[":
                ones.append(steps)
                second.pop()
                continue
            if second.pop():
                # The arm not taken still runs its ``[``.
                steps = max(steps, ones.pop()) + 1
            frames[-1] += steps + 3
    return frames[0]


def _stride_workspace(n: int, source: str) -> int:
    """Return an unshared program's exact peak over its rows.

    Nothing is cleared, so the tape peaks at the end: at most a cell a ``1``
    and three an input, each at its address's width.  Control peaks with
    24 and 7 of a byte held after its first read, or with 48 and 7 of the
    answer held before its last print.
    """
    jumps = match_brackets(source)
    peak = 0
    # A path: next command, cell, set cells, reads, prints and peak control.
    paths = [(0, 0, frozenset[int](), 0, 0, 0)]
    while paths:
        at, cell, ones, reads, prints, control = paths.pop()
        marks = set(ones)
        while at < len(source):
            command = source[at]
            at += 1
            if command in "<>":
                cell += 1 if command == ">" else -1
            elif command == "1":
                marks.add(cell)
            elif command == ";":
                prints += 1
            elif command == ",":
                if reads % 8 == 0:
                    paths.append((at, cell, frozenset(marks), reads + 1, 0, control))
                if reads % 8 in (0, 4, 5):
                    marks.add(cell)
                reads += 1
            elif (command == "[") != (cell in marks):
                at = jumps[at - 1] + 1
            if reads % 8 == 1 or prints in (6, 7):
                held = 10 if reads % 8 else 11
                control = max(control, _bits(at) + _bits(cell) + held)
        peak = max(peak, control + sum(map(_bits, marks)))
    return peak + _bits(n)


def _shared_workspace(n: int, source: str) -> int:
    """Bound a one-pass layout's tape, pointer, PC, buffers and cursor."""
    if not _is_shared(source):
        return _stride_workspace(n, source)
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
    """V: the counted route's maximum.  W: any other program's bound."""
    if not _is_counted(n, source):
        return {"V": 0, "W": _shared_workspace(n, source)}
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
    return {"V": tape + control + _bits(n), "W": 0}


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
