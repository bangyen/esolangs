"""Nandypants Boolean program generator: label chains and shared suffix words.

The chains start both tapes at 1 (``v^``) and keep ``a`` at 1, so
``NAND(a, b)`` is the complement of ``b``. Each node of the quasi-reduced
decision diagram (equal subtables at one depth are one block) is the code
``7 junk reads, /, tests``: the first bit of an input byte is its value, the
other seven are discarded at the head of the next block.  ``/ L0`` jumps to
``L0`` when the bit is 0 (an odd label jumps forward to its last occurrence,
which is the child's head); ``v L1`` makes ``b = 0`` and jumps for the 1 edge.
A child that follows its parent in the layout takes the fall-through and needs
no label. Blocks follow topological chains, so every jump is forward. A constant
subtable is one block that reads its remaining inputs and prints the answer
byte, with b moved to a second cell holding 1 so ``^`` toggles a between bits.
Constants at depth > 0 share one ladder per answer: a block reads 8 per level
down to the next entry and falls into it, and only the last entry prints.
A node whose 0-child is constant 0 and 1-child constant 1 may instead keep
its read as a = NOT x, read the rest and print x (raced; n=8 x1 162 -> 87).

From five inputs the chains race a banked layout. Input bits stay on tape B;
a one-hot selector on tape A dispatches to a shared suffix word by even label.

Interchangeable inputs instead step tape a along a row of answers
(:func:`_counted`): majority at n=12 688 -> 220 chars.

Size:
    Theta(T / log T) blocks of O(log T) digits: Theta(T) characters; n=4
    parity: 80 chars. n=10 random 1847: 1,355 chars.
    Constants: 8n+11+2b characters and commands, b the answer.

Decisions:
    A space separates adjacent labels, since any digit run is one number.
"""

from heapq import heapify, heappop, heappush

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.nandypants._banks import bank_lookup, bank_shape
from esolangs.runtime._program import Program

#: The answer byte (ASCII ``0`` / ``1``, low bit first) as ``\`` and ``^``
#: after the pointer move onto the cell that holds 1; a starts at 1 and ends 0.
_PRINT = {"0": ">^\\\\\\\\^\\\\^\\\\", "1": ">\\^\\\\\\^\\\\^\\\\"}
_END = "1"  # label every printer jumps to; its last occurrence ends the program
#: After ``^`` stored a = NOT x on cell 0: print x (cell 1 holds 1), zero a
#: through cell 2, still 0, and cell 1, then the rest of ``0``'s bits.
_PRINT_READ = ">^\\>^<^\\\\\\^\\\\^\\\\"


def _odd_labels(count: int) -> list[str]:
    """The first ``count`` odd numbers after 1, fewest digits first."""
    return [str(2 * i + 3) for i in range(count)]


def _chain_order(
    order: list[tuple[int, int]],
    kids: dict[tuple[int, int], tuple[int, int] | None],
) -> list[tuple[int, int]]:
    """Follow a ready child, preferring the one arm; otherwise use breadth rank.

    A shared child waits for every parent. Heap work is O(N log N) for
    N=O(T/log T) diagram nodes, hence O(T), like building their ids.
    """
    internal = [key for key in order if kids[key] is not None]
    rank = {key: i for i, key in enumerate(internal)}
    children = {}
    remaining = dict.fromkeys(internal, 0)
    for key in internal:
        pair = kids[key]
        assert pair is not None
        children[key] = tuple(
            dict.fromkeys(
                (key[0] + 1, child) for child in pair if (key[0] + 1, child) in rank
            )
        )
        for child in children[key]:
            remaining[child] += 1
    ready = [rank[key] for key in internal if remaining[key] == 0]
    heapify(ready)
    placed: set[tuple[int, int]] = set()
    chain: list[tuple[int, int]] = []
    preferred: tuple[int, int] | None = None
    while len(chain) < len(internal):
        if preferred is not None:
            key = preferred
        else:
            while internal[ready[0]] in placed:
                heappop(ready)
            key = internal[heappop(ready)]
        placed.add(key)
        chain.append(key)
        for child in children[key]:
            remaining[child] -= 1
            if remaining[child] == 0:
                heappush(ready, rank[child])
        preferred = next(
            (
                child
                for child in reversed(children[key])
                if remaining[child] == 0 and child not in placed
            ),
            None,
        )
    return chain + [key for key in order if kids[key] is None]


def nandypants(truth_table: str) -> str:
    """Build a Nandypants program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # Reads leave a at zero; v makes the current b a NAND toggle partner.
        prefix, tail = ("v^", _PRINT[bit][1:]) if bit == "1" else ("v", _PRINT[bit][2:])
        return "/" * (8 * n) + prefix + tail
    chain = min(
        _chains(truth_table, n, keep=False), _chains(truth_table, n, keep=True), key=len
    )
    counted = _counted(truth_table, n)
    if counted is not None and len(counted) < len(chain):
        chain = counted
    if n < 5:
        return chain
    best = chain
    inputs = essential_inputs(truth_table, n)
    positions = [inputs, list(range(n))] if 5 <= len(inputs) < n else [list(range(n))]
    for kept in positions:
        shape = bank_shape(len(kept))
        # Each bank entry needs a selector move and at least one label digit.
        if len(best) <= 2 * (1 << (len(kept) - shape.suffix)):
            continue
        table = read_at(truth_table, kept, n)
        banks = bank_lookup(table, shape, _PRINT, kept, n)
        if len(banks) < len(best):
            best = banks
    return best


def _counted(truth_table: str, n: int) -> str | None:
    """Step tape a right by each set input's weight, or None.

    Tape a alternates a 1 with :func:`counted_lookup`'s answers, built
    leftward from cell 0, so the pointer starts under sum 0 and rests on a
    1: ``/ L`` jumps over the step when the bit is 0.  The answer is the
    cell after the sum's; the 1 after that prints the byte's other bits,
    toggled against ``b`` set to 1.  An ignored input is eight reads.
    """
    # The ledger's sqrt T commands: at n >= 3 two classes, (n/2 + 1)^2 cells,
    # and a comparison's 2 sqrt T fit, and more could take a cell a row.
    programs = [
        _summed(lookup, n)
        for lookup in signed_sums(WeightedLookup(*input_weights(truth_table, n)))
        if len(lookup.outputs) ** 2 <= 6 * len(truth_table)
    ]
    return min(programs, key=len, default=None)


def _summed(counted: SignedSum, n: int) -> str:
    """Step tape a by each set input's weight, from the cell at sum 0."""
    build = "^" + "".join(
        "{^{^" if bit == "1" else "{{^" for bit in counted.outputs[::-1]
    )
    labels = iter(_odd_labels(n))
    reads = "}}" * -counted.low
    for weight in counted.weights:
        if weight:
            label = next(labels)
            steps = ("}}" if weight > 0 else "{{") * abs(weight)
            reads += f"/{label}{steps}{label}///////"
        else:
            reads += "////////"
    return build + reads + "}\\}v^\\\\\\^\\\\^\\\\"


def _chains(truth_table: str, n: int, *, keep: bool = False) -> str:
    """Lay out the diagram as label chains.

    With ``keep``, a node whose 0-child is constant 0 and 1-child constant 1
    keeps its read in a and prints it after its own reads, instead of
    entering two ladders.
    """
    ids = subtree_ids(truth_table)
    # (depth, id) -> (child ids) for a node, None for a constant block.
    order: list[tuple[int, int]] = []
    kept: set[tuple[int, int]] = set()
    kids: dict[tuple[int, int], tuple[int, int] | None] = {}
    frontier = {ids[0][0]: 0}
    for depth in range(n + 1):
        following: dict[int, int] = {}
        for ident, pos in frontier.items():
            order.append((depth, ident))
            if ident < 2:
                kids[depth, ident] = None
                continue
            zero, one = ids[depth + 1][2 * pos], ids[depth + 1][2 * pos + 1]
            if keep and (zero, one) == (0, 1):
                kids[depth, ident] = None
                kept.add((depth, ident))
                continue
            kids[depth, ident] = (zero, one)
            following.setdefault(zero, 2 * pos)
            following.setdefault(one, 2 * pos + 1)
        frontier = following

    # Constants form one read ladder per answer, the answer with fewer
    # blocks first ([ablations.read_ladder]).
    constants = [k for k in order if kids[k] is None and k not in kept]
    firsts = [str(k[1]) for k in constants]
    ladders = []
    for c in sorted(dict.fromkeys(firsts), key=firsts.count):
        ladders += sorted(k for k in constants if str(k[1]) == c)
    order = [k for k in order if kids[k] is not None] + ladders + sorted(kept)

    # [ablations.trick_prototype_20261102_chain_cover_layout]
    order = _chain_order(order, kids)

    # Plan each node's tests against the block that follows it.
    plan: dict[tuple[int, int], list[tuple[str, tuple[int, int]]]] = {}
    for index, key in enumerate(order):
        pair = kids[key]
        if pair is None:
            continue
        depth = key[0] + 1
        c0, c1 = (depth, pair[0]), (depth, pair[1])
        after = order[index + 1] if index + 1 < len(order) else None
        if c0 == c1 and after == c0:
            tests: list[tuple[str, tuple[int, int]]] = []
        elif after == c1:
            tests = [("", c0)]
        elif after == c0:
            tests = [("v", c1)]
        else:
            tests = [("", c0), ("v", c1)]
        plan[key] = tests

    # Jump targets take labels in layout order ([ablations.label_rank]).
    targets = {target for tests in plan.values() for _, target in tests}
    jumped = [key for key in order if key in targets]
    label = dict(zip(jumped, _odd_labels(len(jumped)), strict=True))

    tokens = ["v^>v<"]
    for index, key in enumerate(order):
        if key in label:
            tokens.append(label[key])
        pair = kids[key]
        reads = 8 * (n - key[0]) + (7 if key[0] else 0)
        if key in kept:
            head = (7 if key[0] else 0) + 1
            tokens += ["/" * head, "^", "/" * (reads - head)]
            tokens += [_PRINT_READ, _END]
            continue
        if pair is None:
            after = order[index + 1] if index + 1 < len(order) else key
            if after[1] == key[1] and after[0] > key[0]:
                tokens.append("/" * (8 * (after[0] - key[0])))
            else:
                tokens += ["/" * reads, _PRINT[str(key[1])], _END]
            continue
        tokens.append("/" * ((7 if key[0] else 0) + 1))
        for move, target in plan[key]:
            tokens += [move, label[target]] if move else [label[target]]
    if tokens[1].startswith("/"):
        # ``^`` sets a = 0 NAND b = 1 whatever b holds, and the read then
        # overwrites b: the leading ``v`` stores nothing anyone reads.
        tokens[0] = "^>v<"
    out: list[str] = []
    for token in tokens:
        if out and out[-1][-1].isdigit() and token[0].isdigit():
            out.append(" ")
        out.append(token)
    return "".join(out)


def nandypants_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return nandypants(request.table)
