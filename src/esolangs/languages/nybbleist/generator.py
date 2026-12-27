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

from itertools import count as count_from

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
    # Lookups are measured from their pieces and only the shortest is written:
    # writing up to 160 of T entries, more as inputs are kept, made the work
    # x5.62 from n=12 to n=14 on CI (weekly run 51896846788).
    entries = {packed: _entries(table, packed=packed) for packed in _PACKED}
    lookups = [
        (packed, jump, tallied)
        for packed in _PACKED
        for jump in _JUMPS
        for tallied in _TALLIED
        if jump + tallied + 2 * packed <= len(kept)
    ]
    pieces = [
        _pieces(len(entries[packed]), kept, n, jump, tallied, packed=packed)
        for packed, jump, tallied in lookups
    ]
    sizes = [
        _length(piece, len(entries[packed]) >> jump)
        for piece, (packed, jump, _) in zip(pieces, lookups, strict=True)
    ]
    others = [p for p in (walked(request.table), _constant(request.table, n)) if p]
    # A tie goes to the first, lookups before the walk, as min() over all did.
    best = min(range(len(sizes)), key=sizes.__getitem__, default=None)
    if best is None or any(len(other) < sizes[best] for other in others):
        return min(others, key=len)
    packed, jump, tallied = lookups[best]
    return _write(pieces[best], entries[packed], jump, tallied)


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


def _entries(table: str, *, packed: bool) -> list[str]:
    """Return the one-character entries pushed: answers, or nybbles of four."""
    if packed:
        return [f"{int(table[i : i + 4], 2):X}" for i in range(0, len(table), 4)]
    return list(table)


def _length(pieces: list[tuple[str, int]], size: int) -> int:
    """Return the length :func:`_write` gives, each block ``size`` entries."""
    return sum(len(text) * times if text else size for text, times in pieces)


def _write(
    pieces: list[tuple[str, int]], entries: list[str], jump: int, tallied: int
) -> str:
    """Join the pieces: a text some times over, or ``("", at)`` for a block.

    A block is the entries from ``at`` in the order the drops leave them.
    """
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
    return "".join(
        text * times if text else "".join(entries[times + entry] for entry in order)
        for text, times in pieces
    )


def _lookup(
    table: str, kept: list[int], n: int, jump: int, tallied: int, *, packed: bool
) -> str:
    """Leave the entry the essential inputs name in Y, and print its bit."""
    entries = _entries(table, packed=packed)
    pieces = _pieces(len(entries), kept, n, jump, tallied, packed=packed)
    return _write(pieces, entries, jump, tallied)


def _pieces(
    count: int, kept: list[int], n: int, jump: int, tallied: int, *, packed: bool
) -> list[tuple[str, int]]:
    """Return :func:`_lookup`'s program as pieces for :func:`_write`.

    ``tallied`` of the inputs that drop entries push numbers behind the table, and
    one loop then drops the unit, the least of theirs, once for each low one bit of
    each number, down to a zero.  Repeats stay pieces, so a lookup is measured in
    time independent of T.
    """
    size = count >> jump
    drops = _drops(size.bit_length() - 1, tallied)
    blocks = range(0, count, size)
    if jump:
        pushes = [("#Y", 1)]
        pushes += [
            p for i, at in enumerate(blocks) for p in ((f":{i:X}*", 1), ("", at))
        ]
    else:
        pushes = [p for at in blocks for p in (("*", 1), ("", at))]
    loaded = [*pushes, ("0", int(tallied > 0))]
    names = (f"{k:X}" for k in count_from(1 << jump))
    # These are used three times, and the first names are the shortest.
    again = next(names) if tallied else ""
    skip, last = (next(names), next(names)) if packed else ("", "")
    steps = [[("+YY+YX", 1)] for _ in range(jump)]
    for at, drop in enumerate(drops):
        if tallied and at == 0:
            steps.append([("*X", 1)])
            continue
        name = next(names)
        passes = drop // drops[0]
        # A pass more for each low one bit: 3 is two, and F four.
        dropped = (
            [("*", 1), ("F", passes // 4) if passes // 4 else ("3", 1)]
            if at < tallied
            else [("<X", drop)]
        )
        steps.append([(f"~X{name}", 1), *dropped, (f":{name}", 1)])
    if tallied:
        back = next(names)
        steps[jump + tallied - 1] += [
            (f"#{back}:{again}", 1),
            ("<Y", drops[0]),
            (f"~X{again}:{back}>X~X{again}", 1),
        ]
    found = "<Y!3Y@"
    if packed:
        half = next(names)
        # Either outcome of the first shift reaches the second.
        steps += [
            [(f"<Y~X{skip}~Y{half}:{half}~Y{skip}:{skip}", 1)],
            [(f"~X{last}~Y{last}:{last}", 1)],
        ]
        # NAND with 1 followed by inversion isolates the low bit.
        found = "&Y1^YF!3Y@"
    after = dict(zip(kept, steps, strict=True))
    if jump:
        after[kept[jump - 1]] += loaded
        loaded = []
    reads = [p for i in range(n) for p in ((READ, 1), *after.get(i, ()))]
    return [*loaded, *reads, (found, 1)]
