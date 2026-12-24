"""Minsky Swap Boolean program generator: weighted stages, then a ``~`` cascade.

Each input is a uniform ``++``/``**`` run. Weighted stages index the higher
essential bits; the last essential input stays at 0/2 in the other register.
A ``~`` cascade routes row pairs to four fixed leaves. Symmetric tables keep
their popcount reader ([ablations.symmetric_count]), and inputs the table
cannot tell apart may share a stage weight, one ``~`` a count a class; a
negative weight's stage adds on a 0; a
narrow ``width`` switches to RMSN, one command per line.

The last two or three inputs can stay in the other register instead, so a
``~`` routes 4 or 8 rows (:func:`_held_cascade`, [ablations.held_rows]):
its target enters a ladder that adds the rows' place in a shared sequence
of answers to the held inputs' row, and one more cascade reads the sum.

The quasi-reduced diagram races them all (:func:`_diagram`): the node sits in
the second register, each input's run adds its bit there, and one cascade
per input jumps to a ladder setting the child; it ships when shorter
([ablations.shared_subtables]).  Where the leading inputs leave only two
tables, one diagram finds which and a second reads that bit first
(:func:`_split`).

A table few states answer races a walk whose inputs share one cascade
(:mod:`.walk`): runs of 1s by threes at n=12 518 -> 253 chars, and a < b, its
numbers' bits in step, 707 -> 210.

Size:
    O(T): one ``~`` per 2, 4 or 8 rows; n=8 random 1847: 535 chars, n=10
    random 1847: 1,498 chars, n=12 random 1847: 4,801 chars. Constants:
    n=8: 20/23 chars, two/five commands including the dump.
    A random table by count over two interleaved classes of six:
    1,504 -> 361 chars.

Decisions:
    Pair leaves target 2, 4, 9 or 13, independent of T. Trailing ignored
    inputs follow the last cascade, which every path leaves by a jump.
    A zero leaf may leave scratch at 2; the answer is still the second register.
"""

from collections.abc import Iterator, Sequence
from itertools import islice

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import de_bruijn
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    signed_lookups,
    split_tables,
    symmetric_lookup,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
    layout_tokens,
)
from esolangs.generation.wrap import balance_score
from esolangs.languages.minsky_swap.walk import walk

__all__ = ["MINSKY_SWAP_PAIR", "minsky_swap", "minsky_swap_setters"]


MINSKY_SWAP_PAIR = ("**", "++")

# Setters eight wide sharing an increment.
_MINSKY_SHORT_RMSN_PAIR = ("decnz();", "inc();  ")

_MINSKY_SMALL_RMSN_PAIR = ("decnz(2);", "inc();   ")

_RMSN = {"+": "inc();", "*": "swap();"}


def minsky_swap(truth_table: str, width: int | None = None) -> str:
    """Return a Minsky Swap template for ``truth_table`` (MSB first).

    A ``width`` the program exceeds switches to RMSN.
    """
    return _layout(truth_table, width).source


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    constant = truth_table == truth_table[0] * len(truth_table)
    if constant:
        bit = int(truth_table[0])
        run = InputSlot(len(MINSKY_SWAP_PAIR[0]))
        # The jump skips every run, so the runs need no separating swaps.
        tokens: list[TemplateToken] = ["*+*~" if bit else "~", *(run,) * n]
        resolved = [2 * n + 2 + 3 * bit]
    else:
        routes = [*_routes(truth_table, n), *_split(truth_table, n)]
        used = essential_inputs(truth_table, n)
        m = len(used)
        # As given and, for two numbers, with the halves in step.
        for order in islice(named_orders(range(m)), 2 - m % 2):
            found = machine(read_at(truth_table, [used[at] for at in order], n))
            if found is not None:
                routes.append(walk(found, n, used, _state_values, order))
        tokens, resolved = min(routes, key=lambda route: len(_render(*route).source))
    program = _render(tokens, resolved)
    if width is None or grid_width(program.source) <= width:
        return program
    if n <= 2 and width < 10:
        return _rmsn_small(truth_table, n)
    return _rmsn_expand(tokens, resolved)


def _routes(truth_table: str, n: int) -> list[tuple[list[TemplateToken], list[int]]]:
    """Return every single-lookup route for a nonconstant table."""
    # Symmetric tables count inputs into n+1 rows instead of a binary index.
    projected = input_weights(truth_table, n)
    symmetric = symmetric_lookup(projected)
    if symmetric:
        routes = [_cascade(*symmetric)]
    else:
        routes = [_pair_cascade(*projected)]
        # Interchangeable inputs share a weight.
        if (classed := counted_lookup(projected)) is not None:
            routes.append(_cascade(*classed))
        routes += [_cascade(*signed) for signed in signed_lookups(projected)]
    routes.append(_diagram(truth_table))
    last = essential_inputs(truth_table, n)[-1]
    routes += [_held_cascade(truth_table, n, k) for k in (2, 3) if k <= last]
    return routes


def _render(tokens: list[TemplateToken], resolved: list[int]) -> TemplateLayout:
    """Return the compact program: the commands, then the jump targets.

    The wiki splits the code line into characters, each a command, so no
    separator; a jump names a command (1-based), so none is 0.
    """
    return layout_fragments((*tokens, "\n", " ".join(map(str, resolved))))


def _cascade(
    weights: Sequence[int], table: str
) -> tuple[list[TemplateToken], list[int]]:
    """Return the stages adding each input's weight, then the ``~`` cascade."""
    # Two shared leaves sit behind a line-1 ``~`` that jumps over them at
    # start: line 2 halts (a ``~`` targeting one past the end), lines 3-5
    # (``+ * ~``) set ``reg[1]`` first.
    zero_leaf, one_leaf = 2, 3
    tokens: list[TemplateToken] = ["~", "~", "+", "*", "~"]
    targets: list[int | None] = [6, None, None]  # None: one past the end
    pos = 5  # instantiated command index of the next command

    # load: one stage per input, MSB first; the run is read off the setters
    # themselves, so the offsets count exactly the text the fill emits.  A run
    # is ``++`` (``reg[0] = 2``) or ``**`` (swap away and back); the stage
    # ``~ ~ * +...+ *`` has both ``~`` target the command after it, so a one
    # falls through to the ``+`` block and a zero jumps it, and either way
    # ``reg[0]`` is zero with the pointer on it.  An ignored input's stage is
    # just ``~ ~``, so every table of one arity whose inputs all matter is
    # one length.
    run = InputSlot(len(MINSKY_SWAP_PAIR[0]))
    for weight in weights:
        if not weight:
            # An ignored input's two decrements drain its run, both jumping
            # to the command after them (a fall-through either way), so
            # ``reg[0]`` is zero and nothing is added.
            skip = pos + len(run) + 2 + 1
            tokens += [run, "~", "~"]
            targets += [skip, skip]
            pos = skip - 1
            continue
        if weight < 0:
            # A zero jumps to the + block; a one falls to a third ``~``, which
            # finds zero and jumps past it.
            add = pos + len(run) + 3 + 1
            skip = add + 2 - weight
            tokens += [run, "~", "~", "~", "*", "+" * -weight, "*"]
            targets += [add, add, skip]
            pos = skip - 1
            continue
        # run, 2 tildes, 2 stars, the + block, then +1 for the 1-based line
        skip = pos + len(run) + 2 + 2 + weight + 1
        tokens += [run, "~", "~", "*", "+" * weight, "*"]
        targets += [skip, skip]
        pos = skip - 1

    # pointer onto reg[1], which holds the index; the ``~``s route it to a leaf
    tokens.append("*")
    pos += 1
    tokens += ["~"] * len(table)
    targets += [one_leaf if bit == "1" else zero_leaf for bit in table]
    pos += len(table)

    end = pos + 1
    return tokens, [end if t is None else t for t in targets]


def _state_values(count: int) -> list[int]:
    """The first ``count`` values that are 0 or 1 mod 4: v and v + 2 never meet."""
    return [4 * (k // 2) + k % 2 for k in range(count)]


def _diagram(table: str) -> tuple[list[TemplateToken], list[int]]:
    """The quasi-reduced diagram, its node held in the second register.

    Level d's nodes hold 0, 1, 4, 5, ...; input d's run adds 0 or 2, so one
    ``~`` cascade over the sum reaches every (node, bit) and jumps into a
    ladder of ``+`` that leaves the child's value, falling into input d+1.
    A constant child jumps to a shared leaf instead.
    """
    # Line 1 jumps the leaves: line 2 halts on a zero second register, lines
    # 3-5 (``+ * ~``) set it to 1 and halt.  Then ``*`` keeps the pointer on
    # the second register for good.
    tokens: list[TemplateToken] = ["~", "~", "+", "*", "~", "*"]
    levels, targets = _levels(table, {0: 2, 1: 3}, 6)
    tokens += levels
    end = sum(map(len, tokens)) + 1
    return tokens, [end if t is None else t for t in [6, None, None, *targets]]


def _split(truth_table: str, n: int) -> Iterator[tuple[list[TemplateToken], list[int]]]:
    """Yield a diagram's answer read by a second route as its first input.

    The diagram stands where the second route's first run would, both
    registers 0 and the pointer on the first; its leaves enter the two ends
    of a ``++``.  :func:`_diagram` alone keeps the pointer on the second
    register from its start.
    """
    for m, bits, rest in split_tables(truth_table, n):
        diagram = _diagram(rest)
        for tokens, targets in _routes(rest, n - m + 1):
            yield _spliced(bits, tokens, targets, swapped=(tokens, targets) == diagram)


def _spliced(
    bits: str, tokens: list[TemplateToken], targets: list[int], *, swapped: bool
) -> tuple[list[TemplateToken], list[int]]:
    """Put a diagram of ``bits`` where ``tokens``' first run stands."""
    slot = next(i for i, part in enumerate(tokens) if isinstance(part, InputSlot))
    run = tokens[slot]
    assert isinstance(run, InputSlot)
    before = sum(map(len, tokens[:slot]))
    # The swaps into the diagram, and its one and zero ends.
    enter, one, zero = ("", "++", "") if swapped else ("*", "*++*", "*")
    # Markers no command number meets, for the two ends.
    body, early = _levels(bits, {0: 0, 1: -1}, before + len(enter))
    exit_at = before + len(enter) + sum(map(len, body))
    ends = {-1: exit_at + 1, 0: exit_at + 1 + len(one)}
    early = [t if t is None else ends.get(t, t) for t in early]
    middle = [part for part in (enter, *body, one + zero) if part]
    grown = sum(map(len, middle)) - len(run)
    later = [t + grown if t > before + len(run) else t for t in targets]
    # Jump numbers follow the ``~``s in order.
    at = sum(p.count("~") for p in tokens[:slot] if isinstance(p, str))
    end = sum(map(len, tokens)) + grown + 1
    return (
        [*tokens[:slot], *middle, *tokens[slot + 1 :]],
        [*later[:at], *(end if t is None else t for t in early), *later[at:]],
    )


def _levels(
    table: str, leaf: dict[int, int], pos: int, *, made: bool = False
) -> tuple[list[TemplateToken], list[int | None]]:
    """Return the diagram's commands and targets from command ``pos + 1`` on.

    A constant child jumps to its ``leaf``.  Where ``made``, the first input
    is already in the register, so it has no run.
    """
    ids = subtree_ids(table)
    n = len(ids) - 1
    tokens: list[TemplateToken] = []
    targets: list[int | None] = []
    run = InputSlot(len(MINSKY_SWAP_PAIR[0]))
    values = {ids[0][0]: 0}
    for d in range(n):
        below = ids[d + 1]
        children: dict[int, tuple[int, int]] = {}
        for k, node in enumerate(ids[d]):
            if node > 1:
                children.setdefault(node, (below[2 * k], below[2 * k + 1]))
        if not children:  # every path has halted: the rest are never run
            tokens += [run] * (n - d)
            pos += len(run) * (n - d)
            break
        nexts = list(
            dict.fromkeys(c for pair in children.values() for c in pair if c > 1)
        )
        new = dict(zip(nexts, _state_values(len(nexts)), strict=True))
        sums: dict[int, int] = {}
        for node, pair in children.items():
            for bit, child in enumerate(pair):
                sums[values[node] + 2 * bit] = child
        top = max(sums)
        read = [run] if d or not made else []
        tokens += read
        order = sorted(new, key=new.__getitem__, reverse=True)
        # The top sum falls through the cascade with the register at 0: into
        # the ladder's head if that is its child, else one more ``~`` jumps.
        jump = sums[top] <= 1 or sums[top] != order[0]
        cascade = top + jump
        pos += sum(map(len, read)) + cascade
        # The ladder: entries in falling value order, the last falling into
        # input d+1's run; a value-0 child enters at that run itself.
        entry = dict(leaf)
        rungs = ""
        for i, child in enumerate(order):
            entry[child] = pos + len(rungs) + 1
            below_value = new[order[i + 1]] if i + 1 < len(order) else 0
            rungs += "+" * (new[child] - below_value)
        # An unused sum is never reached: its ``~`` only decrements.
        tokens += ["~"] * cascade
        targets += [entry[sums[m]] if m in sums else 1 for m in range(cascade)]
        tokens.append(rungs)
        pos += len(rungs)
        values = new
    return tokens, targets


def _pair_cascade(
    weights: Sequence[int], table: str
) -> tuple[list[TemplateToken], list[int]]:
    """Hold the last essential input; trailing ignored runs preserve its bit."""
    held = max(i for i, weight in enumerate(weights) if weight)
    weights = [weight // 2 for weight in weights]
    pairs = [table[i : i + 2] for i in range(0, len(table), 2)]
    # Entry pointer is on the zero index register. Mixed leaves test the
    # held 0/2; the one leaf's three decrements drain either before halting.
    # Target 13 is two digits; see [ablations.low_bit_leaf_split].
    tokens: list[TemplateToken] = list("~~*+*~~~*~*~*~~~")
    targets: list[int | None] = [17, None, None, None, None, None, 4, 3, None, None]
    pos = 16
    run = InputSlot(len(MINSKY_SWAP_PAIR[0]))
    for weight in weights[:held]:
        skip = pos + len(run) + (4 + weight if weight else 2) + 1
        tokens += [run, "~", "~"]
        if weight:
            tokens += ["*", "+" * weight, "*"]
        targets += [skip, skip]
        pos = skip - 1
    tokens.append(run)
    pos += len(run)
    tokens.append("*")
    pos += 1
    tokens += ["~"] * len(pairs)
    leaves = {"00": 2, "11": 4, "01": 9, "10": 13}
    targets += [leaves[pair] for pair in pairs]
    # Every path has jumped by now: the trailing ignored runs never execute.
    ignored = len(weights) - held - 1
    tokens += [run] * ignored
    end = pos + len(pairs) + len(run) * ignored + 1
    return tokens, [end if target is None else target for target in targets]


def _places(size: int) -> tuple[str, dict[str, int]]:
    """Return a string of answers and each cell's place in it.

    A cell of ``size`` answers is read at every second character, as an input
    adds 0 or 2: the string interleaves two halves of a de Bruijn sequence.
    """
    sequence = de_bruijn(size)
    half = (1 << size) // 2
    first, second = sequence[: half + size - 1], sequence[half:]
    answers = "".join(a + b for a, b in zip(first, second, strict=True))
    return answers, {answers[at : at + 2 * size : 2]: at for at in range(2 * half)}


def _held_cascade(
    truth_table: str, n: int, held: int
) -> tuple[list[TemplateToken], list[int]]:
    """Route 2^held rows a ``~``; the last inputs' row stays in the scratch.

    The index register is 0 at a jump.  The target enters a ladder whose rungs
    ``*+*`` add a cell's place to the scratch, which holds twice the row of
    the held inputs; the cascade after it has a leaf for each answer.
    """
    run = InputSlot(len(MINSKY_SWAP_PAIR[0]))
    stop = essential_inputs(truth_table, n)[-1] + 1
    table = truth_table[:: 1 << (n - stop)]
    size = 1 << held
    texts = [table[at : at + size] for at in range(0, len(table), size)]
    # A cell is a character, so a row of cells is a table of the other inputs.
    codes = {text: chr(i) for i, text in enumerate(dict.fromkeys(texts))}
    coded = "".join(map(codes.__getitem__, texts))
    weights, index = input_weights(coded, stop - held)
    answers, places = _places(size)
    place = {code: places[text] for text, code in codes.items()}
    top = max(place.values())
    answers = answers[: top + 2 * size - 1]
    # Line 1 jumps to the stages.  Lines 2-4 set ``reg[1]`` and fall into line
    # 5, which halts: both registers are 0 when either leaf is entered.
    ladder = 6
    tokens: list[TemplateToken] = ["~*+*~", "*+*" * top, "*", "~" * len(answers)]
    body = ladder + 3 * top + 1 + len(answers)
    targets: list[int | None] = [body, None]
    targets += [2 if answer == "1" else 5 for answer in answers]
    pos = body - 1
    for weight in weights:
        skip = pos + len(run) + (4 + weight if weight else 2) + 1
        tokens += [run, "~~"]
        if weight:
            tokens += ["*", "+" * weight, "*"]
        targets += [skip, skip]
        pos = skip - 1
    for before in range(held):
        # Double the scratch, 0, 2, ... or ``most``, to make room for a bit:
        # a ``~`` on 0 skips all but twice its value of the ``+`` run.
        most = 2 * ((1 << before) - 1)
        tokens += ["~" * most, "+" * (2 * most), run]
        done = pos + 3 * most + 1
        # An odd test never sees 0.
        targets += [1 if at % 2 else done - 2 * at for at in range(most)]
        pos = done - 1 + len(run)
    ignored = n - stop
    tokens += ["*", "~" * len(index), *[run] * ignored]
    targets += [ladder + 3 * (top - place[code]) for code in index]
    end = pos + 1 + len(index) + len(run) * ignored + 1
    return tokens, [end if target is None else target for target in targets]


def _rmsn_small(truth_table: str, n: int) -> TemplateLayout:
    """Decision-chain RMSN for ``n <= 2``, whose lines stay under 10 columns.

    Nine commands at ``n = 2``; the first register is scratch, the answer
    stays in the second.
    """
    # One bit contributes 1, the other 2: common inc plus decnz/inc
    # adds 0/2 without branching. All leaves fit single-digit targets.
    slot = InputSlot(len(_MINSKY_SMALL_RMSN_PAIR[0]))
    lines: list[TemplateToken] = [slot] if n == 1 else [slot, "inc();", slot]
    one = len(lines) + len(truth_table) + 1
    for value in range(len(truth_table)):
        # the chain adds the low bit as 2 and the high bit as 1: swap them
        row = value if n == 1 else (value & 1) * 2 + (value >> 1)
        lines.append(f"decnz({one if truth_table[row] == '1' else one + 1});")
    return layout_tokens([*lines, "swap();", "inc();"], 1)


def _rmsn_expand(tokens: list[TemplateToken], jumps: list[int]) -> TemplateLayout:
    """One RMSN command per line: short setters, ``~`` taking ``jumps`` in order."""
    lines: list[TemplateToken] = []
    targets = iter(jumps)
    slot = InputSlot(len(_MINSKY_SHORT_RMSN_PAIR[0]))
    for token in tokens:
        if isinstance(token, InputSlot):
            # Both fills still execute two commands, preserving every target.
            lines.extend(("inc();", slot))
        else:
            lines.extend(
                f"decnz({next(targets)});" if command == "~" else _RMSN[command]
                for command in token
            )
    return layout_tokens(lines, 1)


def minsky_swap_setters(template: str, n: int) -> tuple[tuple[str, str], ...]:
    """Return the uniform pair for compact or line-oriented RMSN notation."""
    pair = MINSKY_SWAP_PAIR
    if template.startswith(TEMPLATE_CHAR * len(_MINSKY_SMALL_RMSN_PAIR[0])):
        pair = _MINSKY_SMALL_RMSN_PAIR
    elif template.startswith(("decnz(", "swap();")):
        pair = _MINSKY_SHORT_RMSN_PAIR
    return (pair,) * n


def _same_layout(template: str, plain: str, _layout: object) -> bool:
    """Compare the supplied representation up to wrapping."""
    return template == plain or (
        "\n" not in plain and template.replace("\n", "") == plain
    )


def minsky_swap_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table, request.width)


def minsky_swap_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Compare compact source and the three line-oriented setter regimes."""
    default = request.source
    if not isinstance(default, TemplateLayout):
        raise TypeError("balancing needs a rendered template with slots")
    return min(
        default,
        _layout(request.table, 1),
        key=lambda layout: balance_score(layout.source),
    )
