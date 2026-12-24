"""StackFlow template: a decision diagram whose input stack picks the branch.

Stack 1 holds the root over a halting tail.  A node's rule pushes its 0
child on stack 1 and its 1 child on stack 2, then pops the stack holding its
input, whose symbol `0` pops 1 and `1` pops 2: the popped child runs next.
Inputs sit on their stacks tail first, so the highest input is read first.
A leaf pushes its bit onto the output stack, which no rule pops, so the bit
is printed; it then pops a stack whose head halts.

The diagram is reduced over the inputs the table reads: equal subtables
share a symbol on each stack, and a constant subtable is a leaf at any depth.  An
ignored input is never read: those below every read input sit under stack
2's tail-side garbage, those above them on the output stack, and those
between two read ones under the next read input's stack.  A leaf halts by
popping an added stack holding only a halt symbol.

From six read inputs, where shorter, the table is the contents of one stack,
popped down to the row by a Horner counter (``stored.py``).  A table
symmetric in its read inputs pops one answer a set input instead
(:func:`.stored.summed_table`): majority at n=12 4,129 -> 509 chars.

Where the leading inputs leave only two tables, a diagram over them finds
which; its leaf pushes that bit on a stack of its own, which a second diagram
over the later inputs reads last (:func:`_halves`): n=12 random xor halves
4,565 chars against 5,122.

A table few states answer also races a walk (:func:`_walk`): all inputs on
one stack, one rule a state on stack 1 and on stack 2, whatever n: n=12 two
adjacent ones 758 chars against 2,379.  Two numbers may take a stack each,
popped in turn (:func:`_stepped`; a shared bit 4,354 -> 1,063).

``balance=True`` races that list of 45-char rules against a grid: the diagram
stops at subtables of C entries, whose one rule pushes an entry on each of C
column stacks, and a tree over the remaining inputs pops one column.

Size:
    One rule per node per continuation stack it is pushed onto, about 45
    chars each, and one stack definition per read input; raced from
    n=6 against 4 chars per 2, 4 or 8 rows and a rule a kind.
    n=4 parity: 445 chars; n=10 random 1847: 3,407 chars.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.stackflow._text import (
    INPUT,
    POOL,
    collapse,
    define,
    input_runs,
    symbols,
)
from esolangs.languages.stackflow.stored import stored_table, summed_table


def _diagram(table: str) -> tuple[list[str], dict[str, tuple[str, str]]]:
    """Nodes top-down and their children.

    Splits on the table's last bit, the highest input, first.
    """
    order: list[str] = []
    kids: dict[str, tuple[str, str]] = {}
    frontier = [table] if len(table) > 1 else []
    while frontier:
        nxt = []
        for sub in frontier:
            if sub in kids:
                continue
            kids[sub] = lo, hi = collapse(sub[0::2]), collapse(sub[1::2])
            order.append(sub)
            nxt += [child for child in (lo, hi) if len(child) > 1]
        frontier = nxt
    return order, kids


def _stack_names(
    root: str,
    order: list[str],
    children: dict[str, tuple[str, str]],
    on: dict[str, set[int]],
) -> dict[int, dict[str, str]]:
    """Assign the shortest spellings to the most frequent symbols on each stack."""
    leaves = {bit: bit for bit in "01"}
    if len(order) <= len(POOL):
        shared = dict(zip(order, POOL, strict=False)) | leaves
        return {1: shared, 2: shared}
    # Each target stack resolves its own symbols. [ablations.stack_local_names_20261203]
    counts = {s: {node: 1 for node in order if s in on[node]} for s in (1, 2)}
    counts[1][root] += 1  # Initial contents on stack 1.
    for node, pair in children.items():
        for stack, child in enumerate(pair, 1):
            if child in counts[stack]:
                counts[stack][child] += len(on[node])
    return {
        stack: dict(
            zip(
                sorted(uses, key=uses.__getitem__, reverse=True),
                symbols(),
                strict=False,
            )
        )
        | leaves
        for stack, uses in counts.items()
    }


def _layout(truth_table: str) -> TemplateLayout:
    _validate_truth_table(truth_table)
    n = len(truth_table).bit_length() - 1
    used = essential_inputs(truth_table, n)
    table = collapse(read_at(truth_table, used, n) if used else truth_table[:1])
    runs = input_runs(used)
    stack_of = {i: 3 + k for k, run in enumerate(runs) for i in run}
    order, kids = _diagram(table)
    out = 4 + len(runs) if runs else 2
    # A constant leaf is the root: stack 1's halting tail is under it.
    halt = 3 + len(runs) if runs else 1

    on: dict[str, set[int]] = {table: {1}}
    for sub in order:
        for stack, child in zip((1, 2), kids[sub], strict=True):
            on.setdefault(child, set()).add(stack)
    names = _stack_names(table, order, kids, on)

    rules: dict[int, list[str]] = {1: ["`h`: halt"], 2: ["`h`: halt"]}
    for bit in "01":
        for stack in sorted(on.get(bit, ())):
            rules[stack].append(f"`{bit}`: push `{bit}` on {out}; pop {halt}")
    for sub in order:
        zero, one = kids[sub]
        lo, hi = names[1][zero], names[2][one]
        # A subtable over k inputs reads the k-th lowest read input.
        read = stack_of[used[len(sub).bit_length() - 2]]
        body = f"push `{lo}` on 1; push `{hi}` on 2; pop {read}"
        for stack in sorted(on[sub]):
            rules[stack].append(f"`{names[stack][sub]}`: {body}")

    low = used[0] if used else n
    if low and runs:  # stack 2's ignored inputs need rules, never run
        defined = {rule[1] for rule in rules[2]}
        rules[2] += [f"`{bit}`: halt" for bit in "01" if bit not in defined]
    parts = define(1, ["h", names[1][table]], rules[1])
    if runs:
        parts += ["\n\n", *define(2, ["h", *[INPUT] * low], rules[2])]
        for k, run in enumerate(runs):
            reads = ["`h`: halt", "`0`: pop 1", "`1`: pop 2"]
            parts += ["\n\n", *define(3 + k, ["h", *[INPUT] * len(run)], reads)]
        parts += ["\n\n", *define(halt, ["h"], ["`h`: halt"])]
    rest = n - (used[-1] + 1 if used else 0)
    tail: list[str | InputSlot] = [INPUT] * rest or ["0"]
    parts += ["\n\n", *define(out, tail, ["`0`: halt", "`1`: halt"])]
    return layout_fragments(tuple(parts))


def _halves(n: int, used: list[int], bits: str, joined: str, m: int) -> TemplateLayout:
    """Draw the diagram of ``bits`` over ``used[:m]``, then ``joined``'s.

    ``joined`` takes the bit as its highest input, so its diagram reads it
    last and its nodes are one table's, not that table's and its negation's.
    """
    runs = input_runs(used)
    stack_of = {i: 3 + k for k, run in enumerate(runs) for i in run}
    state, halt, out = (3 + len(runs) + k for k in range(3))

    # Node keys carry their diagram's letter; ``a0`` and ``a1`` are the first
    # one's leaves, which push the bit and pop ``halt``, where the second root
    # waits over the halt symbol: a rule may name a stack once, so a leaf
    # cannot push that root on 1 and pop it.
    order: list[str] = []
    kids: dict[str, tuple[str, str]] = {}
    read: dict[str, int] = {}
    roots = []
    for tag, table, leaf in (("a", bits, "a"), ("b", joined, "")):
        inner, below = _diagram(collapse(table))
        for sub in inner:
            node = tag + sub
            lo, hi = below[sub]
            kids[node] = (
                (leaf if len(lo) == 1 else tag) + lo,
                (leaf if len(hi) == 1 else tag) + hi,
            )
            order.append(node)
            k = len(sub).bit_length() - 2
            if tag == "a":
                read[node] = stack_of[used[k]]
            else:
                read[node] = stack_of[used[m + k - 1]] if k else state
        roots.append(tag + collapse(table))
    first, second = roots
    leaves = ["a0", "a1"]
    order[order.index(second) : order.index(second)] = leaves

    on: dict[str, set[int]] = {first: {1}, second: set()}
    for node in order:
        if node in kids:
            for stack, child in zip((1, 2), kids[node], strict=True):
                on.setdefault(child, set()).add(stack)
    names = _stack_names(first, order, {**kids, "a0": ("", ""), "a1": ("", "")}, on)

    rules: dict[int, list[str]] = {1: ["`h`: halt"], 2: ["`h`: halt"]}
    for bit in "01":
        for stack in sorted(on.get(bit, ())):
            rules[stack].append(f"`{bit}`: push `{bit}` on {out}; pop {halt}")
    for node in order:
        if node in kids:
            zero, one = kids[node]
            lo = names[1].get(zero, zero)
            hi = names[2].get(one, one)
            body = f"push `{lo}` on 1; push `{hi}` on 2; pop {read[node]}"
        else:
            body = f"push `{node[1]}` on {state}; pop {halt}"
        if node == second:
            root = f"`r`: {body}"
        for stack in sorted(on[node]):
            rules[stack].append(f"`{names[stack][node]}`: {body}")

    low = used[0]
    if low:  # stack 2's ignored inputs need rules, never run
        defined = {rule[1] for rule in rules[2]}
        rules[2] += [f"`{bit}`: halt" for bit in "01" if bit not in defined]
    reads = ["`h`: halt", "`0`: pop 1", "`1`: pop 2"]
    parts = define(1, ["h", names[1][first]], rules[1])
    parts += ["\n\n", *define(2, ["h", *[INPUT] * low], rules[2])]
    for k, run in enumerate(runs):
        parts += ["\n\n", *define(3 + k, ["h", *[INPUT] * len(run)], reads)]
    parts += ["\n\n", *define(state, ["h"], reads)]
    parts += ["\n\n", *define(halt, ["h", "r"], ["`h`: halt", root])]
    tail: list[str | InputSlot] = [INPUT] * (n - used[-1] - 1) or ["0"]
    parts += ["\n\n", *define(out, tail, ["`0`: halt", "`1`: halt"])]
    return layout_fragments(tuple(parts))


def _in_turn(found: Machine, n: int) -> tuple[Machine, list[int]]:
    """Return ``found`` with a state for each number it reads next, and that number.

    The two numbers' ``n`` inputs come in turn, the first's at the start.  States
    are numbered by the pass that first starts in them.
    """
    code = {(found.start, 0): 0}
    made: list[dict[int, int]] = [{}, {}]
    now = {found.start}
    for done in range(n):
        after = set()
        for half, going in zip(found.moves, made, strict=True):
            for state in sorted(now):
                if (to := half[state]) is not None:
                    after.add(to)
                    place = code.setdefault((to, (done + 1) % 2), len(code))
                    going[code[state, done % 2]] = place
        now = after
    zero, one = (tuple(map(going.get, range(len(code)))) for going in made)
    answers = tuple(found.answers[state] for state, _ in code)
    return Machine((zero, one), answers, 0), [number for _, number in code]


def _walk(found: Machine, n: int, reads: list[int] | None = None) -> TemplateLayout:
    """Draw ``found``: a state's rule names both moves and pops the next input.

    Stack 3 holds every input, so bit ``b`` pops stack ``1 + b``, where that
    move waits.  Each rule pushes its state's answer on stack 4, which the
    halting ``h`` under the inputs pops: the last state's.

    With ``reads``, the second half of the inputs is on stack 7, and a state pops
    the number it names.
    """
    moves = found.moves
    states = dict(zip(range(len(moves[0])), symbols(), strict=False))
    on = [{found.start, *filter(lambda to: to is not None, moves[0])}]
    on.append({to for to in moves[1] if to is not None})
    parts: list[str | InputSlot] = []
    for stack, held in enumerate(on, 1):
        rules = ["`h`: halt"]
        for state in sorted(t for t in held if t is not None):
            body = "".join(
                f"push `{states[to]}` on {bit + 1}; "
                for bit in (0, 1)
                if (to := moves[bit][state]) is not None
            )
            if (answer := found.answers[state]) is not None:
                body += f"push `{int(answer)}` on 4; "
            rules.append(
                f"`{states[state]}`: {body}pop {7 if reads and reads[state] else 3}"
            )
        first = ["h", states[found.start]] if stack == 1 else ["h"]
        parts += [*define(stack, list(first), rules), "\n\n"]
    pops = ["`h`: push `h` on 3; pop 4", "`0`: pop 1", "`1`: pop 2"]
    first_half = (n + 1) // 2 if reads else n
    parts += [*define(3, ["h", *[INPUT] * first_half], pops), "\n\n"]
    emit = ["`h`: halt", "`0`: push `0` on 5; pop 6", "`1`: push `1` on 5; pop 6"]
    parts += [*define(4, ["h"], emit), "\n\n"]
    parts += [*define(5, ["0"], ["`0`: halt", "`1`: halt"]), "\n\n"]
    parts += define(6, ["h"], ["`h`: halt"])
    if reads:
        pops[0] = "`h`: push `h` on 7; pop 4"
        parts += ["\n\n", *define(7, ["h", *[INPUT] * (n - first_half)], pops)]
    return layout_fragments(tuple(parts))


def _stepped(table: str, n: int) -> TemplateLayout | None:
    """Walk two numbers' bits in step, each number's from its last."""
    half = (n + 1) // 2
    order = [i for at in range(half) for i in (half - 1 - at, n - 1 - at)][:n]
    if n < 3 or (found := machine(read_at(table, order, n))) is None:
        return None
    turns, reads = _in_turn(found, n)
    return _walk(turns, n, reads)


def stackflow_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    default = _layout(request.table)
    n = len(request.table).bit_length() - 1
    used = essential_inputs(request.table, n)
    candidates = [default]
    summed = signed_sums(WeightedLookup(*input_weights(request.table, n)))
    candidates += [summed_table(lookup, used) for lookup in summed]
    candidates += [
        _halves(n, used, bits, joined, m)
        for m, bits, joined in split_tables(read_at(request.table, used, n), len(used))
    ]
    # Execution takes the last input first, and so does the machine.
    if found := machine(read_at(request.table, list(range(n - 1, -1, -1)), n)):
        candidates.append(_walk(found, n))
    if (stepped := _stepped(request.table, n)) is not None:
        candidates.append(stepped)
    if len(used) >= 6:
        candidates += (stored_table(request.table, n, used, low) for low in (1, 2, 3))
    return min(candidates, key=lambda layout: len(layout.source))


def _columns(truth_table: str) -> TemplateLayout | None:
    """Lay the table out on column stacks, or None below four read inputs.

    R subtables of C entries take about 2R + 12C lines, least at C = sqrt(T/6).
    """
    n = len(truth_table).bit_length() - 1
    used = essential_inputs(truth_table, n)
    if len(used) < 4:
        return None
    low = (len(used) - 2) // 2
    width = 1 << low
    runs = input_runs(used)
    stack_of = {i: 3 + k for k, run in enumerate(runs) for i in run}
    halt = 3 + len(runs)
    first = halt + 1
    out = first + width
    answer = f"on {out}; pop {halt}"

    # A column tree's node is its (stride, offset); a subtable is its string.
    table = read_at(truth_table, used, n)
    order, kids = _diagram(table)
    top = [sub for sub in order if len(sub) >= width]
    nodes = [(1 << k, at) for k in range(1, low + 1) for at in range(1 << k)]
    name: dict[object, str] = {"0": "0", "1": "1"}
    name.update(zip([*top, *nodes], symbols(), strict=False))

    def branch(zero: object, one: object, level: int) -> str:
        read = stack_of[used[level]]
        return f"push `{name[zero]}` on 1; push `{name[one]}` on 2; pop {read}"

    rules: dict[int, list[str]] = {s: ["`h`: halt"] for s in (1, 2)}
    on: dict[str, set[int]] = {table: {1}}
    for sub in top:
        if len(sub) > width:
            for stack, child in enumerate(kids[sub], 1):
                on.setdefault(child, set()).add(stack)
    for bit in "01":
        # Stack 2's ignored inputs need rules even where no leaf lands on it.
        for stack in sorted(on.get(bit, set()) | ({2} if used[0] else set())):
            rules[stack].append(f"`{bit}`: push `{bit}` {answer}")
    for sub in top:
        if len(sub) > width:
            body = branch(*kids[sub], len(sub).bit_length() - 2)
        else:
            entries = "".join(f"push `{b}` on {first + c}; " for c, b in enumerate(sub))
            body = entries + branch((2, 0), (2, 1), low - 1)
        for stack in sorted(on[sub]):
            rules[stack].append(f"`{name[sub]}`: {body}")
    for stride, at in nodes:
        # The read that chose this node also chose its stack: 1 on a zero.
        body = (
            f"pop {first + at}"
            if stride == width
            else branch(
                (2 * stride, at),
                (2 * stride, at + stride),
                low - stride.bit_length(),
            )
        )
        rules[1 + (at >= stride // 2)].append(f"`{name[stride, at]}`: {body}")

    parts = define(1, ["h", name[table]], rules[1])
    parts += ["\n\n", *define(2, ["h", *[INPUT] * used[0]], rules[2])]
    for k, run in enumerate(runs):
        reads = ["`h`: halt", "`0`: pop 1", "`1`: pop 2"]
        parts += ["\n\n", *define(3 + k, ["h", *[INPUT] * len(run)], reads)]
    parts += ["\n\n", *define(halt, ["h"], ["`h`: halt"])]
    for column in range(first, out):
        # The tail `0` pushes itself back, so a column needs no halt rule.
        entry = [f"`0`: push `0` on {column}; push `0` {answer}"]
        parts += ["\n\n", *define(column, ["0"], [*entry, f"`1`: push `1` {answer}"])]
    tail: list[str | InputSlot] = [INPUT] * (n - used[-1] - 1) or ["0"]
    parts += ["\n\n", *define(out, tail, ["`0`: halt", "`1`: halt"])]
    return layout_fragments(tuple(parts))


def stackflow_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest of the emitted program, its diagram and its column grid."""
    default = request.template_source()
    grid = _columns(request.table)
    if grid is None:
        return default
    layouts = (default, _layout(request.table), grid)
    return min(layouts, key=lambda layout: balance_score(layout.source))
