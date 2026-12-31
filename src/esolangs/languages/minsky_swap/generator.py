"""Minsky Swap Boolean program generator: a ``~`` cascade over a sum, or a diagram.

An input is one command, ``*`` for a 0 and ``+`` for a 1, run with the register
pointer on a count and the other register 0 (:class:`_Program`).  Stages add the
inputs' weights and a ``~`` cascade over the sum jumps to one of two leaves
(:func:`_cascade`).  Few weighted sums may decide the table, else the sum is the
row number; a negative weight's stage adds on a 0.

The quasi-reduced diagram races it (:func:`_diagram`): the node sits in the
second register, and its input's ``~`` cascade reaches every (node, bit),
jumping into a ladder that sets the child.

The first two or three inputs may wait until after the jump, so a ``~`` routes
four or eight rows, by their place in one shared sequence of answers, and the
last two pick one of four cascades (:func:`_stacked`).  A constant text of held
rows jumps to its leaf.  A symmetric table with every input used adds each bit
once and jumps a cascade over the count (:func:`_counted`).

A ``width`` switches to RMSN, one command a line (:func:`_rmsn`): there an
input is a jump to line 1 or 2, a register at 0, and the diagram's node picks
the way back.

Size:
    O(T): at most a ``~`` every four rows; n=8 random 1847: 397 chars, n=10
    random 1847: 1,161 chars, n=12 random 1847: 3,663 chars. Constants:
    n=8: 13/16 chars, three/six commands including the dump.

Decisions:
    The one leaf is 2 and the zero leaf 3, independent of T; both halt by a
    ``~`` on the first register, which every route leaves at 0, jumping to a
    last ``*``. The answer is the second register, and that swap leaves the
    register pointer on it. RMSN takes the same leaves and last swap.
"""

from collections.abc import Sequence
from functools import cache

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


#: One command an input: a 0 swaps to the other register, a 1 adds one.
MINSKY_SWAP_PAIR = ("*", "+")

_LEAF = {"1": 2, "0": 3}

#: RMSN's input: a ``decnz`` on a register at 0, so a jump to line 1 (a 0) or 2
#: (a 1).  Nine wide, the narrowest pair the notation has with no blank: the
#: commands are ``inc();`` (6), ``swap();`` (7), ``decnz();`` (8) and
#: ``decnz(N);`` (9 for one digit), and only the last comes in two texts.
_RMSN_PAIR = ("decnz(1);", "decnz(2);")

type _Target = int | str


class _Program:
    """Compact commands, their ``~`` targets, and labels, positions 1-based.

    Line 1 jumps the leaves: ``+*~`` at 2 sets the answer to 1 and halts,
    ``*~`` at 3 halts on the 0 it holds.  The halting ``~`` targets ``"end"``,
    one past the last command, where :func:`_layout` puts the last ``*``.
    """

    def __init__(self, start: _Target | None = "start") -> None:
        self.tokens: list[TemplateToken] = []
        self.targets: list[_Target] = []
        self.labels: dict[str, int] = {}
        self.size = 0
        if start is not None:
            self.emit("~+*~", start, "end")

    def here(self) -> int:
        """The position of the next command."""
        return self.size + 1

    def mark(self, label: str) -> None:
        self.labels[label] = self.here()

    def emit(self, commands: str, *targets: _Target) -> None:
        assert commands.count("~") == len(targets)
        if commands:
            self.tokens.append(commands)
            self.size += len(commands)
        self.targets += targets

    def slot(self) -> None:
        self.tokens.append(InputSlot(1))
        self.size += 1

    def dead(self, count: int) -> None:
        """Inputs no path runs: their commands only hold their place."""
        for _ in range(count):
            self.slot()

    def add(self, weight: int) -> None:
        """Add ``weight`` times the input to the count, the pointer back on it.

        The other register is 0 throughout, so a ``~`` there is a jump; the
        frames are the shortest of a fixed list (language.toml,
        ``one_command_setters_20261229``).  ``+ S ~`` jumps back to its input
        on a 0, which then swaps back and the ``~`` takes the ``+`` off.
        """
        at = self.here()
        if weight == 1:
            self.emit("+")
            self.slot()
            self.emit("~", at + 1)
        elif weight >= 0:
            # A 1 adds one, the ``~`` takes it, ``+``s add the weight; a 0
            # swaps, and the ``~`` jumps to the last swap back.
            self.slot()
            self.emit("~" + "+" * weight + "**", at + weight + 3)
        elif weight == -1:
            # Both ``~`` take a 1 and the ``+`` off; a 0 jumps to the last ``*``.
            self.emit("+")
            self.slot()
            self.emit("~~**", at + 5, at + 5)
        else:
            # A 0 jumps to ``* +... *`` and the last ``*``; a 1 swaps to the
            # 0 and jumps to the last ``*``.
            self.slot()
            self.emit("~*~*" + "+" * -weight + "**", at + 4, at + 6 - weight)

    def done(self) -> tuple[list[TemplateToken], list[int]]:
        end = self.here()
        return self.tokens, [
            t if isinstance(t, int) else end if t == "end" else self.labels[t]
            for t in self.targets
        ]


def minsky_swap(truth_table: str, width: int | None = None) -> str:
    """Return a Minsky Swap template for ``truth_table`` (MSB first).

    Any ``width`` switches to RMSN: whether the compact form fits depends on the
    table, and how an input is set must not.
    """
    return _layout(truth_table, width).source


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if width is not None:
        return _rmsn(truth_table, n)
    if (constant := constant_output(truth_table)) is not None:
        # The jump skips every input, so they need no frame.
        program = _Program(start=None)
        program.emit("*+*~" if constant == "1" else "~", "end")
        program.dead(n)
        tokens, resolved = program.done()
    else:
        routes = [_summed(truth_table, n), _diagram(truth_table)]
        used = essential_inputs(truth_table, n)
        lows = [low for low in (2, 3) if low + 2 <= len(used)]
        routes += [
            _stacked(truth_table, n, used, low, split=split)
            for low in lows
            for split in (False, True)
        ]
        routes += [counted for counted in [_counted(truth_table, n)] if counted]
        tokens, resolved = min(routes, key=lambda route: len(_render(*route).source))
    # Every route halts by a jump one past the end; a last swap there leaves
    # the pointer on the second register, the answer.
    return _render([*tokens, "*"], resolved)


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
    """Return the stages adding each input's weight, then the ``~`` cascade.

    The header's ``~`` jumps to a ``*`` that puts the pointer on the second
    register, the count, for good; an ignored input's stage adds 0.
    """
    program = _Program()
    program.mark("start")
    program.emit("*")
    for weight in weights:
        program.add(weight)
    program.emit("~" * len(table), *[_LEAF[bit] for bit in table])
    return program.done()


def _stacked(
    truth_table: str, n: int, used: list[int], low: int, *, split: bool = False
) -> tuple[list[TemplateToken], list[int]]:
    """Route ``2**low`` rows a ``~``; the first ``low`` used inputs run after it.

    They stand in front, where jump numbers are short, behind a ladder of ``+``
    that a jump of the last cascades enters, the index at 0, at the place of the
    rows' answers in a shared sequence; their stages (weights 1, 2 and 4) add
    the row, and a cascade has a leaf for each answer.  A constant text jumps to
    its leaf instead, so the sequence covers only the others: the shortest of a
    de Bruijn sequence, a walk of every non-constant word, and a greedy
    superstring of 64 texts or fewer.

    The rest add their binary weights to the index.  The last two pick one of
    four cascades, so they need no weight: the first's ``~`` leaves its bit in
    the first register, then the second's, with the index two up, jumps three
    ways off that register and falls into the fourth.  With ``split`` the
    first adds the index's length instead, and the second, as in
    :func:`_diagram`, takes one cascade over the index plus one on a 1 and
    one over the index on a 0, so the pair costs a ``+`` a row of the index
    and no tests (fewer rest inputs: smaller tables).
    """
    held, rest, pair = used[:low], used[low:-2], used[-2:]
    table = read_at(truth_table, used, n)
    count, width = len(rest), 1 << low
    held_weights = (1, 2, 4)[:low]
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
    weights = [1 << k for k in range(count)]
    index = _rest_index("".join(map(codes.__getitem__, columns)), weights)
    sequence = _superstring(
        [chosen[ord(code) - 48][pick] for code in index for pick in range(4)], width
    )
    place = {
        text: sequence.index(text) for col in chosen for text in col if text in sequence
    }
    top = max(place.values(), default=0)

    program = _Program()
    program.dead(held[0])
    ladder = program.here()
    program.emit("+" * top)
    weight_of = dict(zip(held, held_weights, strict=True))
    for at in range(held[0], held[-1] + 1):
        program.add(weight_of.get(at, 0))
    program.emit("~" * len(sequence), *[_LEAF[answer] for answer in sequence])
    program.dead((rest or pair)[0] - held[-1] - 1)
    program.mark("start")
    program.emit("*")
    if rest:
        weight_of = dict(zip(rest, weights, strict=True))
        for at in range(rest[0], pair[0]):
            program.add(weight_of.get(at, 0))

    def entry(code: str, pick: int) -> int:
        text = chosen[ord(code) - 48][pick]
        if text in ("0" * width, "1" * width):
            return _LEAF[text[0]]
        return ladder + top - place[text]

    if split:
        for at in range(pair[0], pair[1]):
            program.add(len(index) if at == pair[0] else 0)
        # The index plus the first's length: its rows, then its rows again.
        doubled = [(code, first) for first in (0, 1) for code in index]
        at = program.here()
        zero = at + len(doubled) + 2
        program.slot()
        program.emit(
            "~" * (len(doubled) + 1),
            zero,
            *[entry(code, first + 2) for code, first in doubled],
        )
        program.emit("*")
        program.emit(
            "~" * len(doubled), *[entry(code, first) for code, first in doubled]
        )
        program.dead(n - 1 - pair[1])
        return program.done()
    # The first of the pair leaves its bit in the first register: a 1 sets
    # it, a 0 jumps to the swap back.  Inputs before the second are never
    # run: a 1 jumps them off the 0 it swapped to, then sets the bit.
    gap = pair[1] - pair[0] - 1
    at = program.here()
    program.slot()
    if gap:
        program.emit("~*~", at + gap + 5, at + gap + 4)
        program.dead(gap)
        program.emit("+*")
    else:
        program.emit("~*+*", at + 4)
    # With the index two up, a 0 of the second tests that bit: a 0 jumps to
    # pick 0, a 1 falls to the second ``~`` on the index, and on to pick 1.
    # A 1 of the second swaps to the bit: a 0 jumps to pick 2, a 1 to pick 3.
    program.emit("++")
    program.slot()
    program.emit("~*~~", "pick 0", "pick 2", "pick 3")

    def cascade(pick: int) -> None:
        program.emit("~" * len(index), *[entry(code, pick) for code in index])

    cascade(1)
    program.dead(n - 1 - pair[1])
    for pick in (0, 2, 3):
        # The two ``~`` take the index's two off; neither ever jumps.
        program.mark(f"pick {pick}")
        program.emit("*~~", 1, 1)
        cascade(pick)
    return program.done()


def _rest_index(coded: str, weights: list[int]) -> str:
    """The rest's column codes by the sum of their binary ``weights``, first 1."""
    count = len(weights)
    entries: dict[int, str] = {}
    for row, code in enumerate(coded):
        bits = [(row >> (count - 1 - k)) & 1 for k in range(count)]
        entries[sum(w * b for w, b in zip(weights, bits, strict=True))] = code
    return "".join(entries[at] for at in range(sum(weights) + 1))


def _superstring(texts: list[str], width: int) -> str:
    """The shortest of three fixed strings holding every non-constant text."""
    need = set(texts) - {"0" * width, "1" * width}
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


def _counted(truth_table: str, n: int) -> tuple[list[TemplateToken], list[int]] | None:
    """A symmetric table with every input used: one cascade over the count."""
    if len(essential_inputs(truth_table, n)) != n:
        return None
    if (lookup := symmetric_lookup(input_weights(truth_table, n))) is None:
        return None
    return _cascade([1] * n, lookup.table)


def _levels(table: str) -> list[dict[int, tuple[int, int]]]:
    """Each level's non-constant nodes, in first-seen order, with their children.

    Ids are :func:`~esolangs.generation.helpers.subtree_ids`'s: 0 and 1 are the
    constants.  The list stops at the first level every path has left.
    """
    ids = subtree_ids(table)
    levels: list[dict[int, tuple[int, int]]] = []
    for d in range(len(ids) - 1):
        below = ids[d + 1]
        children: dict[int, tuple[int, int]] = {}
        for k, node in enumerate(ids[d]):
            if node > 1:
                children.setdefault(node, (below[2 * k], below[2 * k + 1]))
        if not children:
            break
        levels.append(children)
    return levels


def _diagram(table: str) -> tuple[list[TemplateToken], list[int]]:
    """The quasi-reduced diagram, its node held in the second register.

    Level d's nodes hold 0, 1, 2, ...  On a 1 the input adds one and a ``~``
    cascade over the node plus one reaches every node's child; on a 0 it swaps
    to the first register, so the cascade's first ``~`` jumps to a ``*`` and a
    cascade over the node.  Each lands in a ladder of ``+`` that leaves the
    child's value, falling into input d+1; a constant child jumps to its leaf.
    """
    program = _Program()
    program.mark("start")
    program.emit("*")
    levels = _levels(table)
    n = len(table).bit_length() - 1
    values = {node: k for k, node in enumerate(levels[0])}
    for d, children in enumerate(levels):
        nexts = levels[d + 1] if d + 1 < len(levels) else {}
        new = {child: k for k, child in enumerate(nexts)}
        size, top = len(values), max(len(new) - 1, 0)
        at = program.here()
        zero = at + size + 2
        after = zero + size + top + 1

        def entry(child: int, after: int = after, new: dict[int, int] = new) -> int:
            if child < 2:
                return _LEAF[str(child)]
            return after - new[child]

        nodes = [*children]
        program.slot()
        program.emit(
            "~" * (size + 1), zero, *[entry(children[node][1]) for node in nodes]
        )
        program.emit("*")
        program.emit("~" * size, *[entry(children[node][0]) for node in nodes])
        program.emit("+" * top)
        values = new
    program.dead(n - len(levels))
    return program.done()


def _rmsn(table: str, n: int) -> TemplateLayout:
    """RMSN: the diagram again, an input a jump to one of two global lines.

    At an input the pointer is on the first register, at 0, so ``decnz(1);``
    (a 0) or ``decnz(2);`` (a 1) jumps; line 1 jumps on to the 0's cascade,
    and line 2 swaps to the node and falls into the 1's.  Each cascade over
    the node jumps into the ladder of ``inc();`` before the child's input, or
    to a leaf, and the ladder's ``swap();`` falls into that input.  Line 1 is
    also the start, with the node 0, so the start is node 0, whose 0's entry
    is the root's ladder (its 1's is never taken).  Node values are unique
    over the whole diagram, the root 1 and the smaller levels lower, so each
    ladder is as short as its largest value.
    """
    lines: list[TemplateToken] = []
    slot = InputSlot(len(_RMSN_PAIR[0]))
    if (constant := constant_output(table)) is not None:
        # As in the compact form: the jump skips every input.
        end = (4 if constant == "1" else 1) + n + 1
        if constant == "1":
            lines += ["swap();", "inc();", "swap();"]
        lines += [f"decnz({end});", *[slot] * n, "swap();"]
        return layout_tokens(lines, 1)
    levels = _levels(table)
    value = {(0, node): 1 for node in levels[0]}
    for d in sorted(range(1, len(levels)), key=lambda d: len(levels[d])):
        for node in levels[d]:
            value[d, node] = len(value) + 1
    cascade = len(value) + 1  # each cascade's lines, the start's first
    leaf = {1: 3 + cascade, 0: 4 + cascade}  # after the 1's cascade
    zero = 7 + cascade  # the 0's cascade, after its ``swap();``
    line = zero + cascade - 1
    # Level d's ladder ends at its ``swap();``, ``before[d]``, its input after.
    before: dict[int, int] = {}
    tops = [max(value[d, node] for node in levels[d]) for d in range(len(levels))]
    for d in range(len(levels)):
        before[d] = line + tops[d] + 1
        line = before[d] + 1
    end = line + n - len(levels) + 1

    def entry(d: int, child: int) -> int:
        if child < 2:
            return leaf[child]
        return before[d + 1] - value[d + 1, child]

    by_value = sorted(value, key=value.__getitem__)
    root = before[0] - value[0, next(iter(levels[0]))]
    cascades = {
        bit: [
            f"decnz({root if bit == 0 else 1});",
            *(f"decnz({entry(d, levels[d][node][bit])});" for d, node in by_value),
        ]
        for bit in (0, 1)
    }
    lines += [f"decnz({zero - 1});", "swap();", *cascades[1]]
    lines += ["inc();", "swap();", f"decnz({end});"]
    lines += ["swap();", *cascades[0]]
    for d in range(len(levels)):
        lines += ["inc();"] * tops[d] + ["swap();", slot]
    lines += [slot] * (n - len(levels)) + ["swap();"]
    return layout_tokens(lines, 1)


def minsky_swap_setters(template: str, n: int) -> tuple[tuple[str, str], ...]:
    """Return the uniform pair for compact or line-oriented RMSN notation."""
    pair = (
        _RMSN_PAIR if template.startswith(("decnz(", "swap();")) else MINSKY_SWAP_PAIR
    )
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
    """Compare compact source and RMSN."""
    default = request.source
    if not isinstance(default, TemplateLayout):
        raise TypeError("balancing needs a rendered template with slots")
    return min(
        default,
        _layout(request.table, 1),
        key=lambda layout: balance_score(layout.source),
    )
