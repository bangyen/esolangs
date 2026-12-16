"""Emitted rule counts and peak stack payload for StackFlow diagrams."""

from collections import Counter
from functools import cache

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.languages.stackflow.generator import _POOL
from esolangs.languages.stackflow.interpreter import _flat, _Image


def _width(symbol: int) -> int:
    return max(1, symbol.bit_length())


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Maximize each unconsumed input independently above the chosen path."""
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

    running: set[tuple[int, int]] = set()

    @cache
    def peak(stack: int, symbol: int) -> int:
        pushes, read = zero.rules[stack][symbol]
        stored = [(s, child) for s, child in pushes if not zero.output[s]]
        if (
            read is None
            or (not stored and is_input(read))
            or (stack, symbol) in running
        ):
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
        # Packed columns: the popped stack's top is the symbol this rule just
        # pushed there, else any symbol it holds (a column's chunk, a
        # self-pushing selector or shared decoder).
        own = [child for s, child in stored if s == read]
        tops = own[-1:] or range(len(zero.rules[read]))
        running.add((stack, symbol))
        later = max(peak(read, top) for top in tops)
        running.discard((stack, symbol))
        return max(0, gain + later)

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
    return {"W": initial + peak(0, root) + pointer}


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

    # Stack headers, initial contents, halt/output/input/tree_start stacks.
    fixed = (
        65
        + 63  # stack 1, stack 2 headers + halt
        + 4 * (26 + len(str(out)) + len(str(halt)))  # 0/1 bit rules on stacks 1, 2
        + sum(
            62
            + 36
            + len(str(3 + j))
            + len(str(out))
            + len(str(halt))
            + 26
            + len(str(out))
            + len(str(halt))
            for j in range(col_count)
        )
        + sum(91 + 2 * len(str(in_first + k)) for k in range(n))
        + 89
        + 3 * len(str(tree_start))
        + len(str(in_first + n - 1))
        + 46
        + 2 * len(str(halt))
        + 64
        + 2 * len(str(out))
        + 2 * (out - 1)  # "\n\n" separators between `out` stacks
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
    chunk_cap = min(leaf_copies, (1 << (1 << m)) - 2)
    col_rule_cost = 42 + len(str(in_first + m - 1))
    col_extra = 0
    for _ in range(col_count):
        rules += chunk_cap * col_rule_cost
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
                rules += 11 + len(str(3 + at))
            else:
                rules += 42 + len(str(in_first + m + c - stride.bit_length()))

    return fixed + rules + col_extra + _spelling(s12_freqs[0]) + _spelling(s12_freqs[1])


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
