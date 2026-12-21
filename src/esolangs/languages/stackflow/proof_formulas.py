"""Emitted text and peak stack payload for StackFlow programs."""

from functools import cache
from itertools import product

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.reachable import row_bounds
from esolangs.languages.stackflow._text import POOL, define
from esolangs.languages.stackflow.interpreter import _flat, _Image


def _width(symbol: int) -> int:
    return max(1, symbol.bit_length())


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: each unconsumed input's wider symbol above the dearest path.

    Packed columns pop stacks whose tops the path does not fix; their
    programs are priced over every row instead, and a stored table's by
    ``_stored_peak``.
    """
    if TEMPLATE_CHAR in program.split("\n", 4)[3]:
        return {"W": _stored_peak(program)}
    packed = False
    zero, one = (_Image(program.replace(TEMPLATE_CHAR, bit)) for bit in "01")
    initial = sum(
        max(_width(a), _width(b))
        for left, right in zip(zero.initial, one.initial, strict=True)
        for a, b in zip(_flat(left), _flat(right), strict=True)
    )

    def is_input(stack: int) -> bool:
        # An input stack's bits push nothing and pop stack 1 or 2.
        names, rules = zero.names[stack], zero.rules[stack]
        return all(
            bit in names and rules[names.index(bit)] == ((), target)
            for bit, target in (("0", 0), ("1", 1))
        )

    @cache
    def peak(stack: int, symbol: int) -> int:
        nonlocal packed
        pushes, read = zero.rules[stack][symbol]
        stored = [(s, child) for s, child in pushes if not zero.output[s]]
        if read is None or (not stored and is_input(read)):
            # A halt, a leaf writing straight to output, or a constant root
            # popping the stack it sits on: nothing more is stored.
            return 0
        gain = sum(_width(child) for _, child in stored) - _width(symbol)
        if is_input(read):
            # Neither child is a floor: its rule continues, and a proper
            # subtable cannot push its own name back. Both children survive
            # through the input pop; the unused sibling stays on its stack.
            input_width = max(_width(zero.names[read].index(bit)) for bit in "01")
            future = max(peak(s, child) for s, child in stored if s in (0, 1))
            return max(0, gain + max(0, future - input_width))
        packed = True
        return 0

    root = _flat(zero.initial[0])[0]
    # The highest input stack is read first. A separate halt stack, when
    # present, is higher and every leaf targets it. Thus every path visits
    # the widest pop target, even if it reaches a leaf early.
    pointer = max(
        _width(target)
        for rules in zero.rules
        for _, target in rules
        if target is not None
    )
    total = initial + peak(0, root) + pointer
    if packed:
        fills = (_filled(program, bits) for bits in product((0, 1), repeat=n))
        total = max(row_bounds("StackFlow", fill, [()])[1] for fill in fills)
    return {"W": total}


def _stored_peak(program: str) -> int:
    """At most this payload: the table's walk, above every other stack at its fullest.

    Each popped block leaves its halves on the last two stacks.  A unit of the
    count is at most four tokens on the two counter pairs: a popped token
    pushes one on each stack of the other pair.
    """
    image = _Image(program.replace(TEMPLATE_CHAR, "1"))
    stacks = [_flat(stack) for stack in image.initial]
    store = max(range(len(stacks)), key=lambda at: len(stacks[at]))
    total = sum(_width(symbol) for held in stacks for symbol in held)
    grown = peak = 0
    for symbol in stacks[store][:-1]:
        pushes, _ = image.rules[store][symbol]
        grown += sum(_width(half) for _, half in pushes) - _width(symbol)
        peak = max(peak, grown)
    # The count runs to the number of blocks: the gate and the floor aside.
    units = len(stacks[store]) - 2
    counters = range(store - 5, store - 1)
    token = max(_width(image.names[at].index("t")) for at in counters)
    total += 4 * units * token
    # A half is replaced by its own halves, at most once a low input.
    wide = max(_width(len(image.names[at]) - 1) for at in (store + 1, store + 2))
    low = store - 7
    return total + peak + 2 * wide * low + _width(len(stacks))


def _filled(program: str, bits: tuple[int, ...]) -> str:
    parts = program.split(TEMPLATE_CHAR)
    return parts[0] + "".join(
        f"{bit}{part}" for bit, part in zip(bits, parts[1:], strict=True)
    )


def _text(number: int, contents: list[str], rules: list[str]) -> int:
    """Characters of one emitted stack, with its leading blank line."""
    return 2 + sum(map(len, define(number, list(contents), rules)))


def _diagram_size(n: int) -> int:
    """Exact worst case of the reduced diagram through five inputs.

    All names have one letter.  A height holds each nonconstant subtable
    once on each stack, and no more than its places.
    """
    fixed = 252 + 89 * n + 2 * (n + 3)
    fixed += 2 * sum(len(str(i)) - 1 for i in range(1, n + 5))
    leaves = (2 if n == 1 else 4) * (26 + len(str(n + 4)) + len(str(n + 3)))
    rules = 42 + len(str(n + 2))  # Root rule, on stack 1 only.
    for height in range(1, n):
        masks = 2**2**height - 2
        places = 1 << (n - height - 1)
        # Distinct parents of one subtable need distinct siblings.
        rules += 2 * min(places, masks) * (42 + len(str(height + 2)))
    return fixed + leaves + rules


def _stored_size(n: int, low: int) -> int:
    """Worst case of ``stored_table`` at one to three low inputs.

    Every input is read and every block kind is there, as often as the others,
    so the most mentions take the one-letter names; halves have their own.
    """
    high = n - low
    lows = list(range(3, 3 + low))
    x1, x2, y1, y2, flag, store, zero, one, out = range(3 + low, 12 + low)
    target = ("Y", "X") if high % 2 else ("X", "Y")
    feeds = {target[0]: 1, target[1]: 2}
    size = -2  # The first stack has no blank line before it.
    for stack, slots in ((1, (high + 1) // 2), (2, high // 2)):
        pair = target[stack - 1]
        into, source = (y1, x1) if pair == "Y" else (x1, y1)
        tail = f"push `e` on {flag}; pop {store}" if pair == "X" else f"pop {lows[0]}"
        rules = [f"`h`: push `h` on {stack}; {tail}", f"`0`: pop {source}"]
        rules.append(f"`1`: push `t` on {into}; pop {source}")
        size += _text(stack, ["h", *TEMPLATE_CHAR * slots], rules)
    for number in lows:
        rules = ["`h`: halt", f"`0`: pop {zero}", f"`1`: pop {one}"]
        size += _text(number, ["h", TEMPLATE_CHAR], rules)
    for number, floor, other, after, spend in (
        (x1, "f", (y1, y2), x2, x1),
        (x2, "g", (y1, y2), feeds["X"], x2),
        (y1, "f", (x1, x2), y2, store),
        (y2, "g", (x1, x2), feeds["Y"], store),
    ):
        push = f"push `t` on {other[0]}; push `t` on {other[1]}"
        rules = [f"`{floor}`: push `{floor}` on {number}; pop {after}"]
        size += _text(number, [floor], [*rules, f"`t`: {push}; pop {spend}"])
    rules = [f"`c`: push `c` on {flag}; push `x` on {store}; pop {y1}"]
    rules.append(f"`e`: push `e` on {flag}; push `t` on {y2}; pop {y1}")
    size += _text(flag, ["c"], rules)
    split = f"push `x` on {zero}; push `x` on {one}; pop"
    blocks = 1 << high
    kinds = min(blocks, 1 << (1 << low))
    rules = ["`h`: halt", f"`x`: pop {flag}", *[f"`x`: {split} {y1}"] * kinds]
    size += _text(store, ["h", *"x" * (blocks + 1)], rules)
    # A half of 2^k rows, k < low, is a node reading the k-th lowest input.
    halves = [
        f"`x`: {split} {lows[-height]}"
        for height in range(1, low)
        for _ in range(2**2**height - 2)
    ]
    halves += [f"`{bit}`: push `{bit}` on {out}; pop {lows[0]}" for bit in "01"]
    size += sum(_text(number, ["h"], ["`h`: halt", *halves]) for number in (zero, one))
    size += _text(out, ["0"], ["`0`: halt", "`1`: halt"])
    each, more = divmod(blocks, kinds)
    letter = min(kinds, len(POOL))
    # Two-letter kinds: their mentions in the contents and their rules; the
    # gate, named after them, three mentions.
    size += blocks - letter * each - min(more, letter) + kinds - letter
    return size + 3 * (kinds >= len(POOL))


def size_terms(n: int, _: str) -> dict[str, int]:
    """Upper bound on emitted StackFlow source length at n inputs."""
    if n < 6:
        return {"S": _diagram_size(n)}
    return {"S": min(_stored_size(n, low) for low in (1, 2, 3))}
