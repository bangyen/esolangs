"""Pilas Horner count: the stored lookup's count as one number.

Line one pushes the table two rows a digit, as the lookup does, then
``C = 49 * 2^p - 48`` for the ``p`` inputs before the last, and folds each
byte in by ``:+,+``: their 48s cancel against ``C``, so ``-~`` sends line two
``R = 2^p - N``, one more than the digits above the row's.  Line two

    0:{:}0{1-:~0}0{0}

spins on ``:{:}`` until ``R`` lands, then sends ``R - 1``, ..., 1, 0, one a
7-turn pass, while line one's ``0{{EXIT}{}  0}``, 7 turns a pass too, drops a
digit per nonzero value.  The 0 enters EXIT, whose ``1~`` lands on line two's
``{`` and parks it in ``0{0}``; the last input is read and added to the digit as
the lookup's answer does, and the 0 answer sends ``1~1~`` like the 1 answer.

Pads, from the turns alone (line one's ``k``-th command runs just before line
two's ``k``-th; a line-one jump over ``}`` saves a turn on the ``,{}`` of an
ignored input):
    the send    ``R`` has to meet line two's ``:`` over a lone 0, which ``{:}``
        reaches on its turns 3, 6, ...: the ``~`` goes on a turn that is a
        multiple of three, so ``-(prefix turns + 1) % 3`` spaces precede ``-~``.
    the loop    line two sends its first value 8 turns after the ``:`` and line
        one's inner ``{`` has to take it, 3 turns after its loop's ``0``: six
        spaces.  The passes then stay in step.
    the kill    line two's ``{`` comes 3 turns after it sent the 0, as does the
        ``~`` of EXIT's ``1~`` after the inner ``{``: none.

Size:
    T/2 digits + 4 chars a counted input + about 50: n=8 random 263 chars at
    most, where the lookup takes 359.
"""

from esolangs.generation.projection import input_weights
from esolangs.languages.pilas.lookup import _ANSWER, _DIGITS
from esolangs.languages.pilas.walk import _STOP, _number

#: Line two: spins until the count lands, then sends it down to 0, then idles.
_COUNTER = "0:{:}0{1-:~0}0{0}"
#: Spaces between the send and line one's loop.
_LOOP_PAD = 6


def horner_lookup(truth_table: str, n: int) -> str | None:
    """Return the Horner-count lookup, or None below two inputs that matter."""
    weights, table = input_weights(truth_table, n)
    used = len(table).bit_length() - 1
    if used < 2:
        return None
    p = used - 1
    digits = "".join(_DIGITS[table[i : i + 2]] for i in range(0, len(table), 2))
    head, rest, rank = digits + _number(49 * (1 << p) - 48), "", 0
    # ``{}`` over a byte jumps the ``}``: one turn fewer than its chars.
    skipped = 0
    for weight in weights:
        if not weight:
            if rank < p:
                head += ",{}"
                skipped += 1
            else:
                rest += ",{}"
            continue
        if rank == 0:
            head += ","
        elif rank < p:
            head += ":+,+"
        else:
            rest += ",+"
        rank += 1
    send = " " * (-(len(head) - skipped + 1) % 3) + "-~" + " " * _LOOP_PAD
    exit_ = "1~" + rest + _ANSWER + _STOP
    return head + send + "0{{" + exit_ + "}{}  0}\n" + _COUNTER
