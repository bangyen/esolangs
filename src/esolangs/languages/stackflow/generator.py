"""StackFlow template: a decision diagram whose input stack picks the branch.

Stack 1 holds the root over a halting tail.  A node's rule pushes its 0
child on stack 1 and its 1 child on stack 2, then pops the stack holding its
input, whose symbol `0` pops 1 and `1` pops 2: the popped child runs next.
Inputs sit on their stacks tail first, so the highest input is read first.
A leaf pushes its bit onto the output stack, which no rule pops, so the bit
is printed; it then pops a stack whose head halts.

The diagram is reduced over the inputs the table reads: equal subtables
share one symbol, and a constant subtable is a leaf at any depth.  An
ignored input is never read: those below every read input sit under stack
2's tail-side garbage, those above them on the output stack, and those
between two read ones under the next input stack's run.  A leaf halts by
popping the lowest input stack, emptied to its halting tail, unless some
leaf can run earlier; then a stack holding only a halt symbol is added.

Size:
    One rule per node per continuation stack it is pushed onto, about 45
    chars each, and one stack definition per run of read inputs.
    n=4 parity: 885 chars; n=10 random 1847: 12,636 chars.
"""

from collections.abc import Iterator
from itertools import product

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.stackflow.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: Printable names other than the leaves `0`/`1`, the halt symbol `h` and
#: the template's slot character; backquotes and backslashes cannot appear
#: in a symbol.
_POOL = [c for c in map(chr, range(33, 127)) if c not in f"`\\01h{TEMPLATE_CHAR}"]


def _names() -> Iterator[str]:
    yield from _POOL
    for width in range(2, 64):
        for chars in product(_POOL, repeat=width):
            yield "".join(chars)


def _stack(
    number: int, contents: list[str | InputSlot], rules: list[str]
) -> list[str | InputSlot]:
    head = f"Stack {number}"
    parts: list[str | InputSlot] = [f"{head}\n{'-' * len(head)}\n\nInitial contents:"]
    for item in contents:
        parts += [" `", item, "`"] if isinstance(item, InputSlot) else [f" `{item}`"]
    return [*parts, "\n\nRules:\n\n" + "\n".join(f"* {rule}" for rule in rules)]


def _leaf(sub: str) -> str:
    """A constant subtable as its one bit, its leaf's name."""
    return sub[0] if sub.count(sub[0]) == len(sub) else sub


def stackflow(truth_table: str) -> str:
    """Return a template that prints ``truth_table[row]`` and a newline."""
    return _layout(truth_table).source


def _runs(used: list[int]) -> list[list[int]]:
    """Runs of read inputs, each with the ignored inputs just below it."""
    runs: list[list[int]] = []
    below: list[int] = []
    for i in range(used[0], used[-1] + 1) if used else ():
        if i not in used:
            below.append(i)
        elif below or not runs:
            runs.append([*below, i])
            below = []
        else:
            runs[-1].append(i)
    return runs


def _diagram(table: str) -> tuple[list[str], dict[str, tuple[str, str]], bool]:
    """Nodes top-down, their children, and whether a leaf runs early.

    Splits on the table's last bit, the highest input, first.
    """
    order: list[str] = []
    kids: dict[str, tuple[str, str]] = {}
    early = False
    frontier = [table] if len(table) > 1 else []
    while frontier:
        nxt = []
        for sub in frontier:
            if sub in kids:
                continue
            kids[sub] = lo, hi = _leaf(sub[0::2]), _leaf(sub[1::2])
            order.append(sub)
            for child in (lo, hi):
                if len(child) > 1:
                    nxt.append(child)
                else:
                    early |= len(sub) > 2
        frontier = nxt
    return order, kids, early


def _layout(truth_table: str) -> TemplateLayout:
    _validate_truth_table(truth_table)
    n = len(truth_table).bit_length() - 1
    used = essential_inputs(truth_table, n)
    table = _leaf(read_at(truth_table, used, n) if used else truth_table[:1])
    runs = _runs(used)
    stack_of = {i: 3 + k for k, run in enumerate(runs) for i in run}
    order, kids, early = _diagram(table)
    out = 3 + len(runs) + early if runs else 2
    # A constant leaf is the root: stack 1's halting tail is under it.
    halt = 3 + len(runs) if early else 3 if runs else 1

    on: dict[str, set[int]] = {table: {1}}
    refs = dict.fromkeys(order, 0)
    for sub in order:
        for stack, child in zip((1, 2), kids[sub], strict=True):
            on.setdefault(child, set()).add(stack)
            refs[child] = refs.get(child, 0) + 1
    ranked = sorted(order, key=lambda s: -(refs[s] + len(on[s])))
    name = dict(zip(ranked, _names(), strict=False)) | {bit: bit for bit in "01"}

    rules: dict[int, list[str]] = {1: ["`h`: halt"], 2: ["`h`: halt"]}
    for bit in "01":
        for stack in sorted(on.get(bit, ())):
            rules[stack].append(f"`{bit}`: push `{bit}` on {out}; pop {halt}")
    for sub in order:
        lo, hi = (name[child] for child in kids[sub])
        # A subtable over k inputs reads the k-th lowest read input.
        read = stack_of[used[len(sub).bit_length() - 2]]
        rule = f"`{name[sub]}`: push `{lo}` on 1; push `{hi}` on 2; pop {read}"
        for stack in sorted(on[sub]):
            rules[stack].append(rule)

    low = used[0] if used else n
    if low and runs:  # stack 2's ignored inputs need rules, never run
        defined = {rule[1] for rule in rules[2]}
        rules[2] += [f"`{bit}`: halt" for bit in "01" if bit not in defined]
    parts = _stack(1, ["h", name[table]], rules[1])
    if runs:
        parts += ["\n\n", *_stack(2, ["h", *[_INPUT] * low], rules[2])]
        for k, run in enumerate(runs):
            reads = ["`h`: halt", "`0`: pop 1", "`1`: pop 2"]
            parts += ["\n\n", *_stack(3 + k, ["h", *[_INPUT] * len(run)], reads)]
        if early:
            parts += ["\n\n", *_stack(halt, ["h"], ["`h`: halt"])]
    rest = n - (used[-1] + 1 if used else 0)
    tail: list[str | InputSlot] = [_INPUT] * rest or ["0"]
    parts += ["\n\n", *_stack(out, tail, ["`0`: halt", "`1`: halt"])]
    return layout_fragments(tuple(parts))


def stackflow_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def stackflow_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The one layout: every line of a stack definition is fixed syntax."""
    return request.template_source()
