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
adjacent ones 758 chars against 2,379.

``balance=True`` races that list of 45-char rules against a grid: the diagram
stops at subtables of C entries, whose one rule pushes an entry on each of C
column stacks, and a tree over the remaining inputs pops one column.

Size:
    One rule per node per continuation stack it is pushed onto, about 45
    chars each, and one stack definition per read input; raced from
    n=6 against 4 chars per 2, 4 or 8 rows and a rule a kind, and from
    n=9 against m-input chunk packing onto 2^c column stacks.
    n=4 parity: 445 chars; n=10 random 1847: 3,407 chars.
"""

from collections import Counter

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


def _chunk_decoder(
    col_names: list[dict[str, str]],
) -> tuple[list[str], dict[str, tuple[str, str]], dict[str, set[int]]]:
    """Expand m-input column chunks into a reduced decoder on stacks 1 and 2."""
    dec_order: list[str] = []
    dec_kids: dict[str, tuple[str, str]] = {}
    sub_on: dict[str, set[int]] = {}
    frontier: list[str] = []
    for names in col_names:
        for ck in names:
            if len(ck) > 1 and ck not in dec_kids:
                lo, hi = collapse(ck[0::2]), collapse(ck[1::2])
                dec_kids[ck] = (lo, hi)
                for st, child in zip((1, 2), (lo, hi), strict=True):
                    sub_on.setdefault(child, set()).add(st)
                    if len(child) > 1:
                        frontier.append(child)
    while frontier:
        nxt: list[str] = []
        for sub in frontier:
            if sub in dec_order:
                continue
            dec_order.append(sub)
            lo, hi = collapse(sub[0::2]), collapse(sub[1::2])
            dec_kids[sub] = (lo, hi)
            for st, child in zip((1, 2), (lo, hi), strict=True):
                sub_on.setdefault(child, set()).add(st)
                if len(child) > 1:
                    nxt.append(child)
        frontier = nxt
    return dec_order, dec_kids, sub_on


def _packed_s12_names(
    table: str,
    top: list[str],
    kids: dict[str, tuple[str, str]],
    on_top: dict[str, set[int]],
    leaves: list[str],
    col_names: list[dict[str, str]],
    dec_order: list[str],
    dec_kids: dict[str, tuple[str, str]],
    sub_on: dict[str, set[int]],
    tree_nodes: list[tuple[int, int]],
    col_count: int,
) -> dict[int, dict[object, str]]:
    """Assign shortest names by frequency on stacks 1 and 2."""
    counts: dict[int, Counter[object]] = {1: Counter(), 2: Counter()}
    counts[1][table] += 2
    for sub in top:
        for st in on_top[sub]:
            counts[st][sub] += 1
        for st, ch in zip((1, 2), kids[sub], strict=True):
            if ch not in ("0", "1"):
                counts[st][ch] += len(on_top[sub])
    for ch in leaves:
        for st in on_top[ch]:
            counts[st][ch] += 1
    for names in col_names:
        for ck in names:
            if len(ck) > 1:
                for st, ch in zip((1, 2), dec_kids[ck], strict=True):
                    if ch not in ("0", "1"):
                        counts[st][ch] += 1
    for sub in dec_order:
        for st in sub_on[sub]:
            counts[st][sub] += 1
        for st, ch in zip((1, 2), dec_kids[sub], strict=True):
            if ch not in ("0", "1"):
                counts[st][ch] += len(sub_on[sub])
    counts[1][(2, 0)] += 1
    counts[2][(2, 1)] += 1
    for stride, at in tree_nodes:
        st = 1 + (at >= stride // 2)
        counts[st][(stride, at)] += 1
        if stride < col_count:
            counts[1][(2 * stride, at)] += 1
            counts[2][(2 * stride, at + stride)] += 1
    return {
        st: {"0": "0", "1": "1"}
        | dict(zip([s for s, _ in counts[st].most_common()], symbols(), strict=False))
        for st in (1, 2)
    }


def _packed_column_stacks(
    col_names: list[dict[str, str]],
    col_chunks: list[Counter[str]],
    dec_kids: dict[str, tuple[str, str]],
    s12_name: dict[int, dict[object, str]],
    col_first: int,
    read: int,
    answer: str,
    shared_first: int,
) -> tuple[list[str | InputSlot], list[str | InputSlot]]:
    """Emit the 2^c column stacks and their m-input chunk dispatch rules.

    A chunk decoded on several columns may instead get one shared stack that
    re-pushes itself and decodes it, each column popping it: kept where that
    is shorter ([ablations.shared_chunk_stacks]).  Returns the column stacks
    and the shared ones, numbered from ``shared_first``.
    """
    holders: Counter[str] = Counter(
        ck for mapping in col_names for ck in mapping if ck not in ("0", "1")
    )
    shared: dict[str, int] = {}
    shared_parts: list[str | InputSlot] = []
    for ck, _ in holders.most_common():
        lo, hi = dec_kids[ck]
        body = (
            f"push `{s12_name[1][lo]}` on 1; push `{s12_name[2][hi]}` on 2; pop {read}"
        )
        stack = shared_first + len(shared)
        names = [mapping[ck] for mapping in col_names if ck in mapping]
        inline = sum(len(f"* `{nm}`: {body}\n") for nm in names)
        own = ["\n\n", *define(stack, ["r"], [f"`r`: push `r` on {stack}; {body}"])]
        redirect = sum(len(f"* `{nm}`: pop {stack}\n") for nm in names)
        if redirect + sum(map(len, own)) < inline:
            shared[ck] = stack
            shared_parts += own
    parts: list[str | InputSlot] = []
    for j, mapping in enumerate(col_names):
        col_rules: list[str] = []
        for ck, nm in mapping.items():
            if ck == "0" and ck in col_chunks[j]:
                col_rules.append(f"`0`: push `0` on {col_first + j}; push `0` {answer}")
            elif ck == "1" and ck in col_chunks[j]:
                col_rules.append(f"`1`: push `1` {answer}")
            elif ck in shared:
                col_rules.append(f"`{nm}`: pop {shared[ck]}")
            elif ck not in ("0", "1"):
                lo, hi = dec_kids[ck]
                col_rules.append(
                    f"`{nm}`: push `{s12_name[1][lo]}` on 1; "
                    f"push `{s12_name[2][hi]}` on 2; pop {read}"
                )
        if "0" not in col_chunks[j]:
            col_rules.insert(0, "`0`: halt")
        parts += ["\n\n", *define(col_first + j, ["0"], col_rules)]
    return parts, shared_parts


def _packed_top_leaves(
    table: str, leaf_size: int
) -> tuple[list[str], dict[str, tuple[str, str]], list[str], dict[str, set[int]]]:
    """Split a reduced diagram at subtables of ``leaf_size``."""
    order, kids = _diagram(table)
    top = [sub for sub in order if len(sub) > leaf_size]
    leaves: list[str] = []
    seen: set[str] = set()
    on_top: dict[str, set[int]] = {table: {1}}
    for sub in top:
        for st, ch in zip((1, 2), kids[sub], strict=True):
            on_top.setdefault(ch, set()).add(st)
            if len(ch) == leaf_size and ch not in seen:
                seen.add(ch)
                leaves.append(ch)
    return top, kids, leaves, on_top


def _packed_columns(truth_table: str, m: int, c: int) -> TemplateLayout:
    """Pack m-input subtables onto 2^c column stacks; needs m + c < reads."""
    n = len(truth_table).bit_length() - 1
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    runs = input_runs(used)
    col_count = 1 << c
    col_first = 3
    in_first = col_first + col_count
    stack_of = {i: in_first + k for k, run in enumerate(runs) for i in run}
    tree_start = in_first + len(runs)
    halt, out = tree_start + 1, tree_start + 2
    top, kids, leaves, on_top = _packed_top_leaves(table, 1 << (m + c))

    col_chunks: list[Counter[str]] = [Counter() for _ in range(col_count)]
    leaf_chunks: dict[str, list[str]] = {}
    for ch in leaves:
        chunks = [collapse(ch[j::col_count]) for j in range(col_count)]
        leaf_chunks[ch] = chunks
        for j, ck in enumerate(chunks):
            col_chunks[j][ck] += 1

    col_names: list[dict[str, str]] = []
    for j in range(col_count):
        mapping = {"0": "0", "1": "1"}
        nonconst = [ck for ck, _ in col_chunks[j].most_common() if ck not in ("0", "1")]
        mapping.update(zip(nonconst, symbols(), strict=False))
        col_names.append(mapping)

    dec_order, dec_kids, sub_on = _chunk_decoder(col_names)
    tree_nodes = [(1 << k, at) for k in range(1, c + 1) for at in range(1 << k)]
    s12_name = _packed_s12_names(
        table,
        top,
        kids,
        on_top,
        leaves,
        col_names,
        dec_order,
        dec_kids,
        sub_on,
        tree_nodes,
        col_count,
    )

    def branch_rule(lo: object, hi: object, read: int) -> str:
        return (
            f"push `{s12_name[1][lo]}` on 1; push `{s12_name[2][hi]}` on 2; pop {read}"
        )

    rules: dict[int, list[str]] = {1: ["`h`: halt"], 2: ["`h`: halt"]}
    answer = f"on {out}; pop {halt}"
    for bit in "01":
        for st in (1, 2):
            if st in on_top.get(bit, ()) or st in sub_on.get(bit, ()):
                rules[st].append(f"`{bit}`: push `{bit}` {answer}")
            elif st == 2 and used[0]:
                rules[2].append(f"`{bit}`: halt")
    for sub in top:
        body = branch_rule(*kids[sub], stack_of[used[len(sub).bit_length() - 2]])
        for st in sorted(on_top[sub]):
            rules[st].append(f"`{s12_name[st][sub]}`: {body}")
    for ch in leaves:
        pushes = "".join(
            f"push `{col_names[j][ck]}` on {col_first + j}; "
            for j, ck in enumerate(leaf_chunks[ch])
        )
        for st in sorted(on_top[ch]):
            rules[st].append(f"`{s12_name[st][ch]}`: {pushes}pop {tree_start}")
    for sub in dec_order:
        body = branch_rule(*dec_kids[sub], stack_of[used[len(sub).bit_length() - 2]])
        for st in sorted(sub_on[sub]):
            rules[st].append(f"`{s12_name[st][sub]}`: {body}")
    for stride, at in tree_nodes:
        if stride == col_count:
            body = f"pop {col_first + at}"
        else:
            body = branch_rule(
                (2 * stride, at),
                (2 * stride, at + stride),
                stack_of[used[m + c - stride.bit_length()]],
            )
        st = 1 + (at >= stride // 2)
        rules[st].append(f"`{s12_name[st][stride, at]}`: {body}")

    parts = define(1, ["h", s12_name[1][table]], rules[1])
    parts += ["\n\n", *define(2, ["h", *[INPUT] * used[0]], rules[2])]
    columns, shared = _packed_column_stacks(
        col_names,
        col_chunks,
        dec_kids,
        s12_name,
        col_first,
        stack_of[used[m - 1]],
        answer,
        out + 1,
    )
    parts += columns
    for k, run in enumerate(runs):
        reads = ["`h`: halt", "`0`: pop 1", "`1`: pop 2"]
        parts += ["\n\n", *define(in_first + k, ["h", *[INPUT] * len(run)], reads)]
    tree_read = stack_of[used[m + c - 1]]
    tree_rule = (
        f"`r`: push `r` on {tree_start}; push `{s12_name[1][2, 0]}` on 1; "
        f"push `{s12_name[2][2, 1]}` on 2; pop {tree_read}"
    )
    parts += ["\n\n", *define(tree_start, ["r"], [tree_rule])]
    parts += ["\n\n", *define(halt, ["h"], ["`h`: halt"])]
    tail: list[str | InputSlot] = [INPUT] * (n - used[-1] - 1) or ["0"]
    parts += ["\n\n", *define(out, tail, ["`0`: halt", "`1`: halt"]), *shared]
    return layout_fragments(tuple(parts))


def _walk(found: Machine, n: int) -> TemplateLayout:
    """Draw ``found``: a state's rule names both moves and pops the next input.

    Stack 3 holds every input, so bit ``b`` pops stack ``1 + b``, where that
    move waits.  Each rule pushes its state's answer on stack 4, which the
    halting ``h`` under the inputs pops: the last state's.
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
            rules.append(f"`{states[state]}`: {body}pop 3")
        first = ["h", states[found.start]] if stack == 1 else ["h"]
        parts += [*define(stack, list(first), rules), "\n\n"]
    reads = ["`h`: push `h` on 3; pop 4", "`0`: pop 1", "`1`: pop 2"]
    parts += [*define(3, ["h", *[INPUT] * n], reads), "\n\n"]
    emit = ["`h`: halt", "`0`: push `0` on 5; pop 6", "`1`: push `1` on 5; pop 6"]
    parts += [*define(4, ["h"], emit), "\n\n"]
    parts += [*define(5, ["0"], ["`0`: halt", "`1`: halt"]), "\n\n"]
    parts += define(6, ["h"], ["`h`: halt"])
    return layout_fragments(tuple(parts))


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
    if len(used) < 6:
        return min(candidates, key=lambda layout: len(layout.source))
    candidates += (stored_table(request.table, n, used, low) for low in (1, 2, 3))
    if len(used) >= 9:
        candidates += (
            _packed_columns(request.table, m, c)
            for m in (2, 3)
            for c in range(2, min(6, len(used) - m))
        )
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
