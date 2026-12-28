"""StackFlow's table as a stack's initial contents, popped down to the row.

A symbol costs 4 characters in a stack's contents and about 45 as a rule, so a
block of four rows is one symbol of the table stack and a rule a kind.  Blocks of
two rows have four kinds, not sixteen, which is shorter through nine inputs.

    inputs        all on one stack, where `0` pops the first of two stacks and
                  `1` the second.  Above the two low inputs these hold `y`:
                  the first's reads on, the second's adds one to a unary count
    count         `s` empties the count back onto the inputs two for one, from
                  where the tokens return before the next input shows, so it
                  doubles (Horner) with rules that do not grow with n
    table         each token pops a gate, which returns to the count until
                  `e`, under the last high input, leaves it popping the table:
                  a block a token, whose halves land on the two stacks
    halves        the gate puts a `0` on both stacks before each block, so a
                  block's rule names a half only when it is not 00, and a half
                  lies on the `0` that it may still need
    low inputs    pop a half each, the first of them to land the next two bits
    ignored ones  a high one is read under `n`, which hides the second `y` for
                  a read, and `r` puts that back; those before the first read
                  input or between the low two are never popped
    two rows      a half is an answer, and one low input picks it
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
    define,
    symbols,
)


def stored_table(truth_table: str, n: int, used: list[int], low: int) -> TemplateLayout:
    """Store ``2**low`` rows a symbol, 2 or 4; ``used`` lists the essential inputs."""
    first, b, rest = used[0], used[low - 1], used[low:]
    # The low inputs share a stack with the rest unless ignored ones part them.
    main = 1 + (b > first + 1)
    count, gate, store, zero, one, halt, out = range(main + 1, main + 8)
    high = len(rest)
    full = read_at(truth_table, used, n)
    # The last input is read first and weighs most; a block is named by its two
    # halves, the rows of each value of the second input.
    halves = []
    for index in range(1 << high):
        row = int(f"{index:0{high}b}"[::-1], 2)
        halves.append((full[row :: 2 << high], full[row + (1 << high) :: 2 << high]))
    # The most frequent kinds take the one-letter names.
    kinds = Counter(halves).most_common()
    symbol = dict(zip((kind for kind, _ in kinds), symbols(), strict=False))
    parts: list[str | InputSlot] = []

    def add(number: int, contents: list[str | InputSlot], rules: list[str]) -> None:
        parts.extend(["\n\n"] if parts else [])
        parts.extend(define(number, contents, rules))

    def push(*pairs: tuple[str, int]) -> str:
        return "".join(f"push `{name}` on {number}; " for name, number in pairs)

    reads = [f"`0`: pop {zero}", f"`1`: pop {one}"]
    contents: list[str | InputSlot] = ["h"]
    if first:
        contents += [INPUT] * first
        contents.append("h")
    contents += [INPUT] * (low - 1)
    if main > 1:
        rules = ["`h`: halt", *reads, "`n`: pop 2"]
        add(1, [*contents, "n"], rules)
        contents = ["h", *[INPUT] * (b - first - 1)]
    contents += [INPUT, "s", "e"]
    for before, at in pairwise([b, *rest]):
        if before > b:
            contents.append("s")
        if skipped := at - before - 1:
            contents.append("r")
            for _ in range(skipped):
                contents += [INPUT, "n"]
        contents.append(INPUT)
    rules = [
        "`h`: halt",
        *reads,
        f"`t`: {push(('u', count))}pop {main}",
        f"`s`: pop {count}",
        f"`e`: {push(('e', gate), ('v', count))}pop {main}",
    ]
    skips = "r" in contents
    if skips:
        rules += [f"`{name}`: {push((to, one))}pop {main}" for name, to in ("nn", "ry")]
    add(main, contents, rules)
    rules = [
        f"`g`: {push(('g', count))}pop {main}",
        f"`u`: {push(('t', main), ('v', count))}pop {gate}",
        f"`v`: {push(('t', main))}pop {gate}",
    ]
    add(count, ["g"], rules)
    rules = [
        f"`c`: {push(('c', gate))}pop {count}",
        f"`e`: {push(('e', gate), ('0', zero), ('0', one))}pop {store}",
    ]
    add(gate, ["c"], rules)

    # A half is a leaf's bit, or reads the first input, whose bit picks it.
    half = {"0": "0", "1": "1", "00": "0", "11": "1", "01": "!", "10": '"'}

    def laid(pair: tuple[str, str]) -> str:
        """Push a block's halves over the gate's `0`."""
        named = zip(pair, (zero, one), strict=True)
        return push(*((half[bits], at) for bits, at in named if half[bits] != "0"))

    rules = [f"`{name}`: {laid(pair)}pop {count}" for pair, name in symbol.items()]
    contents = ["h", *(symbol[pair] for pair in reversed(halves))]
    add(store, contents, ["`h`: halt", *rules])
    landed = [{pair[at] for pair in halves} for at in (0, 1)]
    split = (landed[0] | landed[1]) & {"01", "10"}
    for at, number in enumerate((zero, one)):
        rules = [f"`y`: {push(('y', number), *[('v', count)] * at)}pop {main}"]
        if at and skips:
            rules.append(f"`n`: pop {main}")
        leaves = {"0", *(bits[at] for bits in split)}
        leaves |= {half[bits] for bits in landed[at] - split}
        rules += [f"`{bit}`: {push((bit, out))}pop {halt}" for bit in sorted(leaves)]
        for bits in sorted(split & landed[at]):
            # Its own `0` is the one it lay on.
            laying = [(bits[0], zero), (bits[1], one)]
            if bits[at] == "0":
                del laying[at]
            rules.append(f"`{half[bits]}`: {push(*laying)}pop 1")
        add(number, ["y"], rules)
    add(halt, ["h"], ["`h`: halt"])
    add(out, [INPUT] * (n - used[-1] - 1) or ["0"], ["`0`: halt", "`1`: halt"])
    return layout_fragments(tuple(parts))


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
    4,730 -> 1,070 chars (2026-12-26).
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


def six_rows(truth_table: str, n: int) -> TemplateLayout:
    """Store six rows a symbol: three halves of two rows on three stacks.

    Input 0 waits alone on stack 1 under `n`, which starts stack 2's reads.
    Inputs 1 to n-1 build their index q, the last weighing most, as the
    stored route's Horner count plus one.  Then each token pops a gate of
    three states.  The first pushes `0` on half stacks A, B and C and pops
    the table, a symbol of 64 kinds whose rule pushes its halves that are
    not 00; the other two only return.  Each state also pushes a marker on
    stack 2, so the last one, stack 2's top when the count runs out, pops
    the half of position q mod 3 in block q div 3.  A half 00 or 11 prints
    its bit; 01 and 10 push the answer for each value of input 0 on A and
    B and pop stack 1, whose `0` pops A and `1` pops B.  A and B are also
    the stacks the high inputs pop, holding `y`.  Every input is read.
    """
    first, main, count, gate, store, at_a, at_b, at_c, halt, out = range(1, 11)
    half = {"00": "0", "11": "1", "01": "!", "10": '"'}
    # Slot 0 is input n-1, the most significant; input 0 picks within a half.
    full = read_at(truth_table, list(range(n - 1, -1, -1)), n)
    halves = [half[full[at : at + 2]] for at in range(0, 1 << n, 2)]
    halves += ["0"] * (-len(halves) % 3)
    blocks = [tuple(halves[at : at + 3]) for at in range(0, len(halves), 3)]
    kinds = Counter(blocks).most_common()
    symbol = dict(zip((kind for kind, _ in kinds), symbols(), strict=False))
    parts: list[str | InputSlot] = []

    def add(number: int, contents: list[str | InputSlot], rules: list[str]) -> None:
        parts.extend(["\n\n"] if parts else [])
        parts.extend(define(number, contents, rules))

    def push(*pairs: tuple[str, int]) -> str:
        return "".join(f"push `{name}` on {number}; " for name, number in pairs)

    reads = [f"`0`: pop {at_a}", f"`1`: pop {at_b}"]
    add(first, ["h", INPUT, "n"], ["`h`: halt", *reads, f"`n`: pop {main}"])
    contents: list[str | InputSlot] = ["h", "s", "e", INPUT]
    for _ in range(n - 2):
        contents += ["s", INPUT]
    rules = [
        "`h`: halt",
        *reads,
        f"`t`: {push(('u', count))}pop {main}",
        f"`s`: pop {count}",
        f"`e`: {push(('e', gate), ('v', count))}pop {main}",
        f"`a`: pop {at_a}",
        f"`b`: pop {at_b}",
        f"`d`: pop {at_c}",
    ]
    add(main, contents, rules)
    rules = [
        f"`g`: {push(('g', count))}pop {main}",
        f"`u`: {push(('t', main), ('v', count))}pop {gate}",
        f"`v`: {push(('t', main))}pop {gate}",
    ]
    add(count, ["g"], rules)
    zeros = (("0", at_a), ("0", at_b), ("0", at_c))
    rules = [
        f"`c`: {push(('c', gate))}pop {count}",
        f"`e`: {push(('f', gate), ('a', main), *zeros)}pop {store}",
        f"`f`: {push(('x', gate), ('b', main))}pop {count}",
        f"`x`: {push(('e', gate), ('d', main))}pop {count}",
    ]
    add(gate, ["c"], rules)
    rules = ["`h`: halt"]
    for kind, name in symbol.items():
        laid = (
            (bit, at)
            for bit, at in zip(kind, (at_a, at_b, at_c), strict=True)
            if bit != "0"
        )
        rules.append(f"`{name}`: {push(*laid)}pop {count}")
    add(store, ["h", *(symbol[kind] for kind in reversed(blocks))], rules)
    ends = [f"`{bit}`: {push((bit, out))}pop {halt}" for bit in "01"]
    ends += [
        f"`!`: {push(('0', at_a), ('1', at_b))}pop {first}",
        f'`"`: {push(("1", at_a), ("0", at_b))}pop {first}',
    ]
    add(at_a, ["y"], [f"`y`: {push(('y', at_a))}pop {main}", *ends])
    add(at_b, ["y"], [f"`y`: {push(('y', at_b), ('v', count))}pop {main}", *ends])
    add(at_c, ["h"], ["`h`: halt", *ends])
    add(halt, ["h"], ["`h`: halt"])
    add(out, ["0"], ["`0`: halt", "`1`: halt"])
    return layout_fragments(tuple(parts))
