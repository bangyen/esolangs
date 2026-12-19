"""Emitted rule counts and peak stack payload for StackFlow diagrams."""

from collections import Counter
from functools import cache
from itertools import product

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.projection import essential_inputs
from esolangs.generation.reachable import row_bounds
from esolangs.languages.stackflow.generator import (
    _POOL,
    _layout,
    _packed_columns,
    _stack,
)
from esolangs.languages.stackflow.interpreter import _flat, _Image


def _width(symbol: int) -> int:
    return max(1, symbol.bit_length())


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: each unconsumed input's wider symbol above the dearest path.

    Packed columns pop stacks whose tops the path does not fix; their
    programs are priced over every row instead.
    """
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


def _filled(program: str, bits: tuple[int, ...]) -> str:
    parts = program.split(TEMPLATE_CHAR)
    return parts[0] + "".join(
        f"{bit}{part}" for bit, part in zip(bits, parts[1:], strict=True)
    )


def level_caps(n: int) -> list[int]:
    """Maximum nonconstant subtables by height, smallest first."""
    caps = []
    masks = 4
    for height in range(1, n + 1):
        places = 1 << (n - height)
        caps.append(min(places, masks - 2))
        masks = min(masks * masks, places + 2)
    return caps


def _spelling(frequencies: Counter[int]) -> int:
    """Extra characters beyond one letter per mention on one stack."""
    width, left, capacity = 1, len(_POOL), len(_POOL)
    extra = 0
    for uses, names in sorted(frequencies.items(), reverse=True):
        remaining = names
        while remaining:
            take = min(left, remaining)
            extra += take * uses * (width - 1)
            remaining -= take
            left -= take
            if not left:
                width += 1
                capacity *= len(_POOL)
                left = capacity
    return extra


def _text(number: int, contents: list[str], rules: list[str]) -> int:
    """Characters of one emitted stack, with its leading blank line."""
    return 2 + sum(map(len, _stack(number, list(contents), rules)))


def _columns(
    cols: int, leaves: int, values: int, read: int, out: int, halt: int
) -> int:
    """Most characters of the column chunk rules, shared stacks and answers.

    A chunk held by h columns costs min(inline, shared): h dispatch lines,
    or h one-line redirects plus its own stack (the generator keeps the
    shorter).  Both are affine in h, so the cost is concave and an even
    split of the holders maximises it.  Shared stacks are numbered from
    ``out + 1`` by holder count, so the two-digit numbers go to the most
    held chunks: rank r is priced at ``out + 1 + r``, never below its real
    number.  Each column holds at most ``leaves`` chunks, a constant one
    among them.  One-letter names: the spelling is charged separately.
    """
    inline = len(f"* `x`: push `y` on 1; push `z` on 2; pop {read}\n")

    def chunk(h: int, stack: int) -> int:
        own = _text(
            stack,
            ["r"],
            [f"`r`: push `r` on {stack}; push `y` on 1; push `z` on 2; pop {read}"],
        )
        return min(h * inline, h * len(f"* `x`: pop {stack}\n") + own) if h else 0

    def even(budget: int, count: int, stack: int) -> int:
        h, extra = divmod(budget, count) if count else (0, 0)
        return extra * chunk(h + 1, stack) + (count - extra) * chunk(h, stack)

    # Ranks below ``short`` take a two-digit number; the rest, three.
    short = min(values, max(0, 100 - out - 1))
    answers = sorted(
        (
            len(f"`0`: push `0` on {3 + j}; push `0` on {out}; pop {halt}") - 9,
            len(f"\n* `1`: push `1` on {out}; pop {halt}"),
        )[bit]
        for j in range(cols)
        for bit in (0, 1)
    )[::-1]
    best = 0
    for constants in range(2 * cols + 1):
        # Constants fill the columns two at a time, longest answers first.
        budget = sum(
            min(values, leaves - min(2, max(0, constants - 2 * j))) for j in range(cols)
        )
        budget = min(budget, cols * values)
        for front in range(min(budget, short * cols) + 1):
            back = min(budget - front, (values - short) * cols)
            # Every two-digit chunk is held at least as often as any other.
            if (
                short
                and values > short
                and front // short < -(-back // (values - short))
            ):
                continue
            best = max(
                best,
                sum(answers[:constants])
                + even(front, short, 99)
                + even(back, values - short, out + values),
            )
    return best


def _bdd_size(n: int) -> int:
    """Exact worst-case size of the reduced BDD layout at n inputs."""
    fixed = 252 + 89 * n + 2 * (n + 3)
    fixed += 2 * sum(len(str(i)) - 1 for i in range(1, n + 5))
    leaves = (2 if n == 1 else 4) * (26 + len(str(n + 4)) + len(str(n + 3)))
    rules = 42 + len(str(n + 2))  # Root rule, on stack 1 only.
    frequencies: Counter[int] = Counter()
    for height, names in enumerate(level_caps(n - 1), 1):
        rules += 2 * names * (42 + len(str(height + 2)))
        # One target per parent occurrence; at most two rule copies of
        # each ordered pair, with either child or either bit on the other side.
        incoming = min(1 << (n - height - 1), 2 * names * (names + 2))
        uses, rem = divmod(incoming, names)
        frequencies[1 + uses] += names - rem
        frequencies[2 + uses] += rem
    extra = _spelling(frequencies)
    frequencies[2] += 1  # Root definition and initial stack entry.
    return fixed + leaves + rules + extra + _spelling(frequencies)


def _packed_size(n: int, m: int, c: int) -> int | None:
    """Upper bound on _packed_columns(table, m, c) at n inputs."""
    if n <= m + c:
        return None
    col_count = 1 << c
    in_first = 3 + col_count
    tree_start = in_first + n
    halt = tree_start + 1
    out = halt + 1

    # Every stack's exact text with one-letter names (spelling is charged
    # below); a rule line costs its text plus "* " and a newline.  Stacks 1
    # and 2 answer both bits; the out stack's tail is one `0`.
    answers = [f"`{bit}`: push `{bit}` on {out}; pop {halt}" for bit in "01"]
    fixed = (
        _text(1, ["h", "x"], ["`h`: halt", *answers])
        - 2  # stack 1 has no blank line before it
        + _text(2, ["h"], ["`h`: halt", *answers])
        # One stack per input maximises: a shared run adds one slot, not a stack.
        + sum(
            _text(
                in_first + k,
                ["h", TEMPLATE_CHAR],
                ["`h`: halt", "`0`: pop 1", "`1`: pop 2"],
            )
            for k in range(n)
        )
        + _text(
            tree_start,
            ["r"],
            [
                f"`r`: push `r` on {tree_start}; push `x` on 1; push `x` on 2; "
                f"pop {in_first + m + c - 1}"
            ],
        )
        + _text(halt, ["h"], ["`h`: halt"])
        + _text(out, ["0"], ["`0`: halt", "`1`: halt"])
    )

    # Top BDD (heights m + c + 1 .. n - 1) and root (height n).
    caps = level_caps(n - 1)
    rules = 42 + len(str(in_first + n - 1))  # root rule on stack 1
    s12_freqs: list[Counter[int]] = [Counter(), Counter()]
    s12_freqs[0][2] += 1  # root definition + initial entry

    for h in range(m + c + 1, n):
        names = caps[h - 1]
        copies = min(2 * names, 1 << (n - h))
        rules += copies * (42 + len(str(in_first + h)))
        incoming = min(1 << (n - h - 1), 2 * names * (names + 2))
        for st in (0, 1):
            uses, rem = divmod(incoming, names)
            s12_freqs[st][1 + uses] += names - rem
            s12_freqs[st][2 + uses] += rem

    # Leaves at height m + c.
    leaf_names = caps[m + c - 1]
    leaf_copies = min(2 * leaf_names, 1 << (n - m - c))
    push_base = sum(14 + len(str(3 + j)) for j in range(col_count))
    rules += leaf_copies * (8 + push_base + 4 + len(str(tree_start)))
    incoming = min(1 << (n - m - c - 1), 2 * leaf_names * (leaf_names + 2))
    for st in (0, 1):
        uses, rem = divmod(incoming, leaf_names)
        s12_freqs[st][1 + uses] += leaf_names - rem
        s12_freqs[st][2 + uses] += rem

    # Column rules and column name spelling cost.
    values = (1 << (1 << m)) - 2
    chunk_cap = min(leaf_copies, values)
    read = in_first + m - 1
    fixed += sum(_text(3 + j, ["0"], ["`0`: halt"]) for j in range(col_count))
    rules += _columns(col_count, leaf_copies, values, read, out, halt)
    col_extra = 0
    for _ in range(col_count):
        col_freq: Counter[int] = Counter()
        uses, rem = divmod(leaf_copies, chunk_cap)
        col_freq[1 + uses] += chunk_cap - rem
        col_freq[2 + uses] += rem
        col_extra += _spelling(col_freq)

    # Decoder rules (heights 1 .. m - 1) and column-select tree.
    for h in range(1, m):
        d_names = (1 << (1 << h)) - 2
        rules += 2 * d_names * (42 + len(str(in_first + h)))
        for st in (0, 1):
            s12_freqs[st][1 + col_count * chunk_cap] += d_names
    for k in range(1, c + 1):
        stride = 1 << k
        for at in range(stride):
            st = int(at >= stride // 2)
            s12_freqs[st][2] += 1
            if stride == col_count:
                rules += 12 + len(str(3 + at))
            else:
                rules += 42 + len(str(in_first + m + c - stride.bit_length()))

    return fixed + rules + col_extra + _spelling(s12_freqs[0]) + _spelling(s12_freqs[1])


def route_sizes(table: str) -> dict[str, int]:
    """The m=3, c=3 packed layout, raced from nine essential inputs; else shipped."""
    n = len(table).bit_length() - 1
    if len(essential_inputs(table, n)) < 9:
        return {"m=3 c=3": len(_layout(table).source)}
    return {"m=3 c=3": len(_packed_columns(table, 3, 3).source)}


def size_terms(n: int, _: str) -> dict[str, int]:
    """Upper bound on emitted StackFlow source length at n inputs."""
    best = _bdd_size(n)
    if n >= 9:
        for m in (2, 3):
            for c in range(2, min(6, n - m)):
                packed = _packed_size(n, m, c)
                if packed is not None and packed < best:
                    best = packed
    return {"S": best}
