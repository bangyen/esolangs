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

Four others ship where shorter.  From four read inputs the table is the
contents of one stack, two rows a symbol or four, popped down to the row by a
Horner counter (``stored.py``); from twelve inputs also six, three halves of two
rows a symbol, whose position a three-state gate marks (:func:`.stored.six_rows`):
n=14 random 1847, 18,130 -> 15,598 chars (2026-12-27).  A weighted sum of the
inputs pops that many answers (:func:`.stored.summed_table`): majority at n=12,
509 chars (2026-12-26).  A table few states answer is walked (:func:`_walk`): all
inputs on one stack, one rule a state on stack 1 and on stack 2, whatever n: n=12
two adjacent ones, 758 chars (2026-12-26).

``balance=True`` races that list of 45-char rules against a grid: the diagram
stops at subtables of C entries, whose one rule pushes an entry on each of C
column stacks, and a tree over the remaining inputs pops one column.

Size:
    One rule per node per continuation stack it is pushed onto, about 45
    chars each, and one stack definition per read input; the stored table
    takes 4 chars per 4 rows and a rule a kind.
    n=4 parity: 445 chars; n=10 random 1847: 2,738 chars.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    input_weights,
    read_at,
    readings,
    signed_sums,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.stackflow._text import (
    INPUT,
    collapse,
    define,
    input_runs,
    symbols,
)
from esolangs.languages.stackflow.stored import six_rows, stored_table, summed_table

#: Inputs that pick a row within a symbol of the stored table.
_LOW = (1, 2)

#: Fewest inputs at which six rows a symbol is raced: its 64 rules first pay
#: at n=12 (prime, product_bit, sparse), and no table won at n=11 (2026-12-27).
_SIX = 12

#: A subtable and its :func:`_place`; a leaf is its bit, at 0.
type _Node = tuple[str, int]


def _place(_: int) -> int:
    """Where a subtable stands in the tree does not count: equal ones are one node."""
    return 0


def _diagram(table: str) -> tuple[_Node, list[_Node], dict[_Node, tuple[_Node, _Node]]]:
    """Return the root, the nodes top-down and their children.

    Splits on the table's last bit, the highest input, first.
    """

    def node(sub: str, at: int) -> _Node:
        sub = collapse(sub)
        return sub, _place(at) if len(sub) > 1 else 0

    order: list[_Node] = []
    kids: dict[_Node, tuple[_Node, _Node]] = {}
    root = node(table, 1)
    frontier = [(root, 1)]
    while frontier:
        below = []
        for sub, at in frontier:
            if len(sub[0]) == 1 or sub in kids:
                continue
            low, high = node(sub[0][0::2], 2 * at), node(sub[0][1::2], 2 * at + 1)
            kids[sub] = low, high
            order.append(sub)
            below += [(low, 2 * at), (high, 2 * at + 1)]
        frontier = below
    return root, order, kids


def _stack_names(
    root: _Node,
    order: list[_Node],
    children: dict[_Node, tuple[_Node, _Node]],
    on: dict[_Node, set[int]],
) -> dict[int, dict[_Node, str]]:
    """Assign the shortest spellings to the most frequent symbols on each stack."""
    # Each target stack resolves its own symbols. [ablations.stack_local_names_20261203]
    counts = {s: {node: 1 for node in order if s in on[node]} for s in (1, 2)}
    if root in counts[1]:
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
        | {(bit, 0): bit for bit in "01"}
        for stack, uses in counts.items()
    }


def _layout(truth_table: str, used: list[int]) -> TemplateLayout:
    _validate_truth_table(truth_table)
    n = len(truth_table).bit_length() - 1
    runs = input_runs(used)
    stack_of = {i: 3 + k for k, run in enumerate(runs) for i in run}
    root, order, kids = _diagram(read_at(truth_table, used, n))
    out = 4 + len(runs) if runs else 2
    # A constant leaf is the root: stack 1's halting tail is under it.
    halt = 3 + len(runs) if runs else 1

    on: dict[_Node, set[int]] = {root: {1}}
    for node in order:
        for stack, child in zip((1, 2), kids[node], strict=True):
            on.setdefault(child, set()).add(stack)
    names = _stack_names(root, order, kids, on)

    rules: dict[int, list[str]] = {1: ["`h`: halt"], 2: ["`h`: halt"]}
    for bit in "01":
        for stack in sorted(on.get((bit, 0), ())):
            rules[stack].append(f"`{bit}`: push `{bit}` on {out}; pop {halt}")
    for node in order:
        zero, one = kids[node]
        lo, hi = names[1][zero], names[2][one]
        # A subtable over k inputs reads the k-th lowest read input.
        read = stack_of[used[len(node[0]).bit_length() - 2]]
        body = f"push `{lo}` on 1; push `{hi}` on 2; pop {read}"
        for stack in sorted(on[node]):
            rules[stack].append(f"`{names[stack][node]}`: {body}")

    low = used[0] if used else n
    if low and runs:  # stack 2's ignored inputs need rules, never run
        defined = {rule[1] for rule in rules[2]}
        rules[2] += [f"`{bit}`: halt" for bit in "01" if bit not in defined]
    parts = define(1, ["h", names[1][root]], rules[1])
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


def _walk(found: Machine, n: int) -> TemplateLayout:
    """Draw ``found``: a state's rule names both moves and pops the next input.

    Stack 3 holds every input, so bit ``b`` pops stack ``1 + b``, where that
    move waits.  Each rule pushes its state's answer on stack 4, which the
    halting ``h`` under the inputs pops: the last state's.
    """
    moves = found.moves
    states = dict(zip(range(len(moves[0])), symbols(), strict=False))
    on = [{found.start, *moves[0]}, {*moves[1]}]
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
            rules.append(f"`{states[state]}`: {body}pop 3")
        first = ["h", states[found.start]] if stack == 1 else ["h"]
        parts += [*define(stack, list(first), rules), "\n\n"]
    pops = ["`h`: push `h` on 3; pop 4", "`0`: pop 1", "`1`: pop 2"]
    parts += [*define(3, ["h", *[INPUT] * n], pops), "\n\n"]
    emit = ["`h`: halt", "`0`: push `0` on 5; pop 6", "`1`: push `1` on 5; pop 6"]
    parts += [*define(4, ["h"], emit), "\n\n"]
    parts += [*define(5, ["0"], ["`0`: halt", "`1`: halt"]), "\n\n"]
    parts += define(6, ["h"], ["`h`: halt"])
    return layout_fragments(tuple(parts))


def stackflow_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    n = len(request.table).bit_length() - 1
    candidates = []
    for used in readings(request.table, n):
        candidates.append(_layout(request.table, used))
        weighed = input_weights(request.table, n, essential=used)
        candidates += [summed_table(lookup, used) for lookup in signed_sums(weighed)]
        if len(used) >= 4:
            candidates += [stored_table(request.table, n, used, low) for low in _LOW]
    # Execution takes the last input first, and so does the machine.
    if found := machine(read_at(request.table, list(range(n - 1, -1, -1)), n)):
        candidates.append(_walk(found, n))
    # It reads every input, ignored ones too; last, so that a tie keeps the others.
    if n >= _SIX:
        candidates.append(six_rows(request.table, n))
    return min(candidates, key=lambda layout: len(layout.source))


def _columns(truth_table: str, used: list[int]) -> TemplateLayout | None:
    """Lay the table out on column stacks, or None below four read inputs.

    R subtables of C entries take about 2R + 12C lines, least at C = sqrt(T/6).
    """
    n = len(truth_table).bit_length() - 1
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
    root, order, kids = _diagram(read_at(truth_table, used, n))
    top = [node for node in order if len(node[0]) >= width]
    nodes = [(1 << k, at) for k in range(1, low + 1) for at in range(1 << k)]
    name: dict[object, str] = {("0", 0): "0", ("1", 0): "1"}
    name.update(zip([*top, *nodes], symbols(), strict=False))

    def branch(zero: object, one: object, level: int) -> str:
        read = stack_of[used[level]]
        return f"push `{name[zero]}` on 1; push `{name[one]}` on 2; pop {read}"

    rules: dict[int, list[str]] = {s: ["`h`: halt"] for s in (1, 2)}
    on: dict[_Node, set[int]] = {root: {1}}
    for node in top:
        if len(node[0]) > width:
            for stack, child in enumerate(kids[node], 1):
                on.setdefault(child, set()).add(stack)
    for bit in "01":
        # Stack 2's ignored inputs need rules even where no leaf lands on it.
        for stack in sorted(on.get((bit, 0), set()) | ({2} if used[0] else set())):
            rules[stack].append(f"`{bit}`: push `{bit}` {answer}")
    for node in top:
        sub = node[0]
        if len(sub) > width:
            body = branch(*kids[node], len(sub).bit_length() - 2)
        else:
            entries = "".join(f"push `{b}` on {first + c}; " for c, b in enumerate(sub))
            body = entries + branch((2, 0), (2, 1), low - 1)
        for stack in sorted(on[node]):
            rules[stack].append(f"`{name[node]}`: {body}")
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

    parts = define(1, ["h", name[root]], rules[1])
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
    layouts = [request.template_source()]
    for used in readings(request.table, len(request.table).bit_length() - 1):
        if (grid := _columns(request.table, used)) is not None:
            layouts += _layout(request.table, used), grid
    return min(layouts, key=lambda layout: balance_score(layout.source))
