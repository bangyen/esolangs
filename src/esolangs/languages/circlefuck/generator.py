r"""Circlefuck Boolean program generator: the table is deleted down to the answer.

The tape is the program, so the table is part of it.  In the simplest program it
stands in front, where its digits run as no-ops, and each input that is 1 deletes as
many entries as it weighs (:func:`_rows`).

Elsewhere it is the tail, backwards past the ``@``, where ``{`` inserts the cells a
step needs and ``}`` deletes them.  One loop reads every input and sums their
weights, an entry a sum (:func:`_summed`).  A long table holds six rows a character:
the high digits delete whole blocks, and each unit of the low digit halves the front
character, which is deleted when it is spent (:func:`_packed`); at eight inputs their
bytes add up whole, with no parity taken.  Past eight inputs, where every one
matters, the high ones are read into a byte that counts passes of that eight-input
walk, so one stream runs over the whole table (:func:`_nested`).  A table few states
answer is walked, one loop reading every input and looking the next state up
(:func:`_walk`; n=12 two adjacent ones: 106 chars, 2026-12-26).

Size:
    T/6 chars plus a few per digit: n=10 random 1847: 288 chars, n=10 parity:
    87 chars, n=16 and: 105 chars.
"""

from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    input_weights,
    read_at,
    readings,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import cancelled, walk_answer, walk_loop
from esolangs.runtime._program import Program

#: Subtract ``"0"`` from the byte left of an inserted counter.
_LESS_ZERO = "{++++++[->--------<]}"

#: From a run's length: bank the parity of one byte left of it.  Each pass drops two
#: units or stops one cell over, and deleting that cell evens the pointer.
_PARITY = "{{,{>[-<+>[-<-]>]}[<]"
#: Double the digit into the bit.
_HORNER = f"[{_PARITY}<<[->++<]}}>}}-]"
#: Double the digit into the whole byte: eight doublings shift out what it held and
#: add 48 * 255, so it ends 48 short of the index, modulo 256.
_WHOLE = "[-<{,>[-<++>]}]"

#: Rows a character holds.  63 plus them in binary is their bijective base-2
#: numeral, one digit a row, so a character is spent exactly when it is zero.
_ROWS = 6
_SPENT = (1 << _ROWS) - 1

#: One unit of the low digit, from it and back: drop the last answer, delete
#: the front entry if it is spent, then halve what is at the front.  The next
#: answer, the quotient and the digit end up side by side.
_UNIT = "{<<}[>]}[{]{<{>-[->+<[->->+<]<]}<[>]}>>-"
#: Bits a digit holds: a planted digit is a cell, and 2**8 would wrap to nothing.
_DIGIT = 7
#: Most bits of the low digit, which is not planted.
_LOW = 8
#: Inputs whose bytes are taken whole.
_WHOLE_BITS = 8
#: Read the high inputs' bytes whole into a byte three left of their counter.
_HIGH = "[-<<<{,>[-<++>]}>>]"
#: Delete the two cells between the answer and cell zero's ``0``, which the
#: tape wraps to, then pour the ``0`` into the answer and print it.
_OUT = "}<}[-<+>]<.@"


def _byte(value: int) -> str:
    """Return the character, or the escape for one that is not printed bare."""
    if 32 < value < 127 and value != 92:
        return chr(value)
    return f"\\{value:X}" if value < 16 else f"\\{value:03d}"


def circlefuck(truth_table: str) -> str:
    """Return a Circlefuck program computing ``truth_table`` (MSB first)."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # Reads rewrite cell zero; the final < wraps to the literal after @.
        return "," * n + "<.@" + bit
    programs = [_rows(truth_table, n), _walk(truth_table, n)]
    ways = readings(truth_table, n)
    for used in ways:
        programs += _summed(truth_table, n, used), _packed(truth_table, n, used)
    if len(ways[0]) == n:
        programs.append(_nested(truth_table, n))
    return min(filter(None, programs), key=len)


def _rows(table: str, n: int) -> str:
    """Read each input into the first cell, and delete its weight of the entries."""
    reads = [f",{_LESS_ZERO}[->{'}' * (1 << n - 1 - i)}<]" for i in range(n)]
    return f"0{table}{''.join(reads)}>.@"


def _summed(table: str, n: int, used: list[int]) -> str | None:
    """Sum the inputs by weight, or None past 256 entries.

    One loop reads every input: its weight is a cell of the tail, and its byte's
    low bit moves the weight over a cell and adds it to the digit.  Where an input
    is ignored every cell is offset, for a zero would end the loop.
    """
    programs = []
    for weights, low, entries in signed_sums(input_weights(table, n, essential=used)):
        if len(entries) > 256:
            continue
        spare = 0
        if not all(weights):
            # One past the nearer end of the weights, so no cell comes to zero.
            spare = min(1 - min(0, *weights), -1 - max(0, *weights), key=abs)
        cells = "".join(_byte((w + spare) % 256) for w in reversed(weights))
        add = f"{_PARITY}<[->>{('-' if spare > 0 else '+') * abs(spare)}[->+<]<<]}}"
        code = f"<<[{add}}}}}<]}}[-<}}]<.@"
        programs.append(f"{code}{entries[::-1]}\\0{cells}{_byte(-low % 256)}")
    return min(programs, key=len, default=None)


def _walk(table: str, n: int) -> str | None:
    """Run :func:`~esolangs.generation.tape_walk.walk_loop`; "0" and n are literal."""
    if (found := machine(table)) is None:
        return None
    code = cancelled(f"<{walk_loop(found)}{walk_answer(found)}.@")
    return f"{code}0\\0\\0\\0{_byte(n)}"


def _reader(n: int, digits: list[list[int]], body: str) -> tuple[str, str]:
    """Return code reading every input by loops of ``body``, and its counter cells.

    It runs from the cell right of the counters to the last counter.  Each
    run of adjacent inputs has a counter; the first digit is left of them and
    each later one takes the counter before its own.
    """
    runs: list[tuple[int, int, bool]] = []
    for places in digits:
        for i, place in enumerate(places):
            if i and place == places[i - 1] + 1:
                runs[-1] = (runs[-1][0], place, runs[-1][2])
            else:
                runs.append((place, place, i == 0))
    counters = "".join(_byte(last - first + 1) for first, last, _ in runs)
    skip = f"{{{',' * runs[0][0]}}}" if runs[0][0] else ""
    code = skip + "<" * len(runs) + body
    for here, there in pairwise(runs):
        # A counter that took ignored bytes is no digit: insert an empty one.
        gap = there[0] - here[1] - 1
        step = ("}{>" if gap else ">") if there[2] else "}"
        code += "," * gap + step + body
    return code + "," * (n - 1 - runs[-1][1]), counters


def _packed(table: str, n: int, used: list[int]) -> str:
    """Index six rows a character by high digits and a low one."""
    rows = read_at(table, used, n)
    # Eight bits spare a digit at eight inputs.  Under a high digit they plant 43
    # characters a block, not 22, and save one per 256 rows: from 13 inputs.
    low = _LOW if len(used) == _LOW or len(used) > 12 else _DIGIT
    high = max(0, len(used) - low)
    digits = [used[at : min(high, at + _DIGIT)] for at in range(0, high, _DIGIT)]
    count = len(digits)
    digits.append(used[high:])
    # Eight inputs fill the digit's byte, so its start and their 48s shift out.
    whole = not count and len(used) == _WHOLE_BITS
    code, counters = _reader(n, digits, _WHOLE if whole else _HORNER)
    block = 1 << len(digits[-1])
    deletes = []
    for i in range(count):
        step = "[-<}]"
        for plant in [-(-block // _ROWS), *(1 << len(d) for d in digits[i + 1 : -1])]:
            step = f"[-{{{'+' * plant}{step}}}]"
        deletes.append(step)
    # The digits end up beside the front entry, an empty cell between them.
    code += "}" + "<" * len(digits) + "}".join(deletes) + ("{>>" if count else "")
    # A full byte is 256 units from zero, so it starts a unit in, and there a block
    # ends with its row 0; a shorter digit is one unit behind.
    full = block == 1 << 8
    first = full + 48 * whole
    blocks = [rows[start : start + block] for start in range(0, len(rows), block)]
    entries = "".join(
        chr(_SPENT + int(span[at : at + _ROWS][::-1], 2))
        for span in (each[first:] + each[:first] for each in blocks)
        for at in range(0, block, _ROWS)
    )
    entries = entries[::-1].replace("\\", "\\\\")
    tail = ("" if count else "x\\0") + ("x" if whole else "\\0") + counters
    return f"0{code}{'#' if full else '+'}[{_UNIT}]{_OUT}{entries}{tail}"


def _start(high: int) -> tuple[str, str]:
    """Return the high byte's start and the change that makes it its passes.

    Its bytes double ``high`` times into it, so a start V ends as
    ``2**high * V + 48 * (2**high - 1) + hi`` modulo 256, and ``hi + 1`` passes
    are wanted.  The scan is a fixed list of the 256 bytes, so it always
    finishes.  The sum is even, so no byte lands exactly: from one to four high
    inputs one lands a pass short and a ``+`` makes it up; at five and six the
    nearest is 15 off, as ``48 * (2**high - 1) - 1`` is 15 modulo ``2**high``,
    and at seven 49.
    """
    found: list[tuple[int, str, str]] = []
    for value in range(256):
        off = ((1 << high) * value + 48 * ((1 << high) - 1) - 1) % 256
        off -= 256 * (off > 128)
        spelled = "\\\\" if value == 92 else _byte(value)
        found.append((len(spelled) + abs(off), spelled, "-+"[off < 0] * abs(off)))
    _, start, change = min(found, key=lambda each: each[0])
    return start, change


def _nested(table: str, n: int) -> str | None:
    """Walk one stream of six rows a character over the whole table.

    The high ``n - 8`` inputs are read into one byte that counts passes, and
    each pass runs the eight-input walk's units: the low byte's on the first,
    256 on each after.  So the entries run on across the 256-row blocks, with
    no block deleted or padded.  The pass count sits between the new answer
    and the digit, so a unit's test for a spent entry reads it, never zero.
    """
    high = n - _WHOLE_BITS
    if not 0 < high < _WHOLE_BITS:
        return None
    start, change = _start(high)
    # A row's place: its block, then the eight-input walk's turn of the 256.
    stream = [""] * len(table)
    for row, bit in enumerate(table):
        stream[row - row % 256 + (row - 49) % 256] = bit
    entries = "".join(
        chr(_SPENT + int("".join(stream[at : at + _ROWS])[::-1], 2))
        for at in range(0, len(stream), _ROWS)
    )
    entries = entries[::-1].replace("\\", "\\\\")
    passes = f"[>#[<{_UNIT[:-1]}>-]<-]"
    code = f"0<{_HIGH}}}<{_WHOLE}}}<<{change}{passes}}}{_OUT}"
    return f"{code}{entries}x\\0{start}x\\8{_byte(high)}"


def circlefuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return circlefuck(request.table)
