"""Decode stored input bits with forward prefix labels and backward word labels."""

from collections.abc import Callable, Sequence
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
    # A third of the inputs select: at n=5..18 this is the best width on
    # random tables but n=11 (1.4% off); the old cap of 3 lost 21.8% at
    # n=18 (notes/counting/banksweep.py).
    selector = n // 3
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
    """Return the program for ``table`` over the ``inputs`` that it reads of ``n``."""
    selector, prefix, suffix = bank_shape(len(inputs))
    width = 1 << suffix
    choices = 1 << selector
    groups = 1 << prefix
    words = [int(table[i : i + width], 2) for i in range(0, len(table), width)]
    levels = _word_levels(words, suffix)
    entries = [
        (level, word)
        for level in range(1, suffix + 1)
        for word in sorted(levels[level])
    ]
    labels = {entry: str(2 * i) for i, entry in enumerate(entries)}
    out: list[str] = []

    def emit(token: str) -> None:
        if out and out[-1][-1].isdigit() and token[0].isdigit():
            out.append(" ")
        out.append(token)

    # B stores the input sequence with a one sentinel before the suffix.
    kept = set(inputs)
    sentinel = inputs[selector + prefix]
    emit("v^")
    for i in range(n):
        if i == sentinel:
            emit("v>")
        emit("/>///////" if i in kept else "/" * 8)
    emit("<" * (len(inputs) + 2))
    next_label = 9

    def tree(depth: int, rank: int, leaf: Callable[[int], None]) -> None:
        nonlocal next_label
        if depth == 0:
            leaf(rank)
            return
        zero = str(next_label)
        next_label += 2
        emit(">")
        emit(zero)
        tree(depth - 1, 2 * rank + 1, leaf)
        emit(zero)
        tree(depth - 1, 2 * rank, leaf)

    def set_selector(index: int) -> None:
        emit("}" * (2 + index) + "^" + "{" * (1 + index))
        emit("3")

    def dispatch(group: int) -> None:
        emit(">}}")
        for index in range(choices):
            if index:
                emit("}")
            emit(labels[suffix, words[index * groups + group]])

    tree(selector, 0, set_selector)
    for level, word in entries:
        emit(labels[level, word] + ">")
        left, right = divmod(word, 1 << (1 << (level - 1)))
        # An odd printer jump takes a zero bit, an even word jump a one.
        if level == 1:
            emit(f"{5 + 2 * left}v{5 + 2 * right}")
        else:
            emit(f"{labels[level - 1, right]}v{labels[level - 1, left]}")
    emit("3")
    emit("{")
    tree(prefix, 0, dispatch)
    # The last printer falls through to the end.
    for label, printer in ("5", ZERO), ("7", ONE):
        emit(label)
        emit("v" + printer)
        emit("1")
    return "".join(out)
