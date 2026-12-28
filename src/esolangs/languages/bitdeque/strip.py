"""Bitdeque lookup through a landing strip: a jump a word, into a de Bruijn sequence.

The deque holds, from the bottom, a 1, a zero for each row of the word the row
inputs count, a 1, the zeros the count inputs push and the tree's inputs.  The tree
pops its inputs and jumps into a run of jumps; their pops take the counted zeros,
and the 1 above them makes one jump into the strip, at the window that spells its
word.  The strip's pops take the row's zeros, and the next pops the bottom 1: a
``POP GOTO`` there answers 1; a bare ``POP`` leaves the deque empty, so each pop
after it clears the register, and control falls through to the 0.  A strip of 19
places holds every four-row word as one window of a linear de Bruijn sequence,
whatever the table.
"""

from esolangs.generation.projection import read_at
from esolangs.generation.template import InputSlot, TemplateToken
from esolangs.languages.bitdeque.bank import _Code, _end_at_last_invert, _rows

#: Inputs that count the row in a word; words of two rows are never shorter.
_WORD = 2


def strip(table: str, kept: list[int], setter: InputSlot) -> list[TemplateToken] | None:
    """Return the strip of four rows a jump, or None where inputs are too few.

    ``kept`` are the inputs the table is read at.  The first two of them count the
    row, some more the zeros, and a tree over the last picks where the run starts.
    """
    word = _WORD
    n, picks = len(table).bit_length() - 1, len(kept) - word
    # The tree's last pop clears the register, so it needs an input.
    if picks < 3:
        return None
    low = picks // 2 + 1
    high = picks - low
    jumps = 1 << picks
    rows_a_word = 1 << word
    sequence = debruijn(rows_a_word)
    code = _Code(setter)
    code.add("INVERT >load")
    # The answer 1, which the strip's ones jump to.
    code.mark(">one")
    code.add("PUSH >end")
    # Each window's first place, counted from 1; the first comes first.
    windows: dict[str, int] = {}
    for at, bit in enumerate(sequence):
        windows.setdefault(sequence[at : at + rows_a_word], 1 + len(code.out))
        code.add("POP" if bit == "0" else "POP >one")
    code.add("PUSH INVERT >end")
    entry = 1 + len(code.out)
    code.out += [""] * (2 * jumps)
    code.mark(">load")
    _load(code, kept, n, word, low)
    _tree(code, high, 0, low, entry)
    _end_at_last_invert(code)

    index = _rows(code.reads, len(kept))
    rows = read_at(table, kept, n)
    for jump in range(jumps):
        first = jump << word
        spelled = "".join(rows[index[first + row]] for row in range(rows_a_word))
        at = entry - 1 + 2 * jump
        code.out[at : at + 2] = ["POP", f"GOTO {windows[spelled]}"]
    return code.placed()


def debruijn(order: int) -> str:
    """Return the linear de Bruijn sequence of ``order``-bit words, least first.

    The cyclic one is the necklaces' Lyndon words in order (Fredricksen, Kessler
    and Maiorana); its first ``order - 1`` bits again close the cycle.
    """
    found: list[str] = []
    word = [0] * (order + 1)

    def extend(length: int, period: int) -> None:
        if length > order:
            if order % period == 0:
                found.extend(map(str, word[1 : period + 1]))
            return
        word[length] = word[length - period]
        extend(length + 1, period)
        for bit in range(word[length - period] + 1, 2):
            word[length] = bit
            extend(length + 1, length)

    extend(1, 1)
    cyclic = "".join(found)
    return cyclic + cyclic[: order - 1]


def _load(code: _Code, kept: list[int], n: int, word: int, low: int) -> None:
    """Push the bottom 1, the row's zeros, a 1, the count's zeros, then the rest."""
    # The register is 1 after the first jump.
    code.add("PUSH")
    code.held = 1
    done = 0
    for position in range(n):
        if position not in kept:
            code.load(None)
            continue
        picked = done - word
        if done < word:
            # A choice of 1 counts 2 ** digit rows, on a bit popped as 0.
            digit = word - 1 - done
            last = done == word - 1
            code.load(2 << digit | 1)
            code.add(
                f"POP >row{done}" + " PUSH" * (1 << digit) + (" INVERT" if last else "")
            )
            code.mark(f">row{done}")
            code.held = 1 if last else 2 << digit | 1
        elif picked < low:
            bit = low - 1 - picked
            code.load(2 << word + bit | 1)
            code.add(f"POP >count{bit}" + " PUSH" * (1 << bit))
            code.mark(f">count{bit}")
            code.held = 2 << word + bit | 1
        else:
            code.load(2 << word + picked)
            code.held ^= 1
        done += 1
        if done == word:
            # The 1 that makes a jump in the run land in the strip.
            code.add("PUSH")


def _tree(code: _Code, height: int, at: int, low: int, entry: int) -> None:
    """Pop the last ``height`` inputs and jump into the run ``2 ** low`` jumps apart."""
    if not height:
        code.out += ["INVERT", f"GOTO {entry + (at << low + 1)}"]
        return
    code.out.append("POP")
    if height == 1:
        code.out.append(f"GOTO {entry + (at + 1 << low + 1)}")
        _tree(code, 0, at, low, entry)
        return
    one = f">tree{height}_{at}"
    code.add(one)
    _tree(code, height - 1, at, low, entry)
    code.mark(one)
    _tree(code, height - 1, at + (1 << height - 1), low, entry)
