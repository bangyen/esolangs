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

Size:
    One rule per node per continuation stack it is pushed onto, about 45
    chars each, and one stack definition per read input.
    n=4 parity: 1,207 chars; n=10 random 1847: 13,328 chars.
"""

from collections.abc import Iterator
from itertools import count, product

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
    for width in count(2):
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
    """One run per read input, with the ignored inputs just below it."""
    runs: list[list[int]] = []
    below: list[int] = []
    for i in range(used[0], used[-1] + 1) if used else ():
        if i in used:
            runs.append([*below, i])
            below = []
        else:
            below.append(i)
    return runs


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
            kids[sub] = lo, hi = _leaf(sub[0::2]), _leaf(sub[1::2])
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
    if len(order) <= len(_POOL):
        shared = dict(zip(order, _POOL, strict=False)) | leaves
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
                sorted(uses, key=uses.__getitem__, reverse=True), _names(), strict=False
            )
        )
        | leaves
        for stack, uses in counts.items()
    }


def _layout(truth_table: str) -> TemplateLayout:
    _validate_truth_table(truth_table)
    n = len(truth_table).bit_length() - 1
    used = essential_inputs(truth_table, n)
    table = _leaf(read_at(truth_table, used, n) if used else truth_table[:1])
    runs = _runs(used)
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
    parts = _stack(1, ["h", names[1][table]], rules[1])
    if runs:
        parts += ["\n\n", *_stack(2, ["h", *[_INPUT] * low], rules[2])]
        for k, run in enumerate(runs):
            reads = ["`h`: halt", "`0`: pop 1", "`1`: pop 2"]
            parts += ["\n\n", *_stack(3 + k, ["h", *[_INPUT] * len(run)], reads)]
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
