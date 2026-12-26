"""Pilas stored lookup: digits on line one, dropped by a count on line two.

Line one pushes the table as nonzero digits, so ``{}`` drops a digit: the ``{``
pops it and jumps.  The first ``p`` inputs pick a block of digits.  Line two
meanwhile spins on ``:{:}`` over a 0; a 0 bit of weight ``w`` sends it ``w`` more
zeros (``0~``).  The 1 that line one sends last ends the spin, and from there the
lines run in lockstep: each pass line one drops a block while line two copies its
top back, a 0 to go round again, until its own 1 lies on top and ends both loops.

The spin takes three turns, and the 1 has to land on the one before its ``}``:
each bit's body is padded to a multiple of three turns, so one fixed pad before
the 1 serves every row.  The next inputs halve the block, a 0 dropping the upper
half.  Without the count they halve the whole table.  Two digits end the lookup, and
the shortest ships:

    two rows a digit    A digit less 1 is where its rows' answers start in 00110,
        so the last input's bit is added to it and the position tested against
        the string's ones.  A 1 answer's body prints 1 and sends line two a 1,
        which ends that line and the run before line one could print the 0 that
        follows.
    eight rows three digits    Each of the last three inputs drops one digit at a
        0, so blocks overlap in one, and at a 1 adds 2, 1 or 0.  A digit is where
        its answers start in 00010111000, any three in a row of which differ from
        the next seven's; the sums tell apart the two or three rows that leave
        one digit.  Line two adds and tests, as line one's top is the next digit.

Size:
    T/2 digits, or 3T/8 + 1; about 2 * 2^p chars that count and 4 a digit of a
    block that drop.
"""

from collections.abc import Sequence

from esolangs.generation.projection import input_weights

#: Reads one input byte and leaves its bit.
_BIT = ",6:+:+:+-"
#: Line two's phase, mod 3 turns, in which a 1 ends its spin cleanly.
_PHASE = 1
#: Two rows' answers as a digit.
_DIGITS = {"00": "1", "01": "2", "10": "4", "11": "3"}
#: Prints 1 over a 0 and sends the other line a 1, or prints 0.  Sent on turns t
#: and t + 2, a 1 meets the other line's ``{`` at least once.
_PRINT = "{6:+:+:+1+.1~1~1}6:+:+:+."
#: A digit plus the last byte: 51 and 52 answer 1.
_ANSWER = "9:+7+:+1+-:{1+1}1-" + _PRINT
#: What the last three inputs add at a 1, and send line two of their bit.
_SENDS = {2: "::+~", 1: ":~", 0: ""}
#: Where a digit's answers start, from 1: every row of three is there once.
_RUNS = "0" + "00010111000"
#: Line two takes three values and tests their sum against the ones of ``_RUNS``.
_SUM = "+++4-:{2+1}2-:{1+1}1-:{1+1}1-" + _PRINT


def _counted(used: int) -> tuple[int, ...]:
    """Return how many inputs line two may count: a unit costs 2 chars, a drop 4.

    The loop itself costs about 30, so none is often shorter up to six inputs.
    """
    return 0, used // 2


def _triples(table: str) -> str:
    """Return the digits that answer eight rows three, the last row's last.

    A row leaves the digit as many from the end as its last three inputs have
    zeros, and reads it at the sum of what the others add.
    """
    wanted: list[dict[int, str]] = [{} for _ in range(len(table) // 8 * 3 + 1)]
    for row, answer in enumerate(reversed(table)):
        # ``row`` has a 1 where the input is 0.
        zeros = row % 8
        at = row // 8 * 3 + zeros.bit_count()
        wanted[at][3 - (zeros >> 2) * 2 - (zeros >> 1 & 1)] = answer
    return "".join(
        next(
            str(digit)
            for digit in range(1, 9)
            if all(_RUNS[digit + add] == answer for add, answer in each.items())
        )
        for each in reversed(wanted)
    )


def _lookup(weights: Sequence[int], table: str, last: int, counted: int) -> str | None:
    """Return the lookup whose ``last`` inputs, 1 or 3, read a digit.

    None below the three inputs that both loops take.
    """
    used = len(table).bit_length() - 1
    if used < max(3, last + 1):
        return None
    p = min(counted, used - last)
    drops = [last << at for at in reversed(range(used - last))]
    # A 0 bit drops, so the last row's digit lies on top.
    if last == 1:
        out = "".join(_DIGITS[table[i : i + 2]] for i in range(0, len(table), 2))
    else:
        out = _triples(table)
    turns = len(out)
    rank = 0
    for weight in weights:
        if not weight:
            out += ",{} "
            turns += 3
            continue
        if rank < p:
            body = "0~" * (1 << (p - 1 - rank)) + "1"
            # With its braces and the last test, a body adds 2 turns to a skip.
            out += _BIT + "{" + " " * (-(len(body) + 2) % 3) + body + "}"
            turns += len(_BIT) + 1
            if rank == p - 1:
                # The 1 is pushed, then sent on the turn after the pad.
                pad = (_PHASE - turns - 1) % 3
                drop = "{" + "{}" * drops[rank] + "}"
                out += "1" + " " * pad + "~" + " " * 6 + drop
                turns = 0
        elif rank < used - last:
            # A drop of three digits, or six, adds a multiple of three turns.
            out += _BIT + "{" + "{}" * drops[rank] + "1}"
            turns += len(_BIT) + 1
        elif last == 1:
            out += ",+"
        else:
            send = _SENDS[used - 1 - rank]
            # From the loops on, a third turn lands under line two's 0.
            pad = -(turns + len(_BIT + send)) % 3 if send else 0
            out += _BIT + " " * pad + send + "{  {}1}"
            turns += len(_BIT + send) + pad + 1
        rank += 1
    # Ignored inputs may follow the last one that counts.
    count = "10:{:}+{}:~{" + " " * (drops[p - 1] - 2) + ":~}" if p else ""
    spin = f"\n{count}0{{0}}"
    if last == 1:
        return out + _ANSWER + spin
    return out + " " * (-(turns + 1) % 3) + "~1~0{0}" + spin + _SUM


def stored_lookup(truth_table: str, n: int) -> str | None:
    """Return the shorter lookup, if any."""
    weights, table = input_weights(truth_table, n)
    counts = _counted(len(table).bit_length() - 1)
    found = (_lookup(weights, table, last, p) for last in (1, 3) for p in counts)
    return min(filter(None, found), key=len, default=None)
