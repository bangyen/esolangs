"""Decode stored input bits with forward prefix labels and backward word labels."""

from collections import Counter
from collections.abc import Callable, Sequence
from itertools import count, product
from typing import NamedTuple

#: The answer byte (ASCII ``1`` / ``0``, low bit first) where a and b are both 1.
ONE, ZERO = r"\^\\\^\\^\\", r"^\\\\^\\^\\"
#: The seven bits both bytes end in, entered with a = 0 and b = 1.  Bits go out
#: low first (the interpreter's LSB-first Decision, which ONE and ZERO already
#: rely on), so the answer bit is the first and the last seven are shared.
TAIL = r"\\\^\\^\\"


def emit_printers(p0: str, p1: str, end: str, emit: Callable[[str], None]) -> None:
    """Emit both printers, entered with a = 1 and b = 0, sharing one TAIL.

    ``v`` sets b and each prints its first bit; the 0 printer's odd ``end``
    jumps past the 1 printer's to TAIL.
    """
    for token in (p0, "v^\\", end, p1, "v\\^", end, TAIL):
        emit(token)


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
    emit_printers(zero_p, one_p, end, emit)
    return "".join(out)


def marker_lookup(table: str, inputs: Sequence[int], n: int) -> str | None:
    """Return the bank program keeping one marker on tape a, or ``None``.

    The selector steps a's pointer over empty cells, a 1 only under it for the
    skip tests and a fixed 1 at a(0), so the leaf scan fires on a = 1 and the
    words take even labels.  The words sit first, behind one odd skip label,
    and land with a = 1; the halves and printers share the odd labels, so a
    constant half jumps straight to its printer.  The inputs are stored leftward,
    so nothing rewinds; a selector input is read into the cell under b and steps
    the marker at once.  The last tree level needs no constant 1: under the
    marker a 1 branch keeps b, and a 0 one sets it with ``v``.  Only suffix-2
    shapes.
    """
    m = len(inputs)
    selector, prefix, suffix = bank_shape(m)
    if suffix != 2:
        return None
    choices = 1 << selector
    leaves = _leaf_words(table, selector, prefix)
    freq = Counter(leaves)
    top = {word: str(2 * i) for i, (word, _) in enumerate(freq.most_common())}
    halves: Counter[str] = Counter()
    for word in freq:
        halves[word[:2]] += 1
        if word not in ("0000", "1111"):
            halves[word[2:]] += 1
    xs = [half for half in ("01", "10") if halves[half]]
    # Odd labels by use, one-digit to the most used.
    names: Counter[str] = Counter()
    names["P0"] = 2 + halves["00"] + sum(half.count("0") for half in xs)
    names["P1"] = 1 + halves["11"] + sum(half.count("1") for half in xs)
    for half in xs:
        names[half] = 1 + halves[half]
    names["END"] = names["J"] = 2
    nodes = (1 << prefix) - 1
    for j in range(selector):
        names[f"S{j}"] = 2
    for j in range(nodes):
        names[f"T{j}"] = 2
    odd = count(1, 2)
    lab = {name: str(next(odd)) for name, _ in names.most_common()}
    printer = {"0": lab["P0"], "1": lab["P1"]}
    half_label = {"00": lab["P0"], "11": lab["P1"]} | {half: lab[half] for half in xs}
    out: list[str] = []

    def emit(token: str) -> None:
        if out and out[-1][-1].isdigit() and token[0].isdigit():
            out.append(" ")
        out.append(token)

    emit(lab["J"])
    for word in freq:  # entered with a = b = 1
        if word in ("0000", "1111"):  # b := 0, then the printer
            emit(top[word])
            emit("v")
            emit(printer[word[0]])
            continue
        emit(top[word])
        emit(">")
        emit(half_label[word[:2]])
        emit("v")
        emit(half_label[word[2:]])
    for half in xs:  # s1 or not s1
        emit(lab[half])
        emit(">")
        emit(printer[half[0]])
        emit("v")
        emit(printer[half[1]])
    emit(lab["J"])
    emit("v^}^")  # b0 = 1, the marker a0 = 1, the first test cell a1 = 1
    first = 2 + prefix  # the first selector input's place in ``inputs``
    for i in range(n):
        if i not in inputs:
            emit("////////")
        elif (p := inputs.index(i)) >= first:
            # Read into the cell under b and step the marker at once.
            label = lab[f"S{selector - 1 - (p - first)}"]
            emit("/")
            emit(label)
            emit("^" + "}" * (1 << (p - first)) + "^")
            emit(label)
            emit("///////")
        else:
            emit("/<///////")
    node = iter(range(nodes))
    leaf = iter(leaves)

    def tree(depth: int, bit: int = 0) -> None:
        if depth < prefix:
            emit(">")
        elif not bit:
            emit("v")  # b := 1 NAND 0 under the marker; a 1 stays
        if depth == prefix:
            for _ in range(choices):
                emit("{")
                emit(top[next(leaf)])
            return
        label = lab[f"T{next(node)}"]
        emit(label)
        tree(depth + 1, 1)
        emit(label)
        tree(depth + 1, 0)

    tree(0)
    emit_printers(lab["P0"], lab["P1"], lab["END"], emit)
    return "".join(out)


def _leaf_words(table: str, selector: int, prefix: int) -> list[str]:
    """Return each group's words in tree order, a prefix bit 1 before 0.

    A word lists the answers at (s0, s1) = 00, 01, 10, 11; s1 is the first
    input stored, s0 the second, then the prefix and selector inputs.  Entry
    e's selector bits weigh 2^j for bit selector-1-j of e: reversed.
    """
    m = selector + prefix + 2
    reverse = [int(f"{e:0{selector}b}"[::-1], 2) for e in range(1 << selector)]
    leaves = []
    for bits in product((1, 0), repeat=prefix):
        high = sum(bit << (selector + k) for k, bit in enumerate(bits))
        leaves += [
            "".join(
                table[s1 << (m - 1) | s0 << (m - 2) | high | low]
                for s0 in (0, 1)
                for s1 in (0, 1)
            )
            for low in reverse
        ]
    return leaves
