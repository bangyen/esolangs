"""StackFlow's table as a stack's initial contents, popped down to the row.

A symbol costs 4 characters in a stack's contents and about 45 as a rule, so a
block of 2, 4 or 8 rows is one symbol of the table stack and a rule a kind.

    high inputs   the read inputs above the low ones, on stacks 1 and 2,
                  read in turn; a read adds its bit to one pair of
                  unary counters and pops the other, whose every token pushes
                  one on each stack of the first: the count doubles (Horner),
                  with rules that do not grow with n.  An ignored input
                  sits under a symbol that puts itself back, never popped; one
                  between two read inputs starts a stack of its own, so the
                  earlier ones are read through that symbol
    table         its top is a gate: a token of the second pair pops it, and
                  it pops a flag stack that puts it back; once the stack
                  feeding the first pair runs dry, the flag drops it and adds
                  a token, and from then on each token pops one block, the
                  count's own, whose halves land on the last two stacks
    low inputs    `0` pops the first halves, `1` the second, as in the diagram
"""

from collections import Counter
from itertools import pairwise

from esolangs.generation.projection import (
    SignedSum,
    read_at,
)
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
    # Two chains of stacks hold every input above the low ones in order, a
    # stack a run of read inputs over the ignored ones before it.  The later
    # run is read first, so a chain is popped at its last stack.
    chains = [_gaps(essential[:first]), _gaps(essential[first:])]
    feed = len(chains[0]), len(chains[0]) + len(chains[1])
    runs = input_runs(used[-low:])
    lows = range(feed[1] + 1, feed[1] + 1 + low)
    x1, x2, y1, y2, flag, store, zero, one, out = range(lows[-1] + 1, lows[-1] + 10)
    # Read k (from 0) comes from the first chain when k is even and adds its bit
    # to Y when high - k is odd, so the last read lands on Y.
    target = ("Y", "X") if high % 2 else ("X", "Y")
    feeds = {target[0]: feed[0], target[1]: feed[1]}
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

    before = 0
    for pair, last, chain in zip(target, feed, chains, strict=True):
        into, source = (y1, x1) if pair == "Y" else (x1, y1)
        # The stack feeding X runs dry first and ends the doubling.
        tail = f"push `e` on {flag}; pop {store}" if pair == "X" else f"pop {lows[0]}"
        for number, run in enumerate(chain, last + 1 - len(chain)):
            rules = [
                f"`h`: push `h` on {number}; "
                + (tail if run is chain[0] else f"pop {number - 1}"),
                f"`0`: pop {source}",
                f"`1`: push `t` on {into}; pop {source}",
            ]
            contents: list[str | InputSlot] = ["h", *[INPUT] * len(run)]
            if skipped := run[0] - before:
                contents[:0] = ["h", *[INPUT] * skipped]
            if number == 1 < last:
                # The run starts at stack 1, which is not the chain's last.
                rules.append(f"`e`: pop {last}")
                contents.append("e")
            add(number, contents, rules)
            before = run[-1] + 1
    # A leaf halts on the ``h`` right under the highest low input.
    skipped = used[-low] - before
    parked: list[str | InputSlot] = ["h", *[INPUT] * skipped] if skipped else []
    for number, run in zip(lows, runs, strict=True):
        reads = ["`h`: halt", f"`0`: pop {zero}", f"`1`: pop {one}"]
        add(number, [*parked, "h", *[INPUT] * len(run)], reads)
        parked = []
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
    contents = ["h", *(symbol[b] for b in reversed(blocks))]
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


def _gaps(inputs: list[int]) -> list[list[int]]:
    """Split ``inputs`` where they skip one."""
    runs: list[list[int]] = []
    for i in inputs:
        if runs and runs[-1][-1] == i - 1:
            runs[-1].append(i)
        else:
            runs.append([i])
    return runs


def summed_table(lookup: SignedSum, used: list[int]) -> TemplateLayout:
    """Pop its weight in answers a set input, or a clear one at a negative.

    The answers for counts 1 up sit on one stack, the first on top.  A ``1``
    pops one, whose rule pushes it on the next stack and reads on, so that
    stack's top is the answer for the count so far, count 0's from the
    start.  Under the inputs ``e`` pops that answer, which prints itself
    and pops stack 1 down to its ``h``: no pop there reaches the output.
    Each run of read inputs is a stack of its own, linked by ``e``, with the
    ignored inputs before it parked under the link, where nothing pops
    them; the trailing ones sit on the output stack.  A later run's ``1``
    leaves stack 1 the symbol that returns to it.  A run holds inputs of one
    class.  A ``1`` of weight w > 1 starts a chain of w - 1 more pops, each
    symbol leaving the next on stack 1, for no rule may push on a stack
    twice; the last pops a stack of returns.  Two classes of six at n=12:
    4,730 -> 1,070 chars.
    """
    weights, _, answers = lookup
    n = len(weights)
    runs: list[list[int]] = []
    for i in used:
        if runs and runs[-1][-1] == i - 1 and weights[i] == weights[i - 1]:
            runs[-1].append(i)
        else:
            runs.append([i])
    store = len(runs) + 1
    names = (name for name in symbols() if name not in "eh")
    back = dict(zip(range(2, store), names, strict=False))
    # ``chain[k]`` pops k answers, then the returns' stack names the run.
    heavy = max(map(abs, weights))
    returns = store + 3
    chain = [next(names) for _ in range(heavy)] if heavy > 1 else []
    parts: list[str | InputSlot] = []
    before = 0
    for number, run in enumerate(runs, 1):
        reads = [
            "`h`: halt",
            f"`e`: pop {number + 1 if number < len(runs) else store + 1}",
        ]
        zero, one = "01" if weights[run[0]] > 0 else "10"
        reads.append(f"`{zero}`: pop {number}")
        if (weight := abs(weights[run[0]])) > 1:
            ones = f"push `{number}` on {returns}; push `{chain[weight - 1]}` on 1; "
        else:
            ones = f"push `{back[number]}` on 1; " if number > 1 else ""
        reads.append(f"`{one}`: {ones}pop {store}")
        if number == 1:
            light = [at for at in back if abs(weights[runs[at - 1][0]]) == 1]
            reads += [f"`{back[at]}`: pop {at}" for at in light]
            reads += [f"`{name}`: pop {returns}" for name in chain[:1]]
            reads += [
                f"`{name}`: push `{below}` on 1; pop {store}"
                for below, name in pairwise(chain)
            ]
        parked = [INPUT] * (run[0] - before)
        parts += define(number, ["h", *parked, "e", *[INPUT] * len(run)], reads)
        parts.append("\n\n")
        before = run[-1] + 1
    later = answers[:0:-1]
    kinds = [
        f"`{bit}`: push `{bit}` on {store + 1}; pop 1" for bit in sorted(set(later))
    ]
    parts += [*define(store, ["h", *later], ["`h`: halt", *kinds]), "\n\n"]
    prints = [
        f"`{bit}`: push `{bit}` on {store + 2}; pop 1" for bit in sorted(set(answers))
    ]
    parts += define(store + 1, ["h", answers[0]], ["`h`: halt", *prints])
    trail: list[str | InputSlot] = [INPUT] * (n - before)
    parts += ["\n\n", *define(store + 2, trail or ["0"], ["`0`: halt", "`1`: halt"])]
    if chain:
        homes = [at for at, run in enumerate(runs, 1) if abs(weights[run[0]]) > 1]
        rules = ["`h`: halt", *(f"`{at}`: pop {at}" for at in homes)]
        parts += ["\n\n", *define(returns, ["h"], rules)]
    return layout_fragments(tuple(parts))
