"""Push a truth table's answers, then drop half of them an input.

The deque holds the last row's answer in front, and each input that is a zero
drops the front half, so one entry is left.  An ignored input is only read.
From seven inputs those that drop most push numbers instead, and one loop drops a few
entries a pass for them all.

Packed, an entry is a nybble of four answers: the last two essential inputs
shift it by two and by one on a zero, and its low bit is the answer.  Jumping,
the first inputs name a label among the pushes, which leaves the answer's block
in front and those after it behind.  A table few states answer jumps between a
block a state (:mod:`.walk`).

Size:
    O(T) characters, n=4 parity: 47 chars, n=8 and: 51 chars,
    n=10 random 1847: 415 chars.
"""

from itertools import count

from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.nybbleist.walk import READ, walked
from esolangs.runtime._program import Program

#: Whether an entry may be a nybble, and how many inputs may name a label or push
#: a number for the loop.
_PACKED = (False, True)
_JUMPS = range(5)
_TALLIED = range(16)


def nybbleist_request(request: GenerationRequest) -> Program:
    """Emit the shortest of the lookups and the walk."""
    n = len(request.table).bit_length() - 1
    kept = essential_inputs(request.table, n)
    table = read_at(request.table, kept, n)
    programs = [
        _lookup(table, kept, n, jump, tallied, packed=packed)
        for packed in _PACKED
        for jump in _JUMPS
        for tallied in _TALLIED
        if jump + tallied + 2 * packed <= len(kept)
    ]
    programs += filter(None, (walked(request.table), _constant(request.table, n)))
    return min(programs, key=len)


def _constant(table: str, n: int) -> str | None:
    """Read every input and print the one answer, if there is one."""
    if len(set(table)) > 1:
        return None
    return "?Y?Y" * n + "^X1" * int(table[0]) + "!3X@"


def _drops(count: int, tallied: int) -> list[int]:
    """Return what each input drops; the first tallied one does on a one."""
    drops = [1 << at for at in reversed(range(count))]
    if tallied:
        drops.insert(0, drops.pop(tallied - 1))
    return drops


def _lookup(
    table: str, kept: list[int], n: int, jump: int, tallied: int, *, packed: bool
) -> str:
    """Leave the entry the essential inputs name in Y, and print its bit.

    ``tallied`` of the inputs that drop entries push numbers behind the table, and
    one loop then drops the unit, the least of theirs, once for each low one bit of
    each number, down to a zero.
    """
    entries = list(table)
    if packed:
        entries = [f"{int(table[i : i + 4], 2):X}" for i in range(0, len(table), 4)]
    size = len(entries) >> jump
    drops = _drops(size.bit_length() - 1, tallied)
    # The place in front of which each row's drops leave the deque.
    places = [0]
    for at, drop in enumerate(drops):
        on_one = tallied > 0 and at == 0
        places = [
            place + drop * (bit == on_one) for place in places for bit in (False, True)
        ]
    order = sorted(range(size), key=places.__getitem__)
    pushes = [
        "*" + "".join(entries[at + entry] for entry in order)
        for at in range(0, len(entries), size)
    ]
    if jump:
        pushes = ["#Y", *(f":{i:X}{push}" for i, push in enumerate(pushes))]
    loaded = "".join(pushes) + "0" * (tallied > 0)
    names = (f"{k:X}" for k in count(1 << jump))
    # These are used three times, and the first names are the shortest.
    again = next(names) if tallied else ""
    skip, last = (next(names), next(names)) if packed else ("", "")
    steps = ["+YY+YX"] * jump
    for at, drop in enumerate(drops):
        if tallied and at == 0:
            steps.append("*X")
            continue
        name = next(names)
        passes = drop // drops[0]
        # A pass more for each low one bit: 3 is two, and F four.
        dropped = "*" + ("F" * (passes // 4) or "3") if at < tallied else "<X" * drop
        steps.append(f"~X{name}{dropped}:{name}")
    if tallied:
        back = next(names)
        steps[jump + tallied - 1] += (
            f"#{back}:{again}{'<Y' * drops[0]}~X{again}:{back}>X~X{again}"
        )
    found = "<Y!3Y@"
    if packed:
        half = next(names)
        # Either outcome of the first shift reaches the second.
        steps += [
            f"<Y~X{skip}~Y{half}:{half}~Y{skip}:{skip}",
            f"~X{last}~Y{last}:{last}",
        ]
        # NAND with 1 followed by inversion isolates the low bit.
        found = "&Y1^YF!3Y@"
    after = dict(zip(kept, steps, strict=True))
    if jump:
        after[kept[jump - 1]] += loaded
        loaded = ""
    return loaded + "".join(READ + after.get(i, "") for i in range(n)) + found
