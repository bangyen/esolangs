r"""Circlefuck Boolean program generator: the table is deleted down to the answer.

The tape is the program, so the table is its tail, backwards past the ``@``,
and entry 0 abuts the index digits.  ``{`` inserts the cells a step needs and
``}`` deletes them.  One loop reads every input, keeps each byte's low bit and
doubles the digit under it ([ablations.input_loop]); whatever is read, the
index stays inside the table.

Short tables delete one entry a row and print the next.  Longer ones hold six
rows a character: the high digits delete whole blocks, and each unit of the
low digit halves the front character, which is deleted when it is spent.  A
constant half or quarter under the leading inputs is left out of the table,
and a match with it skips the looked-up bit ([ablations.packed_entries]).  A
symmetric table counts its set bits over m + 1 entries for m essential inputs;
inputs that interchange only within classes count by a weight a class
(:func:`_classed`; two classes of six: 113 chars against 842).
Where the leading inputs leave only two tables, one lookup finds which and a
second takes that bit for its first input, and so on down a chain
(:func:`_split`; XOR of three random 5-input tables: 1,487 -> 370 chars).
A table that at most 127 states answer also races a walk: one loop reads every
input and looks the next state up (:func:`_walk`; two adjacent ones at n=12:
771 -> 106 chars), and one over inputs already read, their halves in step
(:func:`_held`; two 6-bit numbers sharing a bit: 842 -> 245 chars).

Size:
    T/6 chars plus a few per digit: n=10 random 1847: 315 chars, n=10 parity:
    58 chars, n=16 and: 66 chars, n=16 constant first quarter: 8,663 chars.

Decisions:
    Splits are priced with one character an entry; a backslash takes two, and
    the table is complemented when that leaves fewer.
"""

from collections.abc import Iterator
from itertools import pairwise, product
from typing import NamedTuple

from esolangs.generation.held_walk import held_walks
from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.lookup import constant_output, symmetric_outputs
from esolangs.generation.machine import Machine
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import (
    cancelled,
    walk_answer,
    walk_loop,
    walk_passes,
    walks,
)
from esolangs.runtime._program import Program

#: From a counter: bank the parity of one byte left of it.  Each pass drops two
#: units or stops one cell over, and deleting that cell evens the pointer.
_PARITY = "{{,{>[-<+>[-<-]>]}[<]"
#: Double the digit into the bit, or add the bit to a count.
_HORNER = f"[{_PARITY}<<[->++<]}}>}}-]"
_COUNT = f"[{_PARITY}<[-<+>]}}}}-]"
#: Eight doublings clear whatever the digit held and leave its inputs' sum
#: 48 past the index, modulo 256: the bytes need no reduction.
_RAW = "[-<{,>[-<++>]}]"

#: Subtract ``"0"``: any other byte, or none at all, leaves the cell nonzero.
_LESS_ZERO = "{++++++[->--------<]}"

#: Rows a character holds.  63 plus them in binary is their bijective base-2
#: numeral, one digit a row, so a character is spent exactly when it is zero.
_ROWS = 6
_SPENT = (1 << _ROWS) - 1
_FLIP = {_SPENT + row: 2 * _SPENT - row for row in range(_SPENT + 1)}

#: One unit of the low digit, from it and back: drop the last answer, delete
#: the front entry if it is spent, then halve what is at the front.  The next
#: answer, the quotient and the digit end up side by side.
_UNIT = "{<<}[>]}[{]{<{>-[->+<[->->+<]<]}<[>]}>>-"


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
    essential = essential_inputs(truth_table, n)
    if len(essential) == 1:
        place = essential[0]
        read = "{" + "," * (place + 1) + _LESS_ZERO + _skip(n - 1 - place)
        return f"{read}[[-]<}}]<.@{read_at(truth_table, essential, n)[::-1]}"
    best: str | _Plan | None = None
    size = 0
    for places in _kept(essential):
        table = read_at(truth_table, places, n)
        choices: list[str | _Plan] = []
        if places == essential:
            symmetric = symmetric_outputs(table, len(places))
            if symmetric is not None:
                choices.append(_short(n, places, symmetric, _COUNT))
            elif (classed := _classed(truth_table, n, essential)) is not None:
                choices.append(classed)
        if len(places) < 8:
            choices.append(_short(n, places, table, _HORNER))
        choices.extend(_plans(n, places, table))
        for choice in choices:
            length = choice.size if isinstance(choice, _Plan) else len(choice)
            if best is None or length < size:
                best, size = choice, length
    assert best is not None
    program = _packed(best) if isinstance(best, _Plan) else best
    programs = [program, *_split(truth_table, n)]
    programs += [_walk(found, used, n) for found, used in walks(truth_table, n)]
    held = [min(walks, key=len) for walks in held_walks(truth_table, n)]
    programs += [_held(walk, len(essential)) for walk in held]
    return min(programs, key=len)


def _split(truth_table: str, n: int) -> list[str]:
    """Return the programs that look each table up by the one before's answer.

    One entry a character, each table left of a zero and the one before it
    (:func:`~esolangs.generation.projection.split_chains`).  An answer's cell
    stays, the rest of its table is deleted back to and including the zero,
    and the answer is the next table's first digit before any read.  A digit
    is a cell, so no index may pass 256.
    """
    programs = []
    for bit, *later in split_chains(truth_table, n):
        widths = [len(table).bit_length() - 1 for table in (bit, *later)]
        if max(widths) > 8:
            continue
        code = f"<{_HORNER}<[-<}}]"
        for width in widths[1:]:
            code += f"<<[}}<]}}{_LESS_ZERO}>{'+' * (width - 1)}{_HORNER}<[-<}}]"
        # Three digits: a bare \\0 would take a following entry as its own.
        tail = "".join(f"{table[::-1]}\\000" for table in reversed(later))
        programs.append(f"{code}<.@{tail}{bit[::-1]}\\0{_byte(widths[0])}")
    return programs


def _walk(found: Machine, used: set[int], n: int) -> str:
    """Run :func:`~esolangs.generation.tape_walk.walk_loop`; "0" and n are literal."""
    # Loops between ignored inputs set their counts in code; one loop's is data.
    whole = len(used) == n
    passes = walk_loop(found) if whole else walk_passes(found, used, n)
    code = cancelled(f"<{passes}{walk_answer(found)}.@")
    return f"{code}0\\0\\0\\0{_byte(n * whole)}"


def _held(walk: str, held: int) -> str:
    """Run a :func:`~esolangs.generation.held_walk.held_walks` program.

    Its tape is the text past the ``@``, laid out backwards: a byte overwrites
    its cell, so any character will do there.  The cells between are zero, and
    those past the last of the ``held`` bytes, where the walk's loop ends.
    """
    zero = ">++++++[<++++++++>-]<"
    code = cancelled(f">>>>>{walk}{zero}.").translate(_MIRROR)
    return f"{code}@\\0\\0{'\\0x' * held}{'\\0' * 4}"


_MIRROR = str.maketrans("<>", "><")


def _kept(essential: list[int]) -> Iterator[list[int]]:
    """Yield the inputs to index: the essential ones, then gaps filled too.

    A gap costs a loop of its own, and filling it doubles the table an input;
    the shortest go first.
    """
    places = set(essential)
    yield essential
    gaps = [(b - a, a) for a, b in pairwise(essential) if b - a > 1]
    for length, at in sorted(gaps):
        places.update(range(at, at + length))
        yield sorted(places)


def _skip(count: int) -> str:
    """Read ``count`` ignored inputs into a cell and delete it."""
    return f"{{{',' * count}}}" if count else ""


def _reader(n: int, start: int, digits: list[list[int]], body: str) -> tuple[str, str]:
    """Return code reading inputs ``start`` to ``n - 1``, and its counter cells.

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
    code = _skip(runs[0][0] - start)
    after = "," * (n - 1 - runs[-1][1])
    gaps = [there[0] - here[1] - 1 for here, there in pairwise(runs)]
    if len(runs) == len(digits) > 1 and not any(gaps):
        return f"{code}{{{'<' * len(runs)}[{body}>]{after}}}<", counters
    code += "<" * len(runs) + body
    for gap, (_, _, fresh) in zip(gaps, runs[1:], strict=True):
        # A counter that took ignored bytes is no digit: insert an empty one.
        step = ("}{>" if gap else ">") if fresh else "}"
        code += "," * gap + step + body
    return code + after, counters


def _short(n: int, essential: list[int], entries: str, body: str) -> str:
    """Delete one entry a unit of a single digit, then print the next."""
    code, counters = _reader(n, 0, [essential], body)
    return f"{code}<[-<}}]<.@{entries[::-1]}\\0{counters}"


def _classed(truth_table: str, n: int, essential: list[int]) -> str | None:
    """Sum the inputs by weight, one a class of interchangeable ones, or None.

    One loop reads every input: its weight is a cell of the tail, and each
    unit of its byte moves the weight over a cell and adds it to the digit.
    The digit starts 48 times the weights short, modulo 256, so the bytes
    need no reduction and the entries stop at 256.  Where an input is
    ignored every cell holds one more, for a zero would end the loop.
    A negative weight is 250-odd units, so there only the byte's low bit adds
    it: 14 to 17 chars for 0.005 s a row at n = 12, not 0.3 s.
    """
    weighed = input_weights(truth_table, n, essential=essential)
    programs = []
    for weights, low, entries in [
        *signed_sums(weighed),
        SignedSum(weighed.weights, 0, weighed.table),
    ]:
        if len(entries) > 256:
            continue
        spare = next(k for k in range(256) if all((w + k) % 256 for w in weights))
        less = "-" * spare
        if low:
            add = f"{_PARITY}<[->>{less}[->+<]<<]}}"
        else:
            add = f"{less}{{,[->{{>[-<+>>+<]}}<<]"
        digit = _byte((-low if low else -48 * sum(weights)) % 256)
        cells = "".join(_byte((w + spare) % 256) for w in reversed(weights))
        code = f"<<[{add}}}}}<]}}[-<}}]<.@"
        programs.append(f"{code}{entries[::-1]}\\0{cells}{digit}")
    return min(programs, key=len, default=None)


class _Plan(NamedTuple):
    """A packed program: ``code`` lies between the printed cell and the print."""

    size: int
    code: str
    tail: str
    rows: str
    #: Rows one unit of the last high digit deletes, and the first one read.
    block: int
    first: int
    #: A folded span's answer, or None.
    fold: str | None


def _folds(
    essential: list[int], table: str
) -> Iterator[tuple[list[tuple[int, int]], str, str | None]]:
    """Yield leading inputs with the sides they fold on, the other rows and the answer.

    A quarter's rows are ordered by how many digits :func:`_match` adds.
    """
    yield [], table, None
    constant = constant_span_test(table)
    half, quarter = len(table) // 2, len(table) // 4
    for side in range(2):
        if constant(side * half, (side + 1) * half):
            rest = table[(1 - side) * half : (2 - side) * half]
            yield [(essential[0], side)], rest, table[side * half]
            return
    for a, b in product(range(2), repeat=2) if len(essential) > 2 else ():
        at = 2 * a + b
        if constant(at * quarter, (at + 1) * quarter):
            rest = "".join(
                table[k * quarter :][:quarter] for k in (at ^ 2, at ^ 1, at ^ 3)
            )
            yield [(essential[0], a), (essential[1], b)], rest, table[at * quarter]


def _match(lead: list[tuple[int, int]], reach: int) -> str:
    """Read the leading inputs into a cell that is zero when all match.

    Two also set the first digit, ``reach`` cells left of the second, to one
    less than the number of the three other quarters they name.
    """
    code, at = "{" * len(lead), 0
    for place, side in lead:
        code += ("{" if at else "") + "," * (place + 1 - at)
        code += _LESS_ZERO + "-" * side
        at = place + 1
    if len(lead) < 2:
        return code
    left, right = "<" * reach, ">" * reach
    both = f">[[-]<{left}+{right}>>+<]"
    return f"{code}[[-]{left}+{right}{both}>+<<]>[[-]>+<]}}<}}"


def _plans(n: int, essential: list[int], table: str) -> Iterator[_Plan]:
    """Price every fold and every low digit, at one character an entry."""
    for lead, rows, fold in _folds(essential, table):
        places = essential[len(lead) :]
        for low, count in _splits(len(places), quarter=len(lead) == 2):
            yield _plan(n, lead, places, rows, low, count, fold)


def _splits(width: int, *, quarter: bool) -> Iterator[tuple[int, int]]:
    """Yield the low digit's bits and the number of digits above it.

    A quarter makes the first digit up to three times as large, and a digit
    below the first is planted: 2**8 would wrap to nothing.
    """
    first, rest = (6, 6) if quarter else (8, 7)
    for low in range(1, min(8, width) + 1):
        high = width - low
        if high or low <= first:
            yield low, 1 if high == first else -(-high // rest)


def _plan(
    n: int,
    lead: list[tuple[int, int]],
    places: list[int],
    rows: str,
    low: int,
    count: int,
    fold: str | None,
) -> _Plan:
    """Split the index into ``count`` high digits and a low one."""
    high = len(places) - low
    cuts = [high * i // count for i in range(count)] if count else []
    digits = (
        [places[a:b] for a, b in pairwise([*cuts, high, len(places)])]
        if count
        else [places]
    )
    raw = len(lead) < 2 and all(len(digit) == 8 for digit in digits)
    start = lead[-1][0] + 1 if lead else 0
    code, counters = _reader(n, start, digits, _RAW if raw else _HORNER)
    block = 1 << low if count else len(rows)
    entries = -(-block // _ROWS)
    deletes = []
    for i in range(count):
        step = "[-<}]"
        for plant in [entries, *(1 << len(digit) for digit in digits[i + 1 : -1])]:
            step = f"[-{{{'+' * plant}{step}}}]"
        deletes.append(step)
    # The digits end up beside the front entry, an empty cell between them.
    code = _match(lead, len(counters) // 2 + 1) + code + "}" + "<" * len(digits)
    code += "}".join(deletes) + ("{>>" if count else "")
    # A full byte counts 256 units from zero; a shorter digit is one behind.
    code += ("#" if low == 8 else "+") + f"[{_UNIT}]"
    tail = ("" if count else "x\\0") + ("x" if raw else "\\0") + counters
    size = len(code) + len(tail) + len(rows) // block * entries + 18
    return _Plan(size + 10 * bool(lead), code, tail, rows, block, 48 * raw, fold)


def _packed(plan: _Plan) -> str:
    """Render the entries and the print, a match printing the fold's answer."""
    rows, block, first = plan.rows, plan.block, plan.first
    # Only a full low digit starts its units at one.
    skip = first + (plan.code.endswith(f"#[{_UNIT}]"))
    starts = [at * block for at in range(len(rows) // block)]
    entries = "".join(
        chr(_SPENT + int(span[at : at + _ROWS][::-1], 2))
        for start in starts[first % len(starts) :] + starts[: first % len(starts)]
        for span in [rows[start + skip : start + block] + rows[start : start + skip]]
        for at in range(0, block, _ROWS)
    )
    flip = plan.fold == "1"
    if plan.fold is None:
        flip = entries.count("\\") > entries.count(chr(_FLIP[ord("\\")]))
    if flip:
        entries = entries.translate(_FLIP)
    sign = "+-"[flip]
    if plan.fold is None:
        answer = f"<<[->>>{sign}<<<]>>>.@"
    else:
        answer = f">[[-]<<<[->>>>{sign}<<<<]>>>]>.@"
    entries = entries[::-1].replace("\\", "\\\\")
    return f"{int(flip)}{plan.code}{answer}{entries}{plan.tail}"


def circlefuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return circlefuck(request.table)
