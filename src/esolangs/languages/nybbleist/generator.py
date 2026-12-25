"""Push a truth table's answers, then drop half of them an input.

The deque holds the last row's answer in front, and each input that is a zero
drops the front half, so one entry is left.  An ignored input is only read.

Packed, an entry is a nybble of four answers: the last two essential inputs
shift it by two and by one on a zero, and its low bit is the answer.  Jumping,
the first inputs name a label among the pushes, which leaves the answer's block
in front and those after it behind.  A table few states answer jumps between a
block a state (:mod:`.walk`).

Size:
    O(T) characters, n=4 parity: 47 chars, n=8 and: 51 chars,
    n=10 random 1847: 460 chars.
"""

from itertools import count

from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.nybbleist.walk import READ, walked
from esolangs.runtime._program import Program

#: Whether an entry may be a nybble, and how many inputs may name a label.
_PACKED = (False, True)
_JUMPS = range(5)


def nybbleist_request(request: GenerationRequest) -> Program:
    """Emit the shortest of the lookups and the walk."""
    n = len(request.table).bit_length() - 1
    kept = essential_inputs(request.table, n)
    table = read_at(request.table, kept, n)
    programs = [
        _lookup(table, kept, n, jump, packed=packed)
        for packed in _PACKED
        for jump in _JUMPS
        if jump + 2 * packed <= len(kept)
    ]
    programs += filter(None, (walked(request.table), _constant(request.table, n)))
    return min(programs, key=len)


def _constant(table: str, n: int) -> str | None:
    """Read every input and print the one answer, if there is one."""
    if len(set(table)) > 1:
        return None
    return "?Y?Y" * n + "^X1" * int(table[0]) + "!3X@"


def _lookup(table: str, kept: list[int], n: int, jump: int, *, packed: bool) -> str:
    """Leave the entry the essential inputs name in Y, and print its bit."""
    entries = list(table)
    if packed:
        entries = [f"{int(table[i : i + 4], 2):X}" for i in range(0, len(table), 4)]
    size = len(entries) >> jump
    pushes = [
        "*" + "".join(reversed(entries[at : at + size]))
        for at in range(0, len(entries), size)
    ]
    if jump:
        pushes = ["#Y", *(f":{i:X}{push}" for i, push in enumerate(pushes))]
    steps = ["+YY+YX"] * jump
    names = (f"{k:X}" for k in count(1 << jump))
    while size > 1:
        size //= 2
        name = next(names)
        steps.append(f"~X{name}{'<X' * size}:{name}")
    found = "<Y!3Y@"
    if packed:
        skip, half, last = next(names), next(names), next(names)
        # Either outcome of the first shift reaches the second.
        steps += [
            f"<Y~X{skip}~Y{half}:{half}~Y{skip}:{skip}",
            f"~X{last}~Y{last}:{last}",
        ]
        # NAND with 1 followed by inversion isolates the low bit.
        found = "&Y1^YF!3Y@"
    after = dict(zip(kept, steps, strict=True))
    loaded = "".join(pushes)
    if jump:
        after[kept[jump - 1]] += loaded
        loaded = ""
    return loaded + "".join(READ + after.get(i, "") for i in range(n)) + found
