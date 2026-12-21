"""StackFlow's table as a stack's initial contents, popped down to the row.

A symbol costs 4 characters in a stack's contents and about 45 as a rule, so a
block of 2, 4 or 8 rows is one symbol of the table stack and a rule a kind.

    high inputs   the read inputs above the low ones, on stacks 1 and 2,
                  read in turn; a read adds its bit to one pair of
                  unary counters and pops the other, whose every token pushes
                  one on each stack of the first: the count doubles (Horner),
                  with rules that do not grow with n.  An ignored input
                  there renders as `g` whatever its bit, and its rule pops
                  the next symbol unread, so it does not double the blocks
    table         its top is a gate: a token of the second pair pops it, and
                  it pops a flag stack that puts it back; once the stack
                  feeding the first pair runs dry, the flag drops it and adds
                  a token, and from then on each token pops one block, the
                  count's own, whose halves land on the last two stacks
    low inputs    `0` pops the first halves, `1` the second, as in the diagram
"""

from collections import Counter

from esolangs.generation.projection import read_at
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.stackflow._text import (
    INPUT,
    collapse,
    define,
    input_runs,
    symbols,
)


def stored_table(truth_table: str, n: int, used: list[int], low: int) -> TemplateLayout:
    """Store ``2**low`` rows a symbol; ``used`` lists the essential inputs."""
    essential = used[:-low]
    high = len(essential)
    first = (high + 1) // 2
    # Stacks 1 and 2 hold every input above the low ones in order, ignored
    # ones included, split so stack 1's read inputs are the first ``first``:
    # the boundary falls just after stack 1's last read input.
    boundary = essential[first - 1] + 1 if first else used[-low]
    runs = input_runs(used[-low:])
    lows = range(3, 3 + low)
    x1, x2, y1, y2, flag, store, zero, one, out = range(3 + low, 12 + low)
    # Read k (from 0) comes from stack 1 when k is even and adds its bit to Y
    # when high - k is odd, so the last read lands on Y.
    target = ("Y", "X") if high % 2 else ("X", "Y")
    feeds = {target[0]: 1, target[1]: 2}
    order = [
        first - 1 - k // 2 if k % 2 == 0 else high - 1 - k // 2 for k in range(high)
    ]
    full = read_at(truth_table, [*essential, *used[-low:]], n)
    size = 1 << low
    blocks = []
    for count in range(1 << high):
        row = sum(
            (count >> (high - 1 - k) & 1) << (high - 1 - at)
            for k, at in enumerate(order)
        )
        blocks.append(full[row * size : (row + 1) * size])
    names = symbols()
    # The most frequent kinds take the one-letter names.
    symbol = {kind: next(names) for kind, _ in Counter(blocks).most_common()}
    gate = next(names)
    parts: list[str | InputSlot] = []

    def add(number: int, contents: list[str | InputSlot], rules: list[str]) -> None:
        parts.extend(["\n\n"] if parts else [])
        parts.extend(define(number, contents, rules))

    ignored = InputSlot(1, ("g", "g"))
    for stack, span in ((1, range(boundary)), (2, range(boundary, used[-low]))):
        pair = target[stack - 1]
        into, source = (y1, x1) if pair == "Y" else (x1, y1)
        # The stack feeding X runs dry first and ends the doubling.
        tail = f"push `e` on {flag}; pop {store}" if pair == "X" else f"pop {lows[0]}"
        rules = [
            f"`h`: push `h` on {stack}; {tail}",
            f"`0`: pop {source}",
            f"`1`: push `t` on {into}; pop {source}",
        ]
        if any(i not in essential for i in span):
            rules.append(f"`g`: pop {stack}")
        slots = [INPUT if i in essential else ignored for i in span]
        add(stack, ["h", *slots], rules)
    for number, run in zip(lows, runs, strict=True):
        reads = ["`h`: halt", f"`0`: pop {zero}", f"`1`: pop {one}"]
        add(number, ["h", *[INPUT] * len(run)], reads)
    for number, floor, other, after, spend in (
        (x1, "f", (y1, y2), x2, x1),
        (x2, "g", (y1, y2), feeds["X"], x2),
        (y1, "f", (x1, x2), y2, store),
        (y2, "g", (x1, x2), feeds["Y"], store),
    ):
        push = f"push `t` on {other[0]}; push `t` on {other[1]}"
        rules = [
            f"`{floor}`: push `{floor}` on {number}; pop {after}",
            f"`t`: {push}; pop {spend}",
        ]
        add(number, [floor], rules)
    rules = [
        f"`c`: push `c` on {flag}; push `{gate}` on {store}; pop {y1}",
        f"`e`: push `e` on {flag}; push `t` on {y2}; pop {y1}",
    ]
    add(flag, ["c"], rules)

    nodes = {"0": "0", "1": "1"}
    spare = symbols()
    frontier: list[tuple[int, str]] = []

    def split(block: str, read: int) -> str:
        pushes = ""
        middle = len(block) // 2
        for number, half in ((zero, block[:middle]), (one, block[middle:])):
            node = collapse(half)
            if node not in nodes:
                nodes[node] = next(spare)
            frontier.append((number, node))
            pushes += f"push `{nodes[node]}` on {number}; "
        return f"{pushes}pop {read}"

    kinds = [f"`{name}`: {split(kind, y1)}" for kind, name in symbol.items()]
    contents: list[str | InputSlot] = ["h", *(symbol[b] for b in reversed(blocks))]
    contents.append(gate)
    add(store, contents, ["`h`: halt", f"`{gate}`: pop {flag}", *kinds])
    halves: dict[int, dict[str, str]] = {zero: {}, one: {}}
    while frontier:
        number, node = frontier.pop(0)
        if node in halves[number]:
            continue
        if len(node) == 1:
            # The highest low input's stack holds it alone: read, it halts.
            body = f"push `{node}` on {out}; pop {lows[0]}"
        else:
            # A half of 2^k rows reads the k-th lowest input.
            body = split(node, lows[-(len(node).bit_length() - 1)])
        halves[number][node] = f"`{nodes[node]}`: {body}"
    for number in (zero, one):
        add(number, ["h"], ["`h`: halt", *halves[number].values()])
    trail = n - used[-1] - 1
    add(out, [INPUT] * trail or ["0"], ["`0`: halt", "`1`: halt"])
    return layout_fragments(tuple(parts))
