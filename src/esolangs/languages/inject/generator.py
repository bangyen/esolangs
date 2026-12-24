"""Inject Boolean program generator: a loop that halves the table by each input.

``t`` holds the table, and each pass reads an input and keeps one half of it
(:func:`_loop`), until the read past the last input ends the loop.  From eight
inputs a symbol stands for five rows, expanded first (:func:`_packed`).  A
table that few states answer races a loop that moves a state letter
(:func:`_walk`): two adjacent ones at n=12, 1,092 -> 141 chars.  Ignored
inputs before the first essential one are read ahead of the loop, all of them
for a constant.

A width the program misses takes a chunked lookup (:func:`_inject_banded`).

Size:
    At most T + 92 characters from n=2 (the loop);
    n=8 constant zero: 92 chars; n=8 parity: 135 chars, n=8 and: 132 chars;
    n=4 random 1847: 108 chars,
    n=10 random 1847: 480 chars, n=12 random 1847: 1,092 chars.

Decisions:
    Counted regex repetition uses the spec-permitted optional Python feature
    ([ablations.counted_repetition]).
"""

import string

from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _validate_truth_table, short_name
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    WeightedLookup,
    essential_inputs,
    input_weights,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.runtime._program import Program

__all__ = ["inject"]


_ALPHABET = string.ascii_letters
_CONSTANTS = {"o", "t", "z"}


class _Names:
    """Hand out globally unique short labels and retain escape order."""

    def __init__(self, n: int) -> None:
        self.next = 0
        self.inputs = [self.fresh() for _ in range(n)]
        self.escapes: list[str] = []

    def fresh(self) -> str:
        """Return the next label not reserved for an answer constant."""
        while (name := short_name(self.next, _ALPHABET)) in _CONSTANTS:
            self.next += 1
        self.next += 1
        return name


def _halve(names: _Names, halvings: list[tuple[int, str]]) -> list[str]:
    """Narrow ``t`` by each ``(half, input name)``: a zero keeps the front half."""
    lines: list[str] = []
    for half, input_name in halvings:
        one = names.fresh()
        zero = names.fresh()
        # Counted repetition is licensed as an optional regex feature; Python
        # supports it.
        pattern = f".{{{half}}}" if half > 4 else "." * half
        # A zero skips the prefix deletion; a one skips the suffix deletion.
        lines += [
            f"skipq {input_name} z",
            f"{one};",
            "inject t=^" + pattern + "/",
            f"{one};",
            f"skipq {input_name} o",
            f"{zero};",
            "inject t=" + pattern + "$/",
            f"{zero};",
        ]
    return lines


def inject(truth_table: str, width: int | None = None) -> str:
    """Build an Inject program computing ``truth_table``.

    Reads ``n`` lines and writes the entry plus a newline.  Width selects a
    chunked lookup with an O(n) floor where the program does not fit; complete
    commands never split.
    """
    programs = _programs(truth_table)
    if width is None:
        return min(programs, key=len)
    if fitting := [text for text in programs if grid_width(text) <= width]:
        return min(fitting, key=len)
    n = len(truth_table).bit_length() - 1
    return min(*programs, _inject_banded(input_weights(truth_table, n)), key=grid_width)


def _programs(truth_table: str) -> list[str]:
    """Return each construction's program, behind the reads it can drop."""
    n = _validate_truth_table(truth_table)
    # The loops run to the end of input, so only leading reads can be dropped.
    first = next(iter(essential_inputs(truth_table, n)), n)
    reads = "readto c\n" * first
    if first == n:
        return [f"{reads}send t\nt;\n{truth_table[0]}\nt;\nc;\nc;"]
    table = truth_table[: 1 << n - first]
    rows = _bit_reversed(table)
    programs = [_loop([], rows)]
    if len(rows) >= _PACKS_FROM:
        programs.append(_loop(*_packed(rows)))
    if (found := machine(table)) is not None:
        programs.append(_walk(found))
    return [reads + program for program in programs]


def _loop(expand: list[str], text: str) -> str:
    """One loop reads every input and halves ``t`` by it, until EOF.

    ``readto c`` fills block ``c`` with the bit, which ``inject`` rewrites
    into the command ``inject t=^.{bit}/``; run in place, it drops the
    first character on a one, then ``(.).?`` keeps every other character.
    So the first input picks the low position bit: ``t`` holds row ``r`` at
    ``r``'s bit reversal.  The read past the last input empties ``c``, the
    command with it, and ``skipif c`` falls out of the loop to ``send t``.
    """
    return "\n".join(
        [
            *expand,
            "L;",
            "readto c",
            r"inject c=(.+)/inject t=^.{\1}/",
            "c;",
            "c;",
            r"inject t=(.).?/\1",
            "skipif c",
            "L;",
            "send t",
            "t;",
            text,
            "t;",
        ]
    )


def _bit_reversed(table: str) -> str:
    """Return ``table`` with each row at its index's bit reversal."""
    n = len(table).bit_length() - 1
    return "".join(table[int(format(p, f"0{n}b")[::-1], 2)] for p in range(1 << n))


#: Rows a symbol stands for: the characters from ``_`` to ``~`` cover five.
_ROWS = 5

#: The first of them.
_FIRST = ord("_")

#: The least table the expansion's 180 characters pay for.
_PACKS_FROM = 256


def _gray_class(at: int) -> str:
    """Return the symbols whose Gray code has bit ``at``, as a regex class body.

    Symbol v stands for ``v ^ v >> 1``, whose bit ``at`` is set on one run of
    ``2**(at + 1)`` in each ``2**(at + 2)``: half the runs of a binary code.
    """
    run, size = 2 << at, 1 << _ROWS
    parts = []
    for start in range(run // 2, size, 2 * run):
        stop = min(start + run, size) - 1
        low, high = chr(_FIRST + start), chr(_FIRST + stop)
        parts.append(low + "-" * (stop - start > 1) + high * (stop > start))
    return "".join(parts)


def _packed(bits: str) -> tuple[list[str], str]:
    """Return the lines that expand block ``t``, and its text.

    Every symbol, a non-digit, gets a zero a row in front, then one line a row
    turns its zero into a one.  Bits past the last whole symbol stay.
    """
    lines = [rf"inject t=(\D)/{'0' * _ROWS}\1"]
    lines += [
        rf"inject t=0({'.' * at}[{_gray_class(at)}])/1\1"
        for at in reversed(range(_ROWS))
    ]
    lines.append(r"inject t=\D/")
    whole = len(bits) - len(bits) % _ROWS
    text = []
    for start in range(0, whole, _ROWS):
        # Undo ``v ^ v >> 1`` from the top bit down.
        value = 0
        for bit in bits[start : start + _ROWS]:
            value = 2 * value + (int(bit) ^ value & 1)
        text.append(chr(_FIRST + value))
    return lines, "".join(text) + bits[whole:]


def _walk(found: Machine) -> str:
    r"""One loop reads every input and moves a state, the first letter of ``t``.

    Behind it, ``0sx`` and ``1sy`` are state ``s``'s moves and ``=sa`` its
    answer; a state that stays put needs no entry, as no match leaves ``t``.
    """
    # A letter, then any but a digit, ``=`` or a line break.
    names = [
        _ALPHABET[at] if at < len(_ALPHABET) else chr(0x100 + at)
        for at in range(len(found.answers))
    ]
    entries = [
        f"{bit}{name}{names[to]}"
        for bit, moves in enumerate(found.moves)
        for name, to in zip(names, moves, strict=True)
        if to is not None and names[to] != name
    ]
    entries += [
        f"={name}{int(answer)}"
        for name, answer in zip(names, found.answers, strict=True)
        if answer is not None
    ]
    return "\n".join(
        [
            "L;",
            "readto c",
            r"inject c=(.+)/inject t=^(.)(?=.*?\1\\1(.))/\\2",
            "c;",
            "c;",
            "skipif c",
            "L;",
            r"inject t=^(.)(?=.*?=\1(.)).*/\2",
            "send t",
            "t;",
            names[found.start] + "".join(entries),
            "t;",
        ]
    )


def _inject_banded(lookup: WeightedLookup, *, square: bool = False) -> str:
    """Select an O(m)-bit chunk of the ``m`` essential inputs, then halve it.

    ``square`` sizes the chunk to ``2**((m + 4) // 2)`` characters, so chunk
    width and the tree's line count both grow as ``sqrt(T)``.
    Ignored inputs are read and never tested.
    """
    weights, table = lookup
    n = len(weights)
    essential = [i for i, weight in enumerate(weights) if weight]
    m = len(essential)
    # >= m rows per chunk amortize O(m)-letter unique labels over the table.
    low = min(m, (m - 1).bit_length())
    if square:
        low = min(m, (m + 4) // 2)
    high = m - low
    names = _Names(n)
    lines = [f"readto {name}" for name in names.inputs]

    def walk(start: int, stop: int, level: int) -> None:
        if level == high:
            escape = names.fresh()
            names.escapes.append(escape)
            lines.extend(["inject t=^.*$/" + table[start:stop], "skip", f"{escape};"])
            return
        middle = (start + stop) // 2
        block = names.fresh()
        lines.extend([f"skipq {names.inputs[essential[level]]} z", f"{block};"])
        walk(middle, stop, level + 1)
        lines.append(f"{block};")
        walk(start, middle, level + 1)

    # Every leaf escapes the remaining tree to the same low-input postlude.
    walk(0, len(table), 0)
    lines.extend(f"{escape};" for escape in names.escapes)
    lines += _halve(
        names,
        [(1 << (m - d - 1), names.inputs[essential[d]]) for d in range(high, m)],
    )
    lines.append("send t")
    # Every block that ``readto``/``inject`` resizes sits after all executed
    # code, so the pointer is unaffected whether or not it moves with resized
    # text (the wiki is silent).
    lines += ["t;", "0", "t;", "z;", "0", "z;", "o;", "1", "o;"]
    lines += [f"{name};\n{name};" for name in names.inputs]
    return "\n".join(lines)


def inject_request(request: GenerationRequest) -> Program:
    """Emit source; a balanced one races both chunked lookups by area.

    The narrow chunk wins at n=3..4 (``[ablations.balance_banded]``); the
    square one keeps balanced area O(T) (``[ablations.balance_square_chunk]``).
    """
    table = request.table
    if not request.balance:
        return inject(table, request.width)
    lookup = input_weights(table, len(table).bit_length() - 1)
    chunked = (_inject_banded(lookup), _inject_banded(lookup, square=True))
    return min(*_programs(table), *chunked, key=balance_score)
