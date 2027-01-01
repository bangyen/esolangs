"""INTERCAL Boolean generator: the table as sixteen-row words.

The last five inputs select a bit of each pair of words, the five before them one
of 32 such bits mingled together, and so on (:func:`_words`); a constant subtree
is its answer and two literals mingled one literal.  A mask reads two inputs a
select, and a statement's select is not grouped
([ablations.paired_masks_20261228]).  The same words with each repeated subtree
defined once in a variable are raced ([ablations.literal_folding_20261227]), and
so are both with the masks taken five inputs from the first, the last read in
READ OUT, one statement fewer (:func:`_inlined`).  Two more programs
are raced against them: a table
symmetric in its essential inputs reads the answer off how many are set
(:func:`_counted`), and where few states read the inputs one at a time an array
holds the moves (:func:`_walked`).

Size:
    O(T) for dense tables;
    n=8 zero: 65 chars; n=10 parity: 158 chars,
    n=10 random 1847: 952 chars.

Decisions:
    Inputs remain in physical order.
    One ``WRITE IN`` first reads every input, a line ``ZERO`` or ``ONE`` each:
    the page's input is "WRITE IN (input, using digits spelled out as words)".
    A statement that only set a variable from an input is dropped and the
    input read into that variable (:func:`_read_in`).
    READ OUT shows the answer ``a`` as ``#0$"'a'$#1"``, 1 or 5: ``I`` for 0 and
    ``V`` for 1, one character each, the shortest READ OUT prints; a constant
    writes ``#1`` or ``#5``, the rest pay 10 characters around the answer's text.
    "There is no operator precedence in INTERCAL; operators must be grouped"
    (the page), so every operand holding an operator is grouped, each group in
    the other mark than the one around it (2026-12-31: 2 characters more a
    program than the right-reduced ``#0$'a'$#1``).  One operator cannot print
    I/V: on ``a=0`` a mingle with a literal is even or gives 1 and 3, and a
    select gives 0; a unary operator on the answer keeps 0 at 0.
    Three statements have one polite, the least of the page's 1/3 to 1/5.
    ``balance=True`` packs short statements into shared rows
    ([ablations.balance_packed_rows]).
"""

import re
from collections.abc import Iterator, Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, symmetric_outputs
from esolangs.generation.machine import Machine, machine, stays
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
    layout_tokens,
)
from esolangs.generation.wrap import balance_score
from esolangs.languages.intercal import descriptor

#: The routes build each input as a slot, the constant ``#0`` or ``#1``;
#: :func:`_read_in` makes each one a variable ``WRITE IN`` reads.
_MESH = "#"
_WIDE = (_MESH + descriptor.PAIR[0], _MESH + descriptor.PAIR[1])
_INPUT = InputSlot(2, _WIDE)
#: The answer ``a`` is shown as ``#0$"'a'$#1"``: ``'a'$#1`` is 1 or 3, and mingled
#: under ``#0`` its bits go to the even places, 1 or 5, ``I`` and ``V``: one
#: width, so the output's shape does not reveal it.  A constant table writes it whole.
_SHOWN = {"0": 1, "1": 5}
#: The answer sits in sparks inside the rabbit-ears: "operators must be grouped"
#: (the page), each group in the other mark than the one around it.
_BEFORE, _AFTER = '#0$"', '$#1"'
_OTHER = {None: "'", "'": '"', '"': "'"}
type _Statement = str | tuple[TemplateToken, ...]


def intercal(truth_table: str, width: int | None = None) -> str:
    """Return a polite C-INTERCAL template computing ``truth_table``.

    A ``width`` breaks over-wide statements between tokens.
    """
    return _layout(truth_table, width).source


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    """Return the shortest of the words, the counted select and the walk."""
    n = _validate_truth_table(truth_table)
    if (answer := constant_output(truth_table)) is not None:
        # [ablations.constant_table_audit_20261101]: all setters overwrite .1.
        shown = f"READ OUT #{_SHOWN[answer]}"
        best = _read_in(_polite([*[(".1 <- ", _INPUT)] * n, shown, "GIVE UP"]))
    else:
        kept = essential_inputs(truth_table, n)
        table = read_at(truth_table, kept, n)
        forms = [_words(table, n, kept)]
        if _SHARED:
            forms.append(_words(table, n, kept, shared=True))
        if (counted := _counted(table, n, kept)) is not None:
            forms.append(counted)
        if (found := machine(table)) is not None:
            forms.append(_walked(found, n, kept))
        if _INLINE:
            forms.extend(
                inlined
                for shared in (False, True)[: 1 + _SHARED]
                if (inlined := _inlined(table, n, kept, shared=shared)) is not None
            )
        best = min(map(_read_in, forms), key=lambda form: len(form.source))
    return best if width is None else _wrap_layout(best, width)


#: A setter statement: the variable a slot only sets, which ``WRITE IN`` reads.
_SETTER = re.compile(r"(?:PLEASE|DO) (\.\d+) ?<- ?\0(\d+)\0")


def _read_in(layout: TemplateLayout) -> TemplateLayout:
    """Read every slot's input with one ``WRITE IN`` first, in slot order.

    The page's input is "WRITE IN (input, using digits spelled out as words)",
    so each input is a line ``ZERO`` or ``ONE``.  A statement that only sets a
    variable from a slot is dropped and the input read into that variable;
    every other slot becomes a onespot variable of its own, the least numbers
    the program leaves free.  Politeness is marked anew.
    """
    # n >= 1, and a table that is not constant has an input its answer reads.
    assert layout.spans
    marked, last = [], 0
    for i, (start, end) in enumerate(layout.spans):
        marked.append(f"{layout.source[last:start]}\0{i}\0")
        last = end
    text = "".join(marked) + layout.source[last:]
    used = {int(number) for number in re.findall(r"\.(\d+)", text)}
    free = (k for k in range(1, 65536) if k not in used)
    names: dict[int, str] = {}
    statements: list[str] = []
    for line in text.split("\n"):
        if setter := _SETTER.fullmatch(line):
            names[int(setter[2])] = setter[1]
        else:
            statements.append(re.sub(r"^(?:PLEASE|DO) ", "", line))
    for i in range(len(layout.spans)):
        names.setdefault(i, f".{next(free)}")
    reads = "WRITE IN " + "+".join(names[i] for i in range(len(layout.spans)))
    return _polite(
        [
            reads,
            *(
                re.sub("\0(\\d+)\0", lambda slot: names[int(slot[1])], statement)
                for statement in statements
            ),
        ]
    )


#: Repeated subtrees go into variables, raced against the words without them.
_SHARED = True
#: The last mask read in READ OUT, raced against the words with it a statement.
_INLINE = True

#: A mask: a literal, variable or input, ``(op, left, right)`` or ``(op, operand)``.
type _Mask = str | InputSlot | _Binary | tuple[str, _Binary]
type _Binary = tuple[str, _Mask, _Mask]
type _Groups = list[Sequence[int]]


def _words(
    table: str, n: int, kept: Sequence[int], *, shared: bool = False
) -> TemplateLayout:
    """Select the answer's bit from every 32 rows, then one of 32 answers, and so on.

    ``table`` is over the inputs in ``kept``; an ignored one is set aside.  Each
    five of the others, from the last back, set one bit of the mask ``:number``
    (:func:`_masked`).  A ``shared`` subtree that repeats is defined once
    (:func:`_shared`).
    """
    groups = [kept[max(0, end - 5) : end] for end in range(len(kept), 0, -5)]
    statements, _ = _masked(n, groups, inline=False)
    defined, text, quote = _read(table, n, kept, groups, shared=shared)
    shown = f"READ OUT {_BEFORE}{quote}{text}{quote}{_AFTER}"
    return _polite([*statements, *defined, shown, "GIVE UP"])


def _inlined(
    table: str, n: int, kept: Sequence[int], *, shared: bool = False
) -> TemplateLayout | None:
    """Return the words, masks of five inputs from the first, the last in READ OUT.

    The last mask, of the last inputs, is used once, so READ OUT selects by its
    expression and the program has one statement fewer.  None if there is one
    mask, if an ignored input lies after the last mask's first input, or if the
    root is a constant.
    """
    groups = [kept[at : at + 5] for at in range(0, len(kept), 5)]
    last = groups[-1][0]
    if len(groups) < 2 or any(slot > last and slot not in kept for slot in range(n)):
        return None
    statements, masks = _masked(n, groups, inline=True)
    defined, text, quote = _read(table, n, kept, groups, shared=shared)
    tail = f"~:{len(groups)}"
    if not text.endswith(tail):
        return None
    mask = _operand(masks[-1], quote or '"')
    shown = (
        f"READ OUT {_BEFORE}{quote}",
        text.removesuffix(tail),
        "~",
        *mask,
        quote + _AFTER,
    )
    return _polite([*statements, *defined, shown, "GIVE UP"])


def _masked(
    n: int, groups: _Groups, *, inline: bool
) -> tuple[list[_Statement], list[_Binary]]:
    """Return the statements that read the inputs, and each group's mask.

    ``groups[j]`` builds ``:j+1`` (:func:`_stage`), in a statement after its last
    input; an ``inline`` last one has no statement.  Two inputs next to each
    other share a select, but for the fifth.  An ignored input inside a group
    splits its statement there.  A statement's select is not grouped.
    """
    places = {
        slot: (number, at)
        for number, group in enumerate(groups, 1)
        for at, slot in enumerate(group)
    }
    statements: list[_Statement] = []
    masks: dict[int, _Binary] = {}
    mask: _Binary | str = "#1"
    number = slot = 0
    while slot < n:
        if slot not in places:
            if isinstance(mask, tuple):
                statements.append((f":{number}<-", *_expression(mask, None)))
                mask = f":{number}"
            statements.append((".1<-", _INPUT))
            slot += 1
            continue
        number, at = places[slot]
        group = groups[number - 1]
        paired = at + 1 < min(len(group), 4) and group[at + 1] == slot + 1
        mask = _stage(mask, at, paired=paired)
        slot += 1 + paired
        if slot > group[-1]:
            masks[number], mask = mask, "#1"
            if not (inline and number == len(groups)):
                body = _expression(masks[number], None)
                statements.append((f":{number}<-", *body))
    return statements, [masks[number] for number in range(1, len(groups) + 1)]


def _stage(mask: _Binary | str, at: int, *, paired: bool) -> _Binary:
    """Return ``mask`` read one more input, the ``at``-th of its group, or two.

    ``mask$#0`` moves its bit from ``i`` to ``2i+1``; the unary XOR of
    ``#2^2^at-1$input`` takes one place below it off on a 1.  The fifth input
    would need bit 31, so the unary OR of ``#65534$'#1$input'`` takes one off
    on a 0.  ``paired``: in ``#255$'a$b'`` the pair sits at bits 2 and 0 under
    ones, so its unary XOR takes ``2a+b`` of the places below 3 off, and
    ``'mask$#0'$#0`` puts the bit at ``4i+3``: the place two stages give.  The
    first pair selects ``#8`` by it, with ``#3`` for ``#255``.
    """
    if paired:
        first = mask == "#1"
        pair = ("?", ("$", "#3" if first else "#255", ("$", _INPUT, _INPUT)))
        return ("~", "#8" if first else ("$", ("$", mask, "#0"), "#0"), pair)
    if at == 4:
        change: _Mask = ("V", ("$", "#65534", ("$", "#1", _INPUT)))
    else:
        change = ("?", ("$", f"#{(1 << (1 << at)) - 1}", _INPUT))
    return ("~", ("$", mask, "#0"), change)


def _operand(mask: _Mask, quote: str | None) -> list[TemplateToken]:
    """Return ``mask`` as an operand inside ``quote``: grouped by the other mark."""
    if not isinstance(mask, tuple):
        return [mask]
    mark = _OTHER[quote]
    if len(mask) == 2:
        return [mark, mask[0], *_expression(mask[1], mark), mark]
    return [mark, *_expression(mask, mark), mark]


def _expression(mask: _Binary, quote: str | None) -> list[TemplateToken]:
    """Return a binary ``mask`` ungrouped, its operands inside ``quote``."""
    op, left, right = mask
    return [*_operand(left, quote), op, *_operand(right, quote)]


def _read(
    table: str, n: int, kept: Sequence[int], groups: _Groups, *, shared: bool
) -> tuple[list[str], str, str]:
    """Return the shared definitions, the select tree's text and its quote.

    ``groups[0]`` selects among the answers, each next group among those
    selects; a group's inputs are a number, the first the highest, and its
    fifth input's place is flipped (:func:`_stage`).
    """
    position = {slot: at for at, slot in enumerate(kept)}
    m = len(kept)

    def number(row: int, group: Sequence[int]) -> int:
        value = 0
        for slot in group:
            value = 2 * value + (row >> (m - 1 - position[slot]) & 1)
        return value ^ (len(group) == 5)

    built: dict[str, _Node] = {}
    span = 1 << len(groups[0])
    leaves: dict[tuple[int, ...], list[str]] = {}
    for row in range(1 << m):
        key = tuple(number(row, group) for group in groups[1:])
        leaves.setdefault(key, [""] * span)[number(row, groups[0])] = table[row]
    nodes: dict[tuple[int, ...], _Node] = {}
    for key, bits in leaves.items():
        halves = [bits] if span < 32 else [bits[::2], bits[1::2]]
        literals = [_literal(int("".join(half), 2), len(half), 16) for half in halves]
        nodes[key] = _selected(literals, 1, built)
    for level, group in enumerate(groups[1:], 2):
        kids: dict[tuple[int, ...], list[_Node]] = {}
        for key, node in nodes.items():
            kids.setdefault(key[1:], [node] * (1 << len(group)))[key[0]] = node
        nodes = {key: _selected(below, level, built) for key, below in kids.items()}
    root = nodes[()]
    # The root sits in sparks inside _BEFORE's rabbit-ears.
    quote = _OTHER['"'] if root.depth else ""
    names: dict[_Node, str] = {}
    defined: list[str] = []
    if shared:
        names, defined = _shared(root, [*built.values()], n, len(groups))
    return defined, root.spelled(names, quote or '"'), quote


class _Node:
    """A subtree of the words: its text, quote depth, value if a literal, and kids.

    ``text`` keys equal subtrees and gives the length; its marks go by depth, and
    :meth:`spelled` emits the marks by nesting.  ``const`` is the answer every row
    under it gives, None if they differ, and ``width`` the bits its value may take.
    """

    __slots__ = ("const", "depth", "kids", "literal", "number", "text", "width")

    def __init__(
        self,
        text: str,
        depth: int,
        width: int,
        *,
        literal: int | None = None,
        const: int | None = None,
        kids: tuple["_Node", ...] = (),
        number: int = 0,
    ) -> None:
        self.text, self.depth, self.width = text, depth, width
        self.literal, self.const, self.kids, self.number = literal, const, kids, number

    def grouped(self) -> str:
        """Return the text as an operand: quoted, which alternate by depth."""
        quote = "'\""[self.depth % 2] if self.depth else ""
        return f"{quote}{self.text}{quote}"

    def spelled(self, names: dict["_Node", str], outer: str | None) -> str:
        """Return the text inside the mark ``outer``, each named subtree by its name.

        A kid is grouped in the other mark, so no group opens in its own mark.
        """
        if not self.kids:
            return self.text
        mark = _OTHER[outer]

        def part(kid: _Node) -> str:
            if kid in names:
                return names[kid]
            if not kid.depth:
                return kid.text
            return f"{mark}{kid.spelled(names, mark)}{mark}"

        if self.number:
            return f"{part(self.kids[0])}~:{self.number}"
        return f"{part(self.kids[0])}${part(self.kids[1])}"


def _literal(value: int, bits: int, width: int) -> _Node:
    """Return the literal ``#value`` of ``bits`` answers; all 0 or all 1 is constant."""
    const = 0 if value == 0 else 1 if value == (1 << bits) - 1 else None
    return _Node(f"#{value}", 0, width, literal=value, const=const)


def _mingle(high: int, low: int) -> int:
    """Return the page's ``high$low``: ``high``'s bits at the odd places."""
    value = 0
    for at in range(16):
        value |= (high >> at & 1) << (2 * at + 1) | (low >> at & 1) << (2 * at)
    return value


def _selected(nodes: list[_Node], number: int, built: dict[str, _Node]) -> _Node:
    """Mingle ``nodes``, the highest place first, and select one by ``:number``.

    A constant subtree is the literal ``#0`` or ``#1``, and a mingle of two
    literals that fits 16 bits one literal.  ``built`` holds every other
    subtree by its text, so a repeated one is one node.
    """
    consts = {node.const for node in nodes}
    if len(consts) == 1 and (const := consts.pop()) is not None:
        return _Node(f"#{const}", 0, 1, literal=const, const=const)
    while half := len(nodes) // 2:
        paired = []
        for odd, even in zip(nodes[:half], nodes[half:], strict=True):
            const = odd.const if odd.const == even.const else None
            if odd.literal is not None and even.literal is not None:
                value = _mingle(odd.literal, even.literal)
                if value <= 65535:
                    paired.append(_Node(f"#{value}", 0, 1, literal=value, const=const))
                    continue
            text = f"{odd.grouped()}${even.grouped()}"
            paired.append(
                built.setdefault(
                    text,
                    _Node(
                        text,
                        max(odd.depth, even.depth) + 1,
                        2 * max(odd.width, even.width),
                        const=const,
                        kids=(odd, even),
                    ),
                )
            )
        nodes = paired
    node = nodes[0]
    text = f"{node.grouped()}~:{number}"
    return built.setdefault(
        text, _Node(text, node.depth + 1, 1, kids=(node,), number=number)
    )


def _shared(
    root: _Node, nodes: list[_Node], n: int, masks: int
) -> tuple[dict[_Node, str], list[str]]:
    """Name the repeated subtrees, greedy by the characters each saves.

    ``nodes`` come children first.  A subtree is a candidate while it repeats
    and no named one lies under it; a name costs its statement and 4 more for
    the PLEASE it may add.  At most ``n`` are named, so the variables and
    statements stay O(n).  A name is ``.j``, or ``:j`` over 16 bits, after the
    masks ``:1`` to ``:masks``; each is defined before the subtrees that use it.
    """
    names: dict[_Node, str] = {}
    chosen: list[_Node] = []
    var, wide = 2, masks + 1
    while len(chosen) < n:
        count = dict.fromkeys(nodes, 0)
        count[root] = 1
        for node in reversed(nodes):
            weight = 1 if node in names else count[node]
            for kid in node.kids:
                if kid in count and kid not in names:
                    count[kid] += weight
        under: set[_Node] = set()
        for node in nodes:
            if node in names or any(kid in under for kid in node.kids):
                under.add(node)
        best: tuple[int, _Node, str] | None = None
        for node in nodes:
            if node is root or node in under or not count[node]:
                continue
            name = f":{wide}" if node.width > 16 else f".{var}"
            quoted = len(node.text) + 2
            save = count[node] * (quoted - len(name)) - (
                len("DO <-") + len(name) + len(node.text) + 1
            )
            if best is None or save > best[0]:
                best = (save, node, name)
        if best is None or best[0] <= 4:
            break
        _, node, name = best
        names[node] = name
        chosen.append(node)
        if name[0] == ":":
            wide += 1
        else:
            var += 1
    defined = [f"{names[node]}<-{_unnamed(node, names)}" for node in reversed(chosen)]
    return names, defined


def _unnamed(node: _Node, names: dict[_Node, str]) -> str:
    """Return ``node``'s own text, the named subtrees under it by name."""
    return node.spelled(
        {other: name for other, name in names.items() if other is not node}, None
    )


def _walked(found: Machine, n: int, kept: Sequence[int]) -> TemplateLayout:
    """Return a statement an input that looks the next state up in an array.

    A state's code is odd exactly where it answers 1, and ``,1`` is indexed
    by the code mingled with the bit.  An ignored input is set aside in ``.2``.
    """
    codes = [2 * state + 2 - bool(bit) for state, bit in enumerate(found.answers)]
    entries = [
        (int(f"{codes[state]:b}", 4) << 1 | bit, codes[to])
        for bit, moves in enumerate(stays(found))
        for state, to in enumerate(moves)
    ]
    statements: list[_Statement] = [
        f",1<-#{max(entries)[0]}",
        *(f",1SUB#{index}<-#{code}" for index, code in entries),
        f".1<-#{codes[found.start]}",
    ]
    step = ('.1<-,1SUB".1$', _INPUT, '"')
    statements += [step if i in kept else (".2<-", _INPUT) for i in range(n)]
    shown = f"READ OUT {_BEFORE}'.1~#1'{_AFTER}"
    return _polite([*statements, shown, "GIVE UP"])


#: A mingle tree: a leaf, or its two kids.
type _Tree = TemplateToken | tuple[_Tree, _Tree]


def _mingled(
    leaves: Sequence[TemplateToken],
) -> tuple[list[TemplateToken], list[int], list[TemplateToken]]:
    """Mingle ``leaves`` in a balanced tree.

    Returns the tokens, each leaf's bit in the value, and the tokens quoted
    as an operand.  Each group is in the other mark than the one around it.
    """
    # A node: a leaf or its two kids, and each leaf's bit in its value.
    nodes: list[tuple[_Tree, list[int]]] = [(leaf, [0]) for leaf in leaves]

    def spelled(tree: _Tree, outer: str | None) -> list[TemplateToken]:
        if not isinstance(tree, tuple):
            return [tree]
        mark = _OTHER[outer]
        return [*grouped(tree[0], mark), "$", *grouped(tree[1], mark)]

    def grouped(tree: _Tree, mark: str) -> list[TemplateToken]:
        if not isinstance(tree, tuple):
            return [tree]
        return [mark, *spelled(tree, mark), mark]

    while len(nodes) > 1:
        paired: list[tuple[_Tree, list[int]]] = []
        for left, right in zip(nodes[::2], nodes[1::2], strict=False):
            bits = [2 * bit + 1 for bit in left[1]] + [2 * bit for bit in right[1]]
            paired.append(((left[0], right[0]), bits))
        nodes = paired + nodes[len(nodes) & ~1 :]
    root, bits = nodes[0]
    return spelled(root, None), bits, grouped(root, _OTHER[None])


def _counted(table: str, n: int, kept: Sequence[int]) -> TemplateLayout | None:
    """Pack the set inputs with a select and read the answer off their count.

    ``table`` is over the inputs in ``kept``; None unless it is symmetric.  The
    inputs and a ``#1`` mingle into one 16-bit word, in a tree so no operand
    passes 16 bits; a select by a mask drops the ignored ones.  ``w~w`` packs
    the ones low, and the unary XOR of that, each bit against its neighbour,
    keeps the last of them and bit 15, so selecting a constant by it reads the
    bit at the count.  Bit 15 must stay clear: at most 14 inputs count.
    """
    answers = symmetric_outputs(table, len(kept))
    if answers is None or n > 15 or len(kept) > 14:
        return None
    inputs: list[TemplateToken] = [_INPUT] * n
    word, bits, grouped = _mingled([*inputs, "#1"])
    if len(kept) < n:
        mask = sum(1 << bits[slot] for slot in (*kept, n))
        word = [*grouped, f"~#{mask}"]
    return _polite(
        [
            (".1 <- ", *word),
            f"READ OUT {_BEFORE}'#{int(answers[::-1], 2)}~\"?'.1~.1'\"'{_AFTER}",
            "GIVE UP",
        ]
    )


_TOKEN = re.compile(r"[A-Z]+|[.,;#][0-9]+|<-|@+|[0-9]+|[^\s]")


def _intercal_tokens(program: str) -> list[str]:
    """Return whole keywords, decimal operands, and expression punctuation."""
    return _TOKEN.findall(program)


def balance_intercal(default: TemplateLayout) -> TemplateLayout:
    """Return the lowest-``balance_score`` of four packed wraps of ``default``.

    Statements are token-wrapped (:func:`_wrap_layout`), then consecutive
    lines share a row up to the width: a line break is a token boundary
    and a statement starts at ``DO`` or ``PLEASE``, so short statements
    no longer cost a row each.  The square width is about 1.2-1.3 times
    ``sqrt(2 * characters)``; wraps at 1.1, 1.2, 1.3 and 1.4 times it stay within
    7% of the best width on the measured tables (see
    [ablations.balance_packed_rows]).
    """
    root = (2 * len(default.source)) ** 0.5
    candidates = []
    for scale in (1.1, 1.2, 1.3, 1.4):
        width = max(1, round(root * scale))
        wrapped = _wrap_layout(default, width)
        candidates.append(
            TemplateLayout(
                _pack_rows(wrapped.source, width), wrapped.spans, wrapped.setters
            )
        )
    return min(candidates, key=lambda candidate: balance_score(candidate.source))


def _pack_rows(program: str, width: int) -> str:
    """Join consecutive lines with a space while a row fits ``width``."""
    rows: list[str] = []
    for line in program.splitlines():
        if rows and len(rows[-1]) + 1 + len(line) <= width:
            rows[-1] += " " + line
        else:
            rows.append(line)
    return "\n".join(rows)


def _wrap_layout(program: TemplateLayout, width: int) -> TemplateLayout:
    """Break over-wide statements only at C-INTERCAL token boundaries."""

    def parts() -> Iterator[TemplateToken]:
        for i, line in enumerate(program.lines()):
            if i:
                yield "\n"
            if len(line.source) <= width:
                yield from line.fragments()
                continue
            tokens: list[TemplateToken] = []
            for part in line.fragments():
                # _read_in leaves no slot: every input is read by WRITE IN.
                assert isinstance(part, str)
                tokens.extend(_intercal_tokens(part))
            yield from layout_tokens(
                tokens, width, char=descriptor.TEMPLATE_CHAR
            ).fragments()

    return layout_fragments(parts(), char=descriptor.TEMPLATE_CHAR)


def _polite(statements: list[_Statement]) -> TemplateLayout:
    """Mark one statement in five PLEASE, rounding up."""
    polite = max(1, (len(statements) + 4) // 5)

    def parts() -> Iterator[TemplateToken]:
        for i, statement in enumerate(statements):
            if i:
                yield "\n"
            yield "PLEASE " if i < polite else "DO "
            if isinstance(statement, str):
                yield statement
            else:
                yield from statement

    return layout_fragments(parts(), char=descriptor.TEMPLATE_CHAR)


def intercal_request(request: GenerationRequest) -> str:
    """Emit source through the declared generation request interface."""
    return _layout(request.table, request.width).source


def intercal_balance_request(request: BalanceRequest) -> str:
    """Pack statements into shared rows."""
    return balance_intercal(TemplateLayout(request.text_source(), ())).source
