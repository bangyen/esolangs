"""Stisp Boolean program generator: a decision diagram walked by frames.

The head is a node atom or a pair of child expressions. Each input is one
frame ``->s[b]``; native list-pattern equations select a pair's child,
while named nodes use one or two equations. Leaves ``0`` and ``1`` drain
remaining frames. With three of five inputs ignored:

    (l h)->s[0]=l;(l h)->s[1]=h;4->s[x]=((0 1) (0 1));c->s[x]=c;
    (4 4)->s[$]->s[$]->s[$]->s[$]->s[$]

Through four inputs a list of the inputs under one frame races it: an
equation per minority-answer row of the projected table, an ignored input
a variable, then a variable default. For AND:

    (1 1)->s[]=1;x->s[]=0;($ $)->s[]

Where two inputs interchange, a list of answers by class count races
these (:func:`_counted`): majority at n=12 689 -> 146 chars.  A state
machine races too (:func:`_walk`): longest-run parity at n=12
1,182 -> 498 chars.  Trading two lists reads two numbers' bits in step:
a < b 1,525 -> 182 chars.

A bottom-up cost rule inlines cheap private nodes and names shared ones.
Each literal head carries at most 2n atom bytes, matching the input frames'
16n-bit payload. The diagram writes at most 32n bits before the halt dump.
From six inputs the diagram races a fixed-length lookup. At six and seven
inputs a nested list selects a unary map. Larger tables are one nested list
a prefix, of atoms for 4, 8 or 16 answers, under shared selectors
([ablations.nested_lists_20261220]).

Size:
    Through n = 4, equations for the k <= T/2 minority rows race the
    diagram at (2n + 9)k + 2n + 15 chars (9k + 15 at n = 1).
    From six inputs the fixed lookup length is the attained worst case;
    n=4 parity: 55 chars, n=10 random 1847: 1,015 chars.
    Constants match the input list once: 2n+15 chars (15 at n=1), one rewrite
    plus the halt dump, and at most 8n+8 written bits before the dump.

Decisions:
    Ids repeat only within a level (:func:`subtree_ids`), so equal subtables
    share a node.
"""

from collections import Counter
from string import ascii_uppercase

from esolangs.generation.decision import decision_layers
from esolangs.generation.helpers import (
    _validate_truth_table,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.stisp._packed import NestedLookup, small_lookup
from esolangs.languages.stisp.descriptor import PAIR

#: Each input is one atom, ``0`` or ``1``, inside its frame.
_INPUT = InputSlot(1, PAIR)
#: The drain: under a leaf every remaining frame rewrites to the leaf.
_DRAIN = "c->s[x]=c;"
#: Native list-head selectors precede the variable-head drain.
_CONS = "(l h)->s[0]=l;(l h)->s[1]=h;"
#: A newline is whitespace, legal anywhere but inside an identifier or ``->``.


#: Through this many inputs, equations for the minority answer's rows race
#: the diagram: they win all tables through n = 2, 196 of 254 at n = 3 and
#: 17,344 of 65,534 at n = 4.
_ROW_RULES_TO = 4


def _row_rules(truth_table: str, n: int) -> TemplateLayout:
    """``(row)->s[]=answer`` equations, a variable default, one frame.

    The first matching equation rewrites, so an unlisted row falls to the
    default ``x``, and the frame's removal halts on the answer atom.  An
    ignored input is a variable, so equations cover the projected table.
    """
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    minority = "1" if 2 * table.count("1") <= len(table) else "0"
    default = "10"[minority == "1"]

    def head(row: int) -> str:
        bits = dict(zip(used, f"{row:0{len(used)}b}", strict=True))
        atoms = [bits.get(slot, f"v{slot}") for slot in range(n)]
        return atoms[0] if n == 1 else "(" + " ".join(atoms) + ")"

    equations = "".join(
        f"{head(row)}->s[]={minority};"
        for row, bit in enumerate(table)
        if bit == minority
    )
    slots: tuple[TemplateToken, ...] = (_INPUT,)
    if n > 1:
        slots = ("(", *(_INPUT, " ") * (n - 1), _INPUT, ")")
    return layout_fragments((f"{equations}x->s[]={default};", *slots, "->s[]"))


#: State names past the two that are their answer.
_STATES = ascii_uppercase + "23456789"


#: Read the first list's first input, then trade the lists.
_TRADE = "x->r[(h . t),u]=x->s[h]->r[u,t];x->r[(),()]=x;"


def _walk(truth_table: str, n: int, *, halves: bool = False) -> TemplateLayout | None:
    """A state atom at the head, one equation a move and one frame an input.

    One default a bit, last, covers the most moves: the self-loops or the
    commonest target.  A last frame spells the answer of a state not named
    for it.  Contains 01011 at n=12: 565 -> 186 chars.  With ``halves``, one
    frame holds both halves of the inputs and trades them at each read, for a
    machine that takes them in step.
    """
    if (found := machine(truth_table, len(_STATES))) is None:
        return None
    states = range(len(found.answers))
    names: dict[int, str] = {}
    for digit in "01":
        state = next((s for s in states if found.answers[s] == (digit == "1")), None)
        if state is not None:
            names[state] = digit
    spare = iter(_STATES)
    for state in states:
        names[state] = names.get(state) or next(spare)
    equations = ""
    for bit, half in enumerate(found.moves):
        moves = [(s, to) for s, to in enumerate(half) if to is not None]
        loops = sum(s == to for s, to in moves)
        common, shared = Counter(to for _, to in moves).most_common(1)[0]
        rest = "x" if loops >= shared else names[common]
        # The default covers the self-loops, or the moves to ``common``.
        equations += "".join(
            f"{names[s]}->s[{bit}]={names[to]};"
            for s, to in moves
            if (s != to if rest == "x" else to != common)
        )
        equations += f"x->s[{bit}]={rest};"
    tail = []
    if any(names[s] not in "01" for s in states):
        answers = [(s, int(a)) for s, a in enumerate(found.answers) if a is not None]
        default = Counter(a for _, a in answers).most_common(1)[0][0]
        equations += "".join(
            f"{names[s]}->f[]={a};" for s, a in answers if a != default
        )
        equations += f"x->f[]={default};"
        tail = ["->f[]"]
    frames: list[str | InputSlot] = ["->s[", _INPUT, "]"] * n
    if halves:
        equations += _TRADE
        inputs = ["(", *(_INPUT, " ") * (n // 2 - 1), _INPUT, ")"]
        frames = ["->r[", *inputs, ",", *inputs, "]"]
    return layout_fragments((equations + names[found.start], *frames, *tail))


def stisp(truth_table: str) -> str:
    """Build a Stisp template whose result is ``truth_table[row]``."""
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    plain = _plain_layout(truth_table)
    if constant_output(truth_table) is not None:
        return plain
    lookup = input_weights(truth_table, _validate_truth_table(truth_table))
    counted = list(filter(None, map(_counted, signed_sums(lookup))))
    n = len(lookup.weights)
    counted += filter(None, [_walk(truth_table, n)])
    if n % 2 == 0:
        _, step, *_ = named_orders(range(n))
        paired = read_at(truth_table, step, n)
        counted += filter(None, [_walk(paired, n, halves=True)])
    return min([plain, *counted], key=lambda layout: len(layout.source))


def _counted(counted: SignedSum) -> TemplateLayout | None:
    """Drop its weight in answers from a list for each set input, or None.

    The head is one of :func:`signed_sums`' answers as a list.  A frame leaves
    it on ``0`` and on ``1`` drops its input's weight in answers, one block
    a weight, or the other way about if negative; an ignored input's block
    keeps the list either way.  A last frame takes the first answer left.
    """
    blocks = dict(
        zip(sorted(set(counted.weights)), "sbcdfghijkmnpqruvwz", strict=False)
    )
    if len(blocks) < len(set(counted.weights)):
        return None
    equations = ""
    for weight, block in blocks.items():
        if weight == 0:
            equations += f"x->{block}[y]=x;"
            continue
        names = [f"a{i}" for i in range(abs(weight))]
        cells = "".join(f"({name} . " for name in names) + "t" + ")" * abs(weight)
        keep, drop = "01" if weight > 0 else "10"
        equations += f"x->{block}[{keep}]=x;{cells}->{block}[{drop}]=t;"
    equations += "(a . t)->e[]=a;"
    frames: list[TemplateToken] = []
    for weight in counted.weights:
        frames += [f"->{blocks[weight]}[", _INPUT, "]"]
    head = "(" + " ".join(counted.outputs) + ")"
    return layout_fragments((equations + head, *frames, "->e[]"))


def _plain_layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        head: tuple[TemplateToken, ...] = (_INPUT,)
        if n > 1:
            head = ("(", *(_INPUT, " ") * (n - 1), _INPUT, ")")
        return layout_fragments((f"x->s[]={bit};", *head, "->s[]"))
    diagram = decision_layers(truth_table)
    nodes = {
        node: pair
        for layer in diagram.children
        for node, pair in layer.items()
        if node >= 2
    }
    uses = Counter({diagram.root: 1})
    for lo, hi in nodes.values():
        uses[lo] += 1
        if lo != hi:
            uses[hi] += 1
    heads = {0: "0", 1: "1"}
    payload = {0: 1, 1: 1}
    definitions: dict[int, str] = {}
    named: set[int] = set()
    # Callers are still named when a node is priced, so its original use
    # count is exactly the number of replacements at this bottom-up step.
    for node, (lo, hi) in reversed(list(nodes.items())):
        low, high = heads[lo], heads[hi]
        name = str(node)
        equation = (
            f"{name}->s[x]={low};"
            if lo == hi
            else f"{name}->s[0]={low};{name}->s[1]={high};"
        )
        definitions[node] = equation
        literal = f"({low} {high})"
        size = payload[lo] + payload[hi]
        # Give the head at most the input frames' 16n bits. With D=O(T/n)
        # distinct nodes, each O(n)-character spelling also builds in O(T).
        # [ablations.trick_prototype_20261102_bounded_literals]
        if size <= 2 * n and uses[node] * len(literal) < len(equation) + uses[
            node
        ] * len(name):
            heads[node], payload[node] = literal, size
        else:
            heads[node], payload[node] = name, len(name)
            named.add(node)
    prefix = _CONS if len(named) != len(nodes) else ""
    equations = "".join(definitions[node] for node in nodes if node in named)
    walk = layout_fragments(
        (prefix + equations + _DRAIN + heads[diagram.root], *("->s[", _INPUT, "]") * n)
    )
    if 6 <= n <= 7:
        return min(
            walk, small_lookup(truth_table, n), key=lambda layout: len(layout.source)
        )
    if n >= 8:
        packed = NestedLookup.plan(n)
        if packed.size() < len(walk.source):
            return packed.emit(truth_table)
    if n > _ROW_RULES_TO:
        return walk
    rows = _row_rules(truth_table, n)
    return min(walk, rows, key=lambda layout: len(layout.source))


def stisp_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
