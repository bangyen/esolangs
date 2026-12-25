"""Minsky Swap Boolean program generator: a ``~`` cascade over a sum, or a diagram.

Each input is a uniform ``++``/``**`` run.  Stages add the inputs' weights and a
``~`` a sum jumps to one of two leaves (:func:`_cascade`).  Few weighted sums may
decide the table, else the sum is the row number; a negative weight's stage adds
on a 0.  A narrow ``width`` switches to RMSN, one command per line.

The quasi-reduced diagram races it (:func:`_diagram`): the node sits in the
second register, each input's run adds its bit there, and one cascade per input
jumps to a ladder setting the child (two adjacent ones at n=12: 16,593 -> 216
chars).

The last two or three inputs may wait until after the jump, so a ``~`` routes
four or eight rows, by their place in one de Bruijn sequence of answers
(:func:`_held`; random at n=12: 10,101 -> 4,316 chars).

Size:
    O(T): at most a ``~`` every four rows; n=8 random 1847: 583 chars, n=10
    random 1847: 1,773 chars, n=12 random 1847: 4,316 chars. Constants:
    n=8: 20/23 chars, two/five commands including the dump.

Decisions:
    Leaves target 2 and 3, independent of T. A zero leaf may leave scratch at
    2; the answer is still the second register.
"""

from collections.abc import Sequence

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import constant_output, de_bruijn
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    signed_sum,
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
    if (constant := constant_output(truth_table)) is not None:
        bit = int(constant)
        run = InputSlot(len(MINSKY_SWAP_PAIR[0]))
        # The jump skips every run, so the runs need no separating swaps.
        tokens: list[TemplateToken] = ["*+*~" if bit else "~", *(run,) * n]
        resolved = [2 * n + 2 + 3 * bit]
    else:
        routes = [_summed(truth_table, n), _diagram(truth_table)]
        last = max(essential_inputs(truth_table, n), default=0)
        routes += [_held(truth_table, n, low) for low in (2, 3) if low <= last]
        tokens, resolved = min(routes, key=lambda route: len(_render(*route).source))
    program = _render(tokens, resolved)
    if width is None or grid_width(program.source) <= width:
        return program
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


def _held(truth_table: str, n: int, low: int) -> tuple[list[TemplateToken], list[int]]:
    """Route ``2**low`` rows a ``~``; the last ``low`` inputs run after it.

    A jump of the first cascade leaves the index at 0 and enters a ladder of
    ``+`` at the place of the rows' answers in a shared sequence.  The last
    inputs add their row to it, and a second cascade has a leaf for each answer.
    """
    run = InputSlot(len(MINSKY_SWAP_PAIR[0]))
    ignored = n - 1 - essential_inputs(truth_table, n)[-1]
    table = truth_table[:: 1 << ignored]
    size = 1 << low
    texts = [table[at : at + size] for at in range(0, len(table), size)]
    # A text is a character, so they are a table of the other inputs.
    codes = {text: chr(i) for i, text in enumerate(dict.fromkeys(texts))}
    weights, index = input_weights(
        "".join(map(codes.__getitem__, texts)), n - ignored - low
    )
    sequence = de_bruijn(size)
    place = {code: sequence.index(text) for text, code in codes.items()}
    top = max(place.values())
    # The leaves are those of :func:`_cascade`.
    tokens: list[TemplateToken] = ["~~+*~"]
    targets: list[int | None] = [6, None, None]
    pos = 5

    def stage(weight: int) -> None:
        """Add ``weight`` to the index on a 1."""
        nonlocal pos
        pos += len(run) + (4 + weight if weight else 2)
        tokens.extend([run, "~~", *["*", "+" * weight, "*"] * (weight > 0)])
        targets.extend([pos + 1] * 2)

    for weight in weights:
        stage(weight)
    # The scratch is 0 after a stage: a ``~`` passes the ladder and its cascade.
    tokens += ["~", "+" * top, "*"]
    jump = len(targets)
    targets.append(None)
    ladder = pos + 2
    pos += top + 2
    for place_value in reversed(range(low)):
        stage(1 << place_value)
    answers = sequence[: top + size]
    tokens += ["*", "~" * len(answers)]
    targets += [2 + int(answer) for answer in answers]
    pos += 1 + len(answers)
    targets[jump] = pos + 1
    tokens += ["*", "~" * len(index), *[run] * ignored]
    targets += [ladder + top - place[code] for code in index]
    end = pos + 1 + len(index) + len(run) * ignored + 1
    return tokens, [end if target is None else target for target in targets]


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
    targets: list[int | None] = [6, None, None]
    pos = 6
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
        entry = {0: 2, 1: 3}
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
