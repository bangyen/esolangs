"""Pilas stored lookup: digits on line one, dropped by a count on line two.

Line one pushes the table as one nonzero digit for two rows, or three digits
for eight, so ``{}`` drops a digit: the ``{`` pops it and jumps.  The first
``p`` inputs pick a block of digits.  Line two meanwhile spins on ``:{:}`` over
a 0; a 0 bit of weight ``w`` sends it ``w`` more zeros (``0~``).  The 1 that
line one sends last ends the spin, and from there the lines run in lockstep:
each pass line one drops a block while line two copies its top back, a 0 to go
round again, until its own 1 lies on top and ends both loops.

The spin takes three turns, and the 1 has to land on the one before its ``}``:
each bit's body is padded to a multiple of three turns, so one fixed pad before
the 1 serves every row.

The next ``q`` inputs halve the block, a 0 dropping the upper half.  An entry
is where its rows' bits start in a de Bruijn string, so the last inputs add
their number to it, and the position ``s`` is tested against the string's ones.
Each one's test moves a match on to the next, so the last is 0 on a 1 answer.
Its body prints 1 and sends line two a 1, which ends that line and the run
before line one could print the 0 that follows.

Size:
    T/2 digits, or 3T/8 and about 1,000 chars more to read the answer; about
    2 * 2^p chars that count and 4 a digit of a block that drop.
"""

from __future__ import annotations

from itertools import pairwise

from esolangs.generation.lookup import de_bruijn
from esolangs.generation.projection import input_weights, split_tables
from esolangs.languages.pilas.shared import _add, shared_bit

#: Reads one input byte and leaves its bit.
_BIT = ",6:+:+:+-"
#: Line two's phase, mod 3 turns, in which a 1 ends its spin cleanly.
_PHASE = 1


def _entries(table: str, m: int) -> tuple[list[str], int, str]:
    """Return each 2^m rows' digits, top first, their offset, and the string."""
    width = 1 << m
    string = de_bruijn(width)
    at = {string[i : i + width]: i for i in range(len(string) - width + 1)}
    starts = [at[table[i : i + width]] for i in range(0, len(table), width)]
    if m == 1:
        return [str(1 + s) for s in starts], 1, string
    digits = [f"{1 + (s >> 6)}{1 + (s >> 3 & 7)}{1 + (s & 7)}" for s in starts]
    return digits, 64 + 8 + 1, string


def _answer(string: str, offset: int) -> str:
    """Print ``string[s - offset]`` for the position ``s`` on top."""
    ones = [i for i, bit in enumerate(string) if bit == "1"]
    code = [_add(-ones[0] - offset)]
    for here, there in pairwise(ones):
        gap = str(there - here)
        code.append(f":{{{gap}+1}}{gap}-")
    # Sent on turns t and t + 2, a 1 meets line two's ``{`` at least once.
    return "".join(code) + "{6:+:+:+1+.1~1~1}6:+:+:+."


def _program(
    parts: tuple[list[str], int, str],
    weights: tuple[int, ...],
    q: int,
    m: int,
    first: str = _BIT,
) -> str | None:
    """Spell the route; ``weights`` is zero at each ignored input.

    ``first`` leaves the first halving input's bit; only the reading one is
    timed for line two's loop.  None if a pass is too short for that loop.
    """
    entries, offset, string = parts
    p = sum(map(bool, weights)) - q - m
    size = len(entries[0])
    block = size << q
    if p and block < 2:
        return None
    # A 0 bit drops, so the last row's entry lies on top.
    out = "".join(entry[::-1] for entry in entries)
    turns = len(out)
    rank = 0
    for weight in weights:
        if not weight:
            out += ",{}"
            turns += 2
            continue
        if rank < p:
            body = "0~" * (1 << (p - 1 - rank)) + "1"
            # With its braces and the last test, a body adds 2 turns to a skip.
            out += _BIT + "{" + " " * (-(len(body) + 2) % 3) + body + "}"
            turns += len(_BIT) + 1
            if rank == p - 1:
                # The 1 is pushed, then sent on the turn after the pad.
                pad = (_PHASE - turns - 1) % 3
                out += "1" + " " * pad + "~" + " " * 6 + "{" + "{}" * block + "}"
        elif rank < p + q:
            out += (
                (first if rank == p else _BIT)
                + "{"
                + "{}" * (size << (p + q - 1 - rank))
                + "1}"
            )
        else:
            if rank == p + q and size > 1:
                out += ":+:+:++:+:+:++"
            double = p + q + m - 1 - rank
            out += "," + ":+" * double + "+"
            offset += 48 << double
        rank += 1
    idle = "0{0}"
    if p:
        idle = "10:{:}+{}:~{" + " " * (block - 2) + ":~}" + idle
    return out + _answer(string, offset) + "\n" + idle


def split_pilas(truth_table: str) -> list[str]:
    """Return the lookups whose first input is a bit a shared route leaves.

    The route runs over the pushed digits, so line two only idles: no input
    counts there, and no turn need be known.
    """
    n = len(truth_table).bit_length() - 1
    programs = []
    for m, bits, rest in split_tables(truth_table, n):
        weights, table = input_weights(rest, n - m + 1)
        u = sum(map(bool, weights))
        for width in (1, 3):
            if u <= width:
                break
            program = _program(
                _entries(table, width),
                tuple(weights),
                u - width,
                width,
                shared_bit(bits),
            )
            assert program is not None
            programs.append(program)
    return programs


def lookup_pilas(truth_table: str) -> str | None:
    """Return the shortest lookup, None when at most one input matters."""
    n = len(truth_table).bit_length() - 1
    weights, table = input_weights(truth_table, n)
    u = sum(map(bool, weights))
    programs = []
    for m in (1, 3):
        if u <= m:
            break
        parts = _entries(table, m)
        # A unit of count costs 2 chars and a block's digit 4; one block needs
        # no count.
        middle = (u - m) // 2
        programs += [
            program
            for q in {*range(max(0, middle - 2), min(u - m, middle + 1) + 1), u - m}
            if (program := _program(parts, tuple(weights), q, m)) is not None
        ]
    return min(programs, key=len, default=None)
