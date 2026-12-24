"""Store eight rows in each register load; count the chosen word down to its bit."""

from collections.abc import Sequence
from itertools import pairwise

#: The last three inputs pick a bit of an eight-row word.
WORD = 8

type _Line = tuple[int, int, int | str]
type _Load = tuple[int, int]


def bank_bits(n: int) -> int:
    """Inputs that pick a register within a bank: the cheapest through n=16."""
    return max(1, min(4, (n - 5) // 2))


def held_registers(n: int) -> range:
    """The register holding '0' and the prefix inputs, full before a bank loads.

    From eight registers a bank they sit two apart, so a literal naming one is a
    step from a free value.
    """
    select = bank_bits(n)
    gap = 2 if select >= 3 else 1
    start = (1 << select) + 1
    return range(start, start + gap * (n - select - 2), gap)


def _scheduled(words: list[int], held: Sequence[int]) -> list[tuple[_Load, int]]:
    """Order a bank's loads as ``((register, literal), correction)``.

    ``a v c`` loads only when registers ``a`` and ``v`` agree, so a literal must
    name a register still at zero, or ``a`` itself.  A load waits for those
    naming its register; a literal that still names a full one is stored as the
    nearest free value and stepped back.
    """
    pending = dict(enumerate(words, 1))
    full = set(held)
    loads = []
    while pending:
        named = {word for register, word in pending.items() if word != register}
        register = next(
            (r for r, word in pending.items() if r not in named or not word),
            next(iter(pending)),
        )
        word = pending.pop(register)
        literal = min(
            (v for v in range(min(word, 1), 256) if v == register or v not in full),
            key=lambda v: (abs(v - word), v),
        )
        loads.append(((register, literal), word - literal))
        if word:
            full.add(register)
    return loads


def scratch_end(n: int) -> int:
    """The first register a lookup of ``n`` inputs never touches."""
    return held_registers(n).stop + 5 + bank_bits(n)


def first_read(n: int) -> int:
    """The register a lookup of ``n`` inputs reads first."""
    return held_registers(n)[-1]


def register_lookup(
    table: str,
    total: int,
    inputs: Sequence[int] | None = None,
    *,
    offset: int = 0,
    dirty: Sequence[int] = (),
) -> str:
    """Load the row's bank, pick its register, then halve it once per bit.

    ``table`` is read at ``inputs``, at least five of the ``total``; an ignored
    input is read into the next one's register.

    ``offset`` is the line it starts on and ``dirty`` the registers an earlier
    lookup left set, which no load may name; it then left the first input in
    :func:`first_read`, so that read is not made.
    """
    inputs = range(total) if inputs is None else inputs
    n = len(inputs)
    reads = iter([b - a for a, b in pairwise([-1, *inputs])])
    select = bank_bits(n)
    size = 1 << select
    height = n - select - 3
    held = held_registers(n)
    # The deepest prefix input is tested most often, so it takes the lowest.
    zero, *prefix = held[0], *reversed(held[1:])
    # Scratch registers stay zero until the bank is loaded.
    scratch, word, half, shift, one, *choice = range(held.stop, held.stop + 5 + select)
    lines: list[_Line] = [(zero, 48, 0)]
    labels: dict[str, int] = {}

    #: One read is already made, after a lookup.
    made = iter([1] if dirty else [])

    def mark(label: str) -> None:
        labels[label] = offset + len(lines)

    def read(register: int) -> None:
        lines.extend([(register, register, -3)] * (next(reads) - next(made, 0)))

    def branch(registers: range | list[int], leaf: str) -> None:
        """Test for '0' at each level; a leaf's own lines follow its path."""
        depth = len(registers)
        for rank in range(1 << depth):
            if rank:
                mark(f"{leaf}{rank}")
            for level in range(depth - _trailing(rank, depth), depth):
                right = rank + (1 << (depth - level - 1))
                lines.append((registers[level], zero, f"{leaf}{right}"))
            emit[leaf](rank)

    def copy_register(rank: int) -> None:
        register = rank + 1
        mark(f"copy{register}")
        # Zero wraps round 256 steps to zero.
        lines.extend(
            [
                (scratch, register, -4),
                (scratch, word, -5),
                (register, 0, f"copy{register}"),
            ]
        )
        if register < size:
            lines.append((0, zero, "bit"))

    banks = [
        [int(table[at : at + WORD][::-1], 2) for at in range(start, stop, WORD)]
        for start in range(0, len(table), WORD * size)
        for stop in [start + WORD * size]
    ]
    loads = [_scheduled(bank, [*held, *dirty]) for bank in banks]

    def falls(rank: int) -> int:
        """The bank this one may run on into, whose first load then jumps.

        Past the last test that sent the row right, every test sends it right
        again.  The load there jumps if its two registers differ.
        """
        after = rank + (1 << _trailing(~rank, height))
        if after >= len(banks):
            return 0
        (register, literal), _ = loads[after][0]
        if literal in held or literal in dirty:
            return 0
        values = dict(enumerate(banks[rank], 1))
        return after if values[register] != values.get(literal, 0) else 0

    entered = {falls(rank) for rank in range(len(banks))}

    def load_bank(rank: int) -> None:
        for at, ((register, literal), correction) in enumerate(loads[rank]):
            guard = "pick" if not at and rank and rank in entered else 0
            lines.append((register, literal, guard))
            step = -5 if correction > 0 else -4
            lines.extend([(0, register, step)] * abs(correction))
        if not falls(rank):
            lines.append((0, zero, "pick"))

    emit = {"bank": load_bank, "register": copy_register}
    for register in prefix:
        read(register)
    lines.append((0, zero, "banks"))
    mark("pick")
    for register in choice:
        read(register)
    branch(choice, "register")
    mark("bit")
    lines.append((one, 49, 0))
    for weight in (4, 2, 1):
        read(scratch)
        lines.append((scratch, one, f"skip{weight}"))
        lines.extend([(scratch, shift, -5)] * weight)
        mark(f"skip{weight}")
    lines.extend([(scratch, scratch, -3)] * (total - 1 - inputs[-1]))
    mark("halve")
    for count in range(2):
        lines.extend(
            [
                (word, 0, f"take{count}"),
                (shift, 0, "next"),
                (one if count else zero, 0, -2),
                (0, 0, -1),
            ]
        )
        mark(f"take{count}")
        lines.append((scratch, word, -4))
    lines.extend([(scratch, half, -5), (0, zero, "halve")])
    mark("next")
    lines.append((scratch, shift, -4))
    mark("rewind")
    lines.extend([(scratch, half, -4), (scratch, word, -5), (half, 0, "rewind")])
    lines.append((0, zero, "halve"))
    mark("banks")
    branch(prefix, "bank")
    return "\n".join(
        f"{a} {b} {labels[c] if isinstance(c, str) else c}" for a, b, c in lines
    )


def _trailing(rank: int, depth: int) -> int:
    """Trailing zero bits of ``rank``, at most ``depth``."""
    return min(depth, (rank & -rank).bit_length() - 1) if rank else depth
