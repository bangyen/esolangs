"""Minsky Swap Boolean program generator: a ``~`` cascade over a sum, or a diagram.

Each input is a uniform ``++``/``**`` run.  Stages add the inputs' weights and a
``~`` a sum jumps to one of two leaves (:func:`_cascade`).  Few weighted sums may
decide the table, else the sum is the row number; a negative weight's stage adds
on a 0.  A ``width`` switches to RMSN, one command per line.

The quasi-reduced diagram races it (:func:`_diagram`): the node sits in the
second register, each input's run adds its bit there, and one cascade per input
jumps to a ladder setting the child (two adjacent ones at n=12: 16,593 -> 216
chars).

The first two or three inputs may wait until after the jump, so a ``~`` routes
four or eight rows, by their place in one shared sequence of answers, and the
last two pick one of four cascades (:func:`_stacked`; random at n=12: 10,101 ->
3,692 chars).  The first held run adds straight onto the place, a rest of
binary weights reads its first as a bare ``~``, and a constant text of held
rows jumps to its leaf.

A symmetric table with every input used adds each bit twice to the second
register and jumps a cascade over the doubled count (:func:`_doubled`; the 12
tables: 0.895).

Size:
    O(T): at most a ``~`` every four rows; n=8 random 1847: 397 chars, n=10
    random 1847: 1,165 chars, n=12 random 1847: 3,692 chars. Constants:
    n=8: 20/23 chars, two/five commands including the dump.

Decisions:
    The one leaf is 2 and the zero leaf 3, independent of T; both halt by a
    ``~`` on the first register, which every route leaves at 0. The answer is
    the second register.
"""

from collections.abc import Sequence
from functools import cache

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import constant_output, de_bruijn
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    read_at,
    signed_sum,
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

__all__ = ["MINSKY_SWAP_PAIR", "minsky_swap", "minsky_swap_setters"]


MINSKY_SWAP_PAIR = ("**", "++")

#: Line 1 jumps the leaves; ``+*~`` at 2 sets the answer to 1 and halts, ``*~``
#: at 3 halts on the 0 it holds.
_HEADER: tuple[TemplateToken, ...] = ("~+*~",)
_LEAF = {"1": 2, "0": 3}

# Setters eight wide sharing an increment.
_MINSKY_SHORT_RMSN_PAIR = ("decnz();", "inc();  ")

_MINSKY_SMALL_RMSN_PAIR = ("decnz(2);", "inc();   ")

_RMSN = {"+": "inc();", "*": "swap();"}


def minsky_swap(truth_table: str, width: int | None = None) -> str:
    """Return a Minsky Swap template for ``truth_table`` (MSB first).

    Any ``width`` switches to RMSN: whether the compact form fits depends on the
    table, and how an input is set must not.
    """
    return _layout(truth_table, width).source


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (constant := constant_output(truth_table)) is not None:
        bit = int(constant)
        run = InputSlot(len(MINSKY_SWAP_PAIR[0]))
        # The jump skips every run, so the runs need no separating swaps.
        tokens: list[TemplateToken] = ["*+*~" if bit else "~", *(run,) * n]
        resolved = [2 * n + 2 + 3 * bit]
    else:
        routes = [_summed(truth_table, n), _diagram(truth_table)]
        used = essential_inputs(truth_table, n)
        lows = [low for low in (2, 3) if low + 2 <= len(used)]
        routes += [_stacked(truth_table, n, used, low) for low in lows]
        routes += [doubled for doubled in [_doubled(truth_table, n)] if doubled]
        tokens, resolved = min(routes, key=lambda route: len(_render(*route).source))
    if width is None:
        return _render(tokens, resolved)
    if n <= 2 and width < 10:
        return _rmsn_small(truth_table, n)
    return _rmsn_expand(tokens, resolved)


def _summed(truth_table: str, n: int) -> tuple[list[TemplateToken], list[int]]:
    """Return the cascade over a weighted sum: few may decide, else the row number."""
    weights, answers = input_weights(truth_table, n)
    used = [i for i, weight in enumerate(weights) if weight]
    if (signed := signed_sum(answers, len(used))) is not None:
        by_input = dict(zip(used, signed.weights, strict=True))
        weights = tuple(by_input.get(i, 0) for i in range(n))
        answers = signed.outputs
    return _cascade(weights, answers)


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
    # start: lines 2-4 (``+ * ~``) set ``reg[1]`` and halt (a ``~`` targeting
    # one past the end), and line 3 alone halts without.
    tokens, targets = list(_HEADER), [5, None]  # None: one past the end
    pos = 4  # instantiated command index of the next command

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
    targets += [_LEAF[bit] for bit in table]
    pos += len(table)

    end = pos + 1
    return tokens, [end if t is None else t for t in targets]


def _stacked(
    truth_table: str, n: int, used: list[int], low: int
) -> tuple[list[TemplateToken], list[int]]:
    """Route ``2**low`` rows a ``~``; the first ``low`` used inputs run after it.

    They stand in front, where jump numbers are short, behind a ladder of ``+``
    that a jump of the last cascades enters, the index at 0, at the place of the
    rows' answers in a shared sequence.  The first held run adds 2 straight onto
    it, the others are stages (weights 1, or 4 and 1), and a cascade has a leaf
    for each answer.  A constant text jumps to its leaf instead, so the sequence
    covers only the others: the shortest of a de Bruijn sequence, a walk of
    every non-constant word, and a greedy superstring of 64 texts or fewer.

    The last two pick one of four cascades, so they need no weight: a ``~``
    makes the first's run a 0 or 1, the second's adds 0 or 2; the rest falls
    into them.  A rest whose weights are the powers of two reads its first
    weighted input as ``*`` run ``~``, 1 on the empty index, and the next, if
    adjacent, as a bare run adding 2.
    """
    run = InputSlot(len(MINSKY_SWAP_PAIR[0]))
    held, rest, pair = used[:low], used[low:-2], used[-2:]
    table = read_at(truth_table, used, n)
    count, width = len(rest), 1 << low
    held_weights = (2, 1) if low == 2 else (2, 4, 1)
    places = [1 << (len(used) - 1 - k) for k in range(low)]
    # A held value's row adds the places of the inputs its weights hold.
    offsets = [
        sum(p for w, p in zip(held_weights, places, strict=True) if value & w)
        for value in range(width)
    ]

    def column(row: int) -> tuple[str, ...]:
        """The texts of a rest row, by the pick ``b0 + 2 b1`` of the last two."""
        return tuple(
            "".join(
                table[(row << 2) + 2 * (pick & 1) + (pick >> 1) + at] for at in offsets
            )
            for pick in range(4)
        )

    columns = [column(row) for row in range(1 << count)]
    codes = {col: chr(48 + i) for i, col in enumerate(dict.fromkeys(columns))}
    chosen = [*codes]
    weights, index, first, second = _rest_weights(
        "".join(map(codes.__getitem__, columns)), rest
    )
    sequence = _superstring(
        [chosen[ord(code) - 48][pick] for code in index for pick in range(4)], width
    )
    place = {
        text: sequence.index(text) for col in chosen for text in col if text in sequence
    }
    top = max(place.values(), default=0)

    tokens: list[TemplateToken] = list(_HEADER)
    targets: list[int | str | None] = ["start", None]  # None: one past the end
    labels: dict[str, int] = {}
    pos = 4

    def put(*parts: TemplateToken) -> None:
        nonlocal pos
        tokens.extend(parts)
        pos += sum(map(len, parts))

    def stage(weight: int) -> None:
        """Add ``weight`` to the index on a 1."""
        put(run, "~~", *["*", "+" * weight, "*"] * (weight > 0))
        targets.extend([pos + 1] * 2)

    put(*[run] * held[0])
    ladder = pos + 1
    put("+" * top, run, "*")
    weight_of = dict(zip(held, held_weights, strict=True))
    for at in range(held[0] + 1, held[-1] + 1):
        stage(weight_of.get(at, 0))
    put("*", "~" * len(sequence))
    targets += [_LEAF[answer] for answer in sequence]
    put(*[run] * (rest[0] - held[-1] - 1 if rest else 0))
    labels["start"] = pos + 1
    after = held[-1]
    if rest:
        weight_of = dict(zip(rest, weights, strict=True))
        after = rest[0] - 1
        if first is not None:
            for _ in range(rest[0], rest[first]):
                stage(0)
            put("*", run, "~")
            targets.append(pos + 1)
            after = rest[first]
            if second is not None:
                put(run)
                after = rest[second]
            put("*")
        for at in range(after + 1, rest[-1] + 1):
            stage(weight_of.get(at, 0))
        after = rest[-1]
    for _ in range(after + 1, pair[0]):
        stage(0)
    put(run, "~")
    targets.append(pos + 1)
    for _ in range(pair[0] + 1, pair[1]):
        # An ignored input adds 0 or 2: the odd sums leave a 1 again.
        put(run, "~~~~+")
        targets += [pos + 1, pos] * 2
    put(run, "~~~~")
    targets += [f"pick {pick}" for pick in range(4)]
    put(*[run] * (n - 1 - pair[1]))
    for pick in range(4):
        labels[f"pick {pick}"] = pos + 1
        put("*", "~" * len(index))
        for code in index:
            text = chosen[ord(code) - 48][pick]
            constant = text in ("0" * width, "1" * width)
            targets.append(_LEAF[text[0]] if constant else ladder + top - place[text])
    return tokens, [
        pos + 1 if t is None else labels[t] if isinstance(t, str) else t
        for t in targets
    ]


def _rest_weights(
    coded: str, rest: list[int]
) -> tuple[list[int], str, int | None, int | None]:
    """The rest's weights and index over ``coded``, a column's code a row.

    Weights that are the powers of two are dealt again: the first weighted input
    1, the next 2 if it is adjacent, the others the rest; ``first`` and
    ``second`` name those two (None where unused).
    """
    count = len(rest)
    if not count:
        return [], coded, None, None
    found, index = input_weights(coded, count)
    weights = list(found)
    nonzero = [k for k in range(count) if weights[k]]
    powers = [1 << j for j in range(len(nonzero))]
    if not nonzero or len(index) != 1 << len(nonzero):
        return weights, index, None, None
    if sorted(weights[k] for k in nonzero) != powers:
        return weights, index, None, None
    first, second = nonzero[0], None
    if first + 1 < count and weights[first + 1] and rest[first + 1] == rest[first] + 1:
        second = first + 1
    weights = [0] * count
    weights[first] = 1
    if second is not None:
        weights[second] = 2
    step = 4 if second is not None else 2
    for k in nonzero:
        if not weights[k]:
            weights[k], step = step, step << 1
    entries: dict[int, str] = {}
    for row, code in enumerate(coded):
        bits = [(row >> (count - 1 - k)) & 1 for k in range(count)]
        entries[sum(w * b for w, b in zip(weights, bits, strict=True))] = code
    return (
        weights,
        "".join(entries[at] for at in range(sum(weights) + 1)),
        first,
        second,
    )


def _superstring(texts: list[str], width: int) -> str:
    """The shortest of three fixed strings holding every non-constant text."""
    need = set(texts) - {"0" * width, "1" * width}
    if not need:
        return ""
    found = [de_bruijn(width), _nonconstant_walk(width)]
    if len(need) <= 64:  # greedy merging is cubic, so only for few texts
        found.append(_greedy_superstring(sorted(need)))
    return min((text for text in found if all(word in text for word in need)), key=len)


@cache
def _nonconstant_walk(width: int) -> str:
    """Every non-constant ``width``-bit word once.

    An Euler walk of the de Bruijn graph without its two loops (Hierholzer's
    algorithm from node 0).
    """
    mask = (1 << (width - 1)) - 1
    edges = {
        node: [
            bit for bit in (1, 0) if not (node == 0 == bit or (node == mask and bit))
        ]
        for node in range(mask + 1)
    }
    stack, path = [0], []
    while stack:
        node = stack[-1]
        if edges[node]:
            stack.append(((node << 1) | edges[node].pop()) & mask)
        else:
            path.append(stack.pop())
    path.reverse()
    return format(path[0], f"0{width - 1}b") + "".join(str(v & 1) for v in path[1:])


def _greedy_superstring(words: list[str]) -> str:
    """Merge the pair overlapping most, the first on a tie, until one is left."""

    def kept(found: list[str]) -> list[str]:
        return [w for w in found if not any(w != o and w in o for o in found)]

    found = kept(list(dict.fromkeys(words)))
    while len(found) > 1:
        best = (-1, 0, 1)
        for i, a in enumerate(found):
            for j, b in enumerate(found):
                if i == j:
                    continue
                for overlap in range(min(len(a), len(b)) - 1, best[0], -1):
                    if a.endswith(b[:overlap]):
                        best = (overlap, i, j)
                        break
        overlap, i, j = best
        merged = found[i] + found[j][overlap:]
        found = kept([w for k, w in enumerate(found) if k not in (i, j)] + [merged])
    return found[0] if found else ""


def _doubled(truth_table: str, n: int) -> tuple[list[TemplateToken], list[int]] | None:
    """A symmetric table with every input used: one cascade over the doubled count.

    Each run adds its bit twice to the second register, and the cascade jumps
    the doubled count of ones to a leaf.

    The odd sums never occur, so their ``~`` only decrement.
    """
    if len(essential_inputs(truth_table, n)) != n:
        return None
    if (lookup := symmetric_lookup(input_weights(truth_table, n))) is None:
        return None
    run = InputSlot(len(MINSKY_SWAP_PAIR[0]))
    leaves = [_LEAF[bit] for bit in lookup.table]
    cascade = [target for leaf in leaves for target in (leaf, _LEAF["1"])][:-1]
    tokens: list[TemplateToken] = [*_HEADER, "*", *[run] * n, "~" * len(cascade)]
    return tokens, [5, 4 + 1 + 2 * n + len(cascade) + 1, *cascade]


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
    # The leaves of :func:`_cascade`.  Then ``*`` keeps the pointer on the
    # second register for good.
    tokens: list[TemplateToken] = [*_HEADER, "*"]
    targets: list[int | None] = [5, None]
    pos = 5
    ids = subtree_ids(table)
    n = len(ids) - 1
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
            break
        nexts = dict.fromkeys(c for pair in children.values() for c in pair if c > 1)
        new = dict(zip(nexts, _state_values(len(nexts)), strict=True))
        sums = {
            values[node] + 2 * bit: child
            for node, pair in children.items()
            for bit, child in enumerate(pair)
        }
        cascade = max(sums) + 1
        pos += len(run) + cascade
        # The ladder: entries in falling value order, the last falling into
        # input d+1's run; a value-0 child enters at that run itself.
        top = max(new.values(), default=0)
        entry = {0: _LEAF["0"], 1: _LEAF["1"]}
        entry |= {child: pos + top - value + 1 for child, value in new.items()}
        # An unused sum is never reached: its ``~`` only decrements.
        tokens += [run, "~" * cascade, "+" * top]
        targets += [entry[sums[m]] if m in sums else 1 for m in range(cascade)]
        pos += top
        values = new
    end = sum(map(len, tokens)) + 1
    return tokens, [end if t is None else t for t in targets]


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
