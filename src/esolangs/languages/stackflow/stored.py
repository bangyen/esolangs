"""StackFlow's table as a stack's initial contents, popped down to the row.

A symbol costs 4 characters in a stack's contents and about 45 as a rule, so a
block of 4 or 8 rows is one symbol of the table stack and a rule a kind.

    high inputs   `1` pushes its weight `2^j` on the second counter; both then
                  pop the next input, the last one the table
    table         a block pushes its halves on the last two stacks and pops the
                  first counter, so the latest halves lie on top
    counters      `2^0` pops the table; `2^j` pushes `2^(j-1)` on both, by way
                  of a stack that only pops the first counter, as no rule may
                  name a stack twice; the first one's floor pops the second,
                  the second's the first low input
    low inputs    `0` pops the first halves, `1` the second, as in the diagram
"""

from collections import Counter
from itertools import islice, pairwise

from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.stackflow._text import (
    INPUT,
    collapse,
    define,
    input_runs,
    symbols,
)


def stored_table(table: str, n: int, used: list[int], low: int) -> TemplateLayout:
    """Store ``2**low`` rows a symbol.

    ``table`` is read at the ``used`` inputs, more than ``low + 1`` of the ``n``.
    """
    high = len(used) - low
    reads = input_runs(used)
    reads[0] = [*range(used[0]), *reads[0]]
    trail = n - used[-1] - 1
    store, first, second, hop, zero, one = range(len(used) + 1, len(used) + 7)
    # A run of one input leaves its floor, which halts, on top once read.
    bare = next((at for at, run in enumerate(reads, 1) if len(run) == 1), 0)
    halt = bare or one + 1
    out = one + 1 + (not bare)
    parts: list[str | InputSlot] = []

    def add(number: int, contents: list[str | InputSlot], rules: list[str]) -> None:
        parts.extend(["\n\n"] if parts else [])
        parts.extend(define(number, contents, rules))

    weights = list(islice(symbols(), high))
    for at, run in enumerate(reads):
        rules = [f"`0`: pop {zero}", f"`1`: pop {one}"]
        if at < high:
            after = at + 2 if at < high - 1 else store
            push = f"push `{weights[high - 1 - at]}` on {second}"
            rules = [f"`0`: pop {after}", f"`1`: {push}; pop {after}"]
        add(at + 1, ["h", *[INPUT] * len(run)], ["`h`: halt", *rules])

    size = 1 << low
    blocks = [table[at : at + size] for at in range(0, len(table), size)]
    kinds = [block for block, _ in Counter(blocks).most_common()]
    symbol = dict(zip(kinds, symbols(), strict=False))
    halves: dict[int, dict[str, str]] = {zero: {}, one: {}}
    nodes: dict[str, str] = {"0": "0", "1": "1"}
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

    add(
        store,
        ["h", *(symbol[block] for block in reversed(blocks))],
        ["`h`: halt", *(f"`{symbol[kind]}`: {split(kind, first)}" for kind in kinds)],
    )
    for number, after, top in (
        (first, second, high - 1),
        (second, high + 1, high),
    ):
        rules = [
            f"`h`: push `h` on {number}; pop {after}",
            f"`{weights[0]}`: pop {store}",
        ]
        rules += [
            f"`{weight}`: push `{half}` on {first}; push `{half}` on {second}; "
            f"pop {hop}"
            for half, weight in pairwise(weights[:top])
        ]
        add(number, ["h"], rules)
    add(hop, ["r"], [f"`r`: push `r` on {hop}; pop {first}"])

    for number, node in frontier:
        if node in halves[number]:
            continue
        if len(node) == 1:
            body = f"push `{node}` on {out}; pop {halt}"
        else:
            # A half of 2^k rows reads the k-th lowest input.
            body = split(node, len(used) + 2 - len(node).bit_length())
        halves[number][node] = f"`{nodes[node]}`: {body}"
    for number in (zero, one):
        add(number, ["h"], ["`h`: halt", *halves[number].values()])
    if not bare:
        add(halt, ["h"], ["`h`: halt"])
    add(out, [INPUT] * trail or ["0"], ["`0`: halt", "`1`: halt"])
    return layout_fragments(tuple(parts))
