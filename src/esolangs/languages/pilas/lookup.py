"""Pilas stored lookup: digits on line one, dropped by a count on line two.

Line one pushes the table as one nonzero digit for two rows, so ``{}`` drops a
digit: the ``{`` pops it and jumps.  The first ``p`` inputs pick a block of
digits.  Line two meanwhile spins on ``:{:}`` over a 0; a 0 bit of weight ``w``
sends it ``w`` more zeros (``0~``).  The 1 that line one sends last ends the
spin, and from there the lines run in lockstep: each pass line one drops a
block while line two copies its top back, a 0 to go round again, until its own
1 lies on top and ends both loops.

The spin takes three turns, and the 1 has to land on the one before its ``}``:
each bit's body is padded to a multiple of three turns, so one fixed pad before
the 1 serves every row.

The next inputs halve the block, a 0 dropping the upper half.  A digit less 1 is
where its two rows' answers start in 00110, so the last input's bit is added to
it and the position tested against the string's ones.  A 1 answer's body prints
1 and sends line two a 1, which ends that line and the run before line one could
print the 0 that follows.

Size:
    T/2 digits; about 2 * 2^p chars that count and 4 a digit of a block that
    drop.
"""

from esolangs.generation.projection import input_weights

#: Reads one input byte and leaves its bit.
_BIT = ",6:+:+:+-"
#: Line two's phase, mod 3 turns, in which a 1 ends its spin cleanly.
_PHASE = 1
#: Two rows' answers as a digit.
_DIGITS = {"00": "1", "01": "2", "10": "4", "11": "3"}
#: A digit plus the last byte: 51 and 52 answer 1.  Sent on turns t and t + 2, a
#: 1 meets line two's ``{`` at least once.
_ANSWER = "9:+7+:+1+-:{1+1}1-{6:+:+:+1+.1~1~1}6:+:+:+."


def _counted(used: int) -> int:
    """Return how many inputs line two counts: a unit costs 2 chars, a drop 4."""
    return used // 2


def stored_lookup(truth_table: str, n: int) -> str | None:
    """Return the lookup, None below the three inputs that both loops take."""
    weights, table = input_weights(truth_table, n)
    used = len(table).bit_length() - 1
    if used < 3:
        return None
    p = _counted(used)
    block = 1 << (used - 1 - p)
    # A 0 bit drops, so the last row's digit lies on top.
    out = "".join(_DIGITS[table[i : i + 2]] for i in range(0, len(table), 2))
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
        elif rank < used - 1:
            out += _BIT + "{" + "{}" * (1 << (used - 2 - rank)) + "1}"
        else:
            out += ",+"
        rank += 1
    # Ignored inputs may follow the last one that counts.
    out += _ANSWER
    if not p:
        return out + "\n0{0}"
    return out + "\n10:{:}+{}:~{" + " " * (block - 2) + ":~}0{0}"
