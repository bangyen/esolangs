"""Decode stored input bits with forward prefix labels and backward word labels."""

from collections import Counter
from collections.abc import Sequence
from itertools import count
from typing import NamedTuple

#: The answer byte (ASCII ``1`` / ``0``, low bit first) where a and b are both 1.
ONE, ZERO = r"\^\\\^\\^\\", r"^\\\\^\\^\\"


class BankShape(NamedTuple):
    selector: int
    prefix: int
    suffix: int


def bank_shape(n: int) -> BankShape:
    """Leave enough positions for every suffix word to occur uniformly."""
    suffix = n.bit_length() - 1
    while (1 << suffix) + 2 * suffix > n:
        suffix -= 1
    # Half the inputs select, within 1% of the best on random tables, but the row
    # they set stays under 4n cells, 1.5% off the best at n=14 and 1.1% at 16.
    selector = min(n // 2, n.bit_length() + 1)
    return BankShape(selector, n - selector - suffix, suffix)


def _word_levels(words: list[int], suffix: int) -> list[set[int]]:
    """Return each level's words, from one bit to the whole suffix."""
    levels = [set(words)]
    for level in reversed(range(1, suffix + 1)):
        alphabet = 1 << (1 << (level - 1))
        levels.append({half for word in levels[-1] for half in divmod(word, alphabet)})
    return levels[::-1]


def bank_lookup(
    table: str,
    inputs: Sequence[int],
    n: int,
) -> str:
    """Return the program for ``table`` over the ``inputs`` that it reads of ``n``.

    The first inputs step tape a right, setting each cell they pass, so the row
    of ones ends at their number.  A group's words are tried from the far end
    of the row down, and the first over a one is the row's.
    """
    selector, prefix, suffix = bank_shape(len(inputs))
    width = 1 << suffix
    choices = 1 << selector
    groups = 1 << prefix
    words = [int(table[i : i + width], 2) for i in range(0, len(table), width)]
    levels = _word_levels(words, suffix)
    # The words that the groups name most take the one-digit labels.
    names = [(suffix, word) for word, _ in Counter(words).most_common()]
    names += [
        (level, word) for level in range(1, suffix) for word in sorted(levels[level])
    ]
    # Inward scan: the row's words take odd labels (landing after the leaves),
    # most used first; the halves below take even ones, decoded before them.
    top = [name for name in names if name[0] == suffix]
    low = [name for name in names if name[0] != suffix]
    labels = {name: str(2 * i + 1) for i, name in enumerate(top)}
    labels.update({name: str(2 * i) for i, name in enumerate(low)})
    odd = count(2 * len(top) + 1, 2)
    zero_p, one_p, end = (str(next(odd)) for _ in range(3))
    printers = {0: zero_p, 1: one_p}
    assert prefix >= 1
    out: list[str] = []

    def emit(token: str) -> None:
        if out and out[-1][-1].isdigit() and token[0].isdigit():
            out.append(" ")
        out.append(token)

    # B stores the inputs with a one before the suffix.
    kept = set(inputs)
    ones = {inputs[selector + prefix]}
    emit("v^")
    for i in range(n):
        if i in ones:
            emit("v>")
        emit("/>///////" if i in kept else "/" * 8)
    emit("<" * (len(inputs) + 2))
    for i in range(1, selector + 1):
        label = str(next(odd))
        emit(f">{label}{'}^' * (choices >> i)}{label}")

    def tree(depth: int, group: int) -> None:
        emit(">")
        if depth == 0:
            # Pointer on the row's end s, cells 0..s set: entry s meets cell -1.
            for index in range(choices):
                emit("{" + labels[suffix, words[index * groups + group]])
            return
        zero = str(next(odd))
        emit(zero)
        tree(depth - 1, 2 * group + 1)
        emit(zero)
        tree(depth - 1, 2 * group)

    tree(prefix, 0)
    for level in range(1, suffix + 1):
        for word in sorted(levels[level]):
            # A row's word lands on cell -1: step back onto cell 0's one.
            emit(labels[level, word] + ("}>" if level == suffix else ">"))
            left, right = divmod(word, 1 << (1 << (level - 1)))
            if level == 1:
                emit(f"{printers[left]}v{printers[right]}")
            else:
                emit(f"{labels[level - 1, right]}v{labels[level - 1, left]}")
    for label, printer in (zero_p, ZERO), (one_p, ONE):
        emit(label)
        emit("v" + printer)
        emit(end)
    return "".join(out)
