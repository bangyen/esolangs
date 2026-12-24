"""IEBEL Boolean generator: shared decision chains, register and word banks.

Two setup lines store 49 in register 1 and 48 in register 3.  Each
distinct subtable is one block, emitted once: it reads the next input into
register 2 (``2 2 -3``), then one jump line sends one child elsewhere and the
block falls into the other: ``2 1 Z`` jumps on ``'0'``, ``2 3 O`` on ``'1'``.
``1 3 c`` compares 49 with 48, so it is an unconditional jump.  A leaf prints
register 1 or 3 (``1 3 -2`` / ``3 1 -2``) and halts (``0 0 -1``).

From six inputs a line may instead load eight rows as one byte.  The row's
bank of 2 to 16 registers is loaded, one is copied out by counting it down,
and halving it once per step of the last three inputs leaves the answer as
its low bit, in some 6,200 more commands at most.

A table whose inputs interchange, in classes, instead sums them by weight in
register 9 and decrements down to the answer (:func:`_counted`): majority at
n=12 738 -> 340 chars.

Where the leading inputs leave only two tables, a chain finds which and a word
lookup reads that bit first (:func:`_split`).

Where few states read the inputs one at a time, a block of lines a state
walks them (:func:`_walked`): n=12 two adjacent ones 430 -> 150 chars.
Where few nodes test the inputs in another order, all are read first
(:func:`_held`): n=12 a < b 925 -> 291 chars.

Size:
    O(T) characters for shared chains or banks; n=4 parity: 119 chars.
    n=10 random 1847: 1,785 chars.
    Constants: 8n+6 chars through n=7, 7n+13 thereafter; n+1/n+2 commands.

Decisions:
    Jumps name line numbers, so a plain tree's jump fields cost T log T
    characters; sharing equal subtables (the reduced diagram) keeps parity
    and repeated tables to one block per level.  Each level greedily lets
    every block fall into one still-unclaimed child, either polarity,
    one-child blocks first: a path cover that drops most ``1 3 c`` lines.
    A node whose 0-child is constant 0 and 1-child constant 1 may instead
    read the rest into register 0 and print register 2, its own read
    (raced: parity's negated leaves still need the printers); n=8 x1 146
    -> 76 chars.
"""

from collections import Counter
from collections.abc import Sequence
from itertools import count

from esolangs.generation.decision import decision_layers
from esolangs.generation.helpers import SubtreeDiagram, _validate_truth_table
from esolangs.generation.machine import machine, ranked
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.iebel._banks import bank_layout, bank_lookup, suffix_bits
from esolangs.languages.iebel._registers import (
    WORD,
    first_read,
    register_lookup,
    scratch_end,
)
from esolangs.runtime._program import Program

#: Register 1 holds '1' (49), register 3 holds '0' (48).
_SETUP = ["1 49 0", "3 48 0"]
_GOTO = "1 3 {}"
#: The drain chain's subtable id; register 4 stays 0, so ``2 4 -2`` prints.
_DRAIN = -1

type _Node = tuple[int, int]  # (level, subtable id)


def iebel(truth_table: str) -> str:
    """Build an IEBEL program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if truth_table == truth_table[0] * len(truth_table):
        value = 48 + int(truth_table[0])
        if n <= 7:
            # The read also initializes r0; later equal loads restore that same literal.
            return "\n".join([*[f"0 {value} -3"] * n, "0 1 -2"])
        return "\n".join([*["0 0 -3"] * n, f"1 {value} 0", "1 2 -2"])
    routes = [
        min(
            _chains(truth_table, n, drain=False),
            _chains(truth_table, n, drain=True),
            key=len,
        )
    ]
    # Even the shortest bank needs six characters per word with its separator.
    inputs = essential_inputs(truth_table, n)
    if len(inputs) >= 6 and len(routes[0]) >= 6 * ((1 << len(inputs)) // WORD):
        routes.append(register_lookup(read_at(truth_table, inputs, n), n, inputs))
    if n >= 7 and len(routes[0]) >= 6 * (len(truth_table) >> suffix_bits(n)):
        routes.append(bank_lookup(truth_table, bank_layout(n, suffix_bits(n))))
    routes += _split(truth_table, n)
    summed = signed_sums(WeightedLookup(*input_weights(truth_table, n)))
    routes += [_counted(lookup) for lookup in summed if len(lookup.outputs) <= 256]
    best = min(routes, key=len)
    if walked := _walked(truth_table, n):
        best = min(best, walked, key=len)
    for order in named_orders(inputs):
        diagram = SubtreeDiagram(read_at(truth_table, order, n))
        # A node takes six characters and a newline.
        if 7 * len(diagram.halves) < len(best):
            best = min(best, _held(diagram, order, n), key=len)
    return best


def _held(diagram: SubtreeDiagram, order: Sequence[int], n: int) -> str:
    """Read every input into its own register, then branch on them in ``order``.

    So two numbers' bits are tested in step: a & b = 0 at n=12 2,881 -> 214
    chars.  A node jumps on one bit, on the other falls into a node not yet
    written, and spends its register, which no later node tests.
    """

    def below(key: int) -> int:
        while key > 1 and len({*diagram.halves[key]}) == 1:
            key = diagram.halves[key][0]
        return key

    lines: list[str] = []
    jumps: list[tuple[int, int, int, int]] = []  # line, input or -1, register, node
    at: dict[int, int] = {}
    todo = [below(diagram.root)]
    while todo:
        key = todo.pop()
        while key not in at:
            at[key] = len(lines)
            if key < 2:
                lines += ["1 3 -2" if key else "3 1 -2", "0 0 -1"]
                break
            zero, one = map(below, diagram.halves[key])
            place = order[diagram.level[key]]
            fresh = [child for child in (one, zero) if child not in at]
            if not fresh:
                jumps += [(len(lines), place, 1, zero), (len(lines) + 1, -1, 3, one)]
                lines += ["", ""]
                break
            near = max(fresh, key=lambda child: child > 1)
            far, other = (zero, 1) if near == one else (one, 3)
            jumps.append((len(lines), place, other, far))
            lines.append("")
            todo.append(far)
            key = near
    # The inputs tested most take the shortest registers, clear of 1 and 3.
    uses = Counter(place for _, place, _, _ in jumps if place >= 0)
    free = (register for register in count() if register not in (1, 3))
    register = {place: next(free) for place, _ in uses.most_common()}
    # An ignored input goes where a later one will, or to a register of its own.
    spare = next(free)
    reads = []
    for place in reversed(range(n)):
        spare = register.get(place, spare)
        reads.append(f"{spare} {spare} -3")
    head = [*_SETUP, *reversed(reads)]
    for line, place, value, node in jumps:
        test = 1 if place < 0 else register[place]
        lines[line] = f"{test} {value} {at[node] + len(head)}"
    if lines[-1] == "0 0 -1":
        lines.pop()
    return "\n".join(head + lines)


def _walked(truth_table: str, n: int) -> str | None:
    """Run a state machine over the inputs, a block of lines a state, or None.

    The state is the block that runs, so only the count of inputs left is
    held: in register ``count``, down to register 4's value.  A block leaves
    for its answer at that value and else reads, counts and jumps on the
    bit, falling into a next state where it can.  Leading ignored inputs are
    read first.  Two adjacent ones at n=12: 430 -> 150 chars.
    """
    used = essential_inputs(truth_table, n)
    skip = used[0]
    left = n - skip
    found = machine(read_at(truth_table, list(range(skip, n)), n), states=64)
    if found is None:
        return None
    moves, answers, start = ranked(found, lambda state: state)
    # From five inputs the count's own register serves, ending at 0.
    count, floor = (left, 0) if left >= 5 else (left + 4, 4)
    lines: list[str] = [*["0 0 -3"] * skip, *_SETUP, f"{count} {count} 0"]
    if floor:
        lines.append("4 4 0")
    order: list[int] = []
    todo = [start]
    while todo:
        state: int | None = todo.pop()
        while state is not None and state not in order:
            order.append(state)
            zero, one = moves[0][state], moves[1][state]
            todo += [zero, one]
            state = one if one not in order else zero if zero not in order else None
    jumps: list[tuple[int, int]] = []  # line, state (-1 and -2: the leaves)
    at: dict[int, int] = {}

    def jump(test: str, to: int) -> None:
        jumps.append((len(lines), to))
        lines.append(test)

    for i, state in enumerate(order):
        at[state] = len(lines)
        zero, one = moves[0][state], moves[1][state]
        after = order[i + 1] if i + 1 < len(order) else None
        lines.append(f"{count} 4 {len(lines) + 2}")
        jump("1 3", -1 - answers[state])
        lines += ["2 2 -3", f"1 {count} -4"]
        if zero == one:
            if zero != after:
                jump("1 3", zero)
        elif after == zero:
            jump("2 3", one)
        else:
            jump("2 1", zero)
            if one != after:
                jump("1 3", one)
    for bit in sorted({*answers}):
        at[-1 - bit] = len(lines)
        lines += ["1 3 -2" if bit else "3 1 -2", "0 0 -1"]
    for line, to in jumps:
        lines[line] += f" {at[to]}"
    return "\n".join(lines[:-1])


def _counted(lookup: SignedSum) -> str:
    """Sum the set inputs' weights in register 9, then scan down to the answer.

    None unless inputs interchange.  Each set input steps its class's
    register, 9 or one from 6; a loop then moves each of those into register
    9, its weight a unit.  Register 5 is only compared, so a load is lost.
    The scan decrements once a sum below the last change of answer:
    ``0 9 -4`` where the sum answers unlike the last run, which loads 9 into
    register 0 when register 9 is 0, and ``5 9 -4`` elsewhere.  Register 9
    then wraps, back at 0 after 256 lines, so up to 256 sums register 0 is
    nonzero just where the answer is not the last run's: loading 9 twice
    changes nothing.  Two classes of six at n=12: 1,114 -> 655 chars.
    """
    weights, _, answers = lookup
    sizes = sorted(set(map(abs, weights)) - {0, 1})
    names = (at for at in count(6) if at != 9)
    register = {1: 9, **dict(zip(sizes, names, strict=False))}
    lines = list(_SETUP)
    for weight in weights:
        lines.append("2 2 -3")
        if weight:
            counts = 1 if weight > 0 else 3
            lines.append(f"2 {counts} {len(lines) + 2}")
            lines.append(f"5 {register[abs(weight)]} -5")
    for i, size in reversed([*enumerate(sizes)]):
        left, steps = size, []
        for part in [*reversed(sizes[:i]), 1]:
            steps += [f"5 {register[part]} -5"] * (left // part)
            left %= part
        # Enter at the test, which leaves once the class's register is 0.
        lines.append(_GOTO.format(len(lines) + len(steps) + 2))
        body = len(lines)
        lines += [*steps, f"5 {register[size]} -4", f"{register[size]} 4 {body}"]
    last = answers[-1]
    scan = len(answers.rstrip(last))
    lines += ["0 9 -4" if bit != last else "5 9 -4" for bit in answers[:scan]]
    ahead, behind = ("1 3 -2", "3 1 -2") if last == "1" else ("3 1 -2", "1 3 -2")
    lines += [f"0 4 {len(lines) + 3}", ahead, "0 0 -1", behind]
    return "\n".join(lines)


def _split(truth_table: str, n: int) -> list[str]:
    """Return the programs whose diagram hands its bit to a word lookup.

    The diagram works in registers the lookup never touches, and each leaf
    stores '0' or '1' where the lookup reads first.
    """
    programs = []
    for m, bits, rest in split_tables(truth_table, n):
        total = n - m + 1
        inputs = essential_inputs(rest, total)
        if len(inputs) < 6:
            continue
        free = scratch_end(len(inputs))
        leaves = {bit: f"{first_read(len(inputs))} {48 + bit} 0" for bit in (0, 1)}
        diagram = _chains(bits, m, registers=(free, free + 1, free + 2), leaves=leaves)
        lookup = register_lookup(
            read_at(rest, inputs, total),
            total,
            inputs,
            offset=diagram.count("\n") + 1,
            dirty=(free, free + 1, free + 2),
        )
        programs.append(f"{diagram}\n{lookup}")
    return programs


def _chains(
    truth_table: str,
    n: int,
    *,
    drain: bool = False,
    registers: tuple[int, int, int] = (1, 2, 3),
    leaves: dict[int, str] | None = None,
) -> str:
    """Return the diagram's lines; with ``leaves``, each runs its line and leaves.

    ``registers`` hold '1', the input read and '0'.
    """
    one_, read_, zero_ = registers
    by_level, kids = _graph(truth_table, n, drain=drain)
    # Greedy path cover: a block falls into a child no other block falls into.
    fall: dict[_Node, _Node] = {}
    for level in range(n):
        claimed: set[_Node] = set()
        for node in sorted(by_level[level], key=lambda v: len(kids[v])):
            for child in reversed(kids[node]):
                if child not in claimed:
                    claimed.add(child)
                    fall[node] = child
                    break
    lines: list[str | tuple[str, _Node]] = [f"{one_} 49 0", f"{zero_} 48 0"]
    goto = f"{one_} {zero_} {{}}"
    #: Past the diagram, where a leaf that does not print goes.
    end: _Node = (n + 1, 0)
    at: dict[_Node, int] = {}
    falls_into = set(fall.values())
    for head in [v for level in by_level for v in level if v not in falls_into]:
        cur: _Node | None = head
        while cur is not None:
            at[cur] = len(lines)
            if cur[0] == n:
                if leaves:
                    lines.extend([leaves[cur[1]], (goto, end)])
                    break
                leaf = {_DRAIN: "2 4 -2", 1: "1 3 -2", 0: "3 1 -2"}[cur[1]]
                lines.extend([leaf, "0 0 -1"])
                break
            nxt = fall.get(cur)
            lines.append("0 0 -3" if cur[1] == _DRAIN else f"{read_} {read_} -3")
            if len(kids[cur]) == 2:
                zero, one = kids[cur]
                if nxt == one:
                    lines.append((f"{read_} {one_} {{}}", zero))
                elif nxt == zero:
                    lines.append((f"{read_} {zero_} {{}}", one))
                else:
                    lines.extend([(f"{read_} {one_} {{}}", zero), (goto, one)])
            elif nxt is None:
                # Drains share their chain: a second entry jumps into it.
                lines.append((goto, kids[cur][0]))
            cur = nxt
    # A final leaf can halt by falling off the program; no jump targets its halt.
    if lines[-1] in ("0 0 -1", (goto, end)):
        lines.pop()
    at[end] = len(lines)
    return "\n".join(
        line if isinstance(line, str) else line[0].format(at[line[1]]) for line in lines
    )


def _graph(
    truth_table: str, n: int, *, drain: bool
) -> tuple[list[list[_Node]], dict[_Node, tuple[_Node, ...]]]:
    """Return the reachable blocks by level and each block's children.

    Constants keep ids 0 and 1 at every level.  A node whose 0-child is
    constant 0 and 1-child constant 1 has read its answer into register 2:
    with ``drain`` it reads the rest into register 0 and prints register 2.
    """
    diagram = decision_layers(truth_table)
    kids: dict[_Node, tuple[_Node, ...]] = {}
    for depth, layer in enumerate(diagram.children):
        for name, (zero, one) in layer.items():
            if drain and (zero, one) == (0, 1):
                kids[depth, name] = ((depth + 1, _DRAIN),)
            elif zero == one:
                kids[depth, name] = ((depth + 1, zero),)
            else:
                kids[depth, name] = ((depth + 1, zero), (depth + 1, one))
    for depth in range(1, n):
        kids[depth, _DRAIN] = ((depth + 1, _DRAIN),)
    order: list[_Node] = [(0, diagram.root)]
    seen = set(order)
    for node in order:
        for child in kids.get(node, ()):
            if child not in seen:
                seen.add(child)
                order.append(child)
    by_level: list[list[_Node]] = [[] for _ in range(n + 1)]
    for node in order:
        by_level[node[0]].append(node)
    return by_level, kids


def _aligned(program: str) -> str:
    """Right-align the three fields of every line."""
    rows = [line.split() for line in program.split("\n")]
    widths = [max(map(len, column)) for column in zip(*rows, strict=True)]
    return "\n".join(
        " ".join(field.rjust(width) for field, width in zip(row, widths, strict=True))
        for row in rows
    )


def iebel_request(request: GenerationRequest) -> Program:
    """Emit source; balanced output lines its fields up in columns."""
    text = iebel(request.table)
    return _aligned(text) if request.balance else text
