"""Smu Boolean program generator: a decision tree of runs, one bit per run.

A node ``(c0)(c1)n`` stores its halves under the input bit's own names,
``(+)=(|)=``, and ``()+`` pushes the value of the variable the bit names,
the half to run next.  Bytes arrive low bit first, so the input's value is
the first bit of its byte; seven skip programs ``k`` pushed above the half
drop the byte's other bits, one run each, and ``()`` is the node's own
(empty) output.  A leaf ``z``/``o`` drops its bit and outputs the eight bits
of ``'0'``/``'1'``. The final node or pad pushes six skips, so its
leaf runs on the byte's last bit. A node whose halves are equal, as at an input the
table ignores, is a pad of its one half; a constant subtree is pads all
the way down to its leaf.  Source: 3 characters a node, 2 a pad, once
the delimiter macros pay (below); 5 and 3 otherwise.

``X`` = ``)(``, ``Y`` = ``)n`` and ``W`` = ``)m`` spell a node as ``(aXbY``
and a pad as ``(aW``; each is defined (4 characters) only when it occurs
more than 4 times.

Equal subtables at one level are one subtree, and a subtree two parents
reach is a macro of its own when that is shorter: defined once, named at
each use.

A table symmetric in its essential inputs instead drops one stored answer
a set input (:func:`_counted`): majority at n=12 465 -> 159 chars.

Where shorter, a state machine walks the inputs, each state a program in a
variable (walk.py), a stage an input or looping to the input's end: two
adjacent ones at n=12: 325 -> 169 chars.

Size:
    O(T) worst case; from ten inputs a four-row dictionary caps the source.
    O(n) steps, one run per input bit.  n=10 parity: 146 chars, n=10 and: 146 chars,
    n=10 random 1847: 1,237 chars. Constants: n=8: 106 chars; 55n-1 commands.

Decisions:
    Four-row tokens absorb the two most frequent nonempty gaps
    ([ablations.four_row_dictionary_20261202]).
    Inlining a kept macro never saves: its test only gets easier as its
    uses multiply.

    A constant span is not folded to a padded leaf: the folded text is
    embedded whole at every parent and a folded leaf has no children, so
    it can never be a macro; the pad descent shares one constant subtree
    per level instead, and measures smaller on random tables
    ([ablations.constant_fold]).
"""

import re
from collections import Counter
from functools import cache
from string import ascii_letters

from esolangs.generation.decision import decision_layers
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, symmetric_outputs
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.smu.walk import looped, walked
from esolangs.runtime._program import Program

#: ``k`` drops a run's bit and outputs nothing; ``n`` is a node less its
#: halves, ``m`` a pad; ``z``/``o`` print ``'0'`` (0x30), ``'1'`` (0x31) low bit first.
_SKIP = "k((())=())k"
_NODE = "n(+)=(|)=()+kkkkkkk()n"
_PAD = "m(+)=(+)()+(|)=()+kkkkkkk()m"
# A leaf is terminal, so its discarded input may overwrite the empty name.
# Skip runs retain their nonempty target: another program follows them.
_LEAVES = ("z()=(||||++||)z", "o()=(+|||++||)o")
# Leading zero keeps these names outside the shared-subtree allocator.
_FINAL_NODE = "0u(+)=(|)=()+kkkkkk()0u"
_FINAL_PAD = "0v(+)=(+)()+(|)=()+kkkkkk()0v"
_MACROS = _SKIP + _NODE + _PAD + "".join(_LEAVES) + _FINAL_NODE + _FINAL_PAD
_FIXED = (_SKIP, _NODE, _PAD, *_LEAVES, _FINAL_NODE, _FINAL_PAD)

#: Delimiter macros, each defined only where its uses pay the 4 characters.
_DELIMS = {"X": "X)(X", "Y": "Y)nY", "W": "W)mW"}


#: Macro names end in one of 44 unreserved letters; digits extend them.
_LETTERS = "".join(c for c in ascii_letters if c not in "knmzoXYW")


def _name(index: int) -> str:
    """Return the ``index``-th macro name, shortest first."""
    digits, letter = divmod(index, len(_LETTERS))
    return f"{digits or ''}{_LETTERS[letter]}"


# Each dictionary token includes the parentheses around its four-row subtree.
# The remaining gap after block i is h copies of "n)" then h opens, where
# h counts trailing zeroes in i+1. Absorb the two common nonempty gaps.
_PACKED_PRELUDE = "".join(
    "0" + c if c in "knzo" else c
    for c in _SKIP + _NODE + _FINAL_NODE + "".join(_LEAVES)
)


@cache
def _packed_frame(n: int) -> tuple[str, tuple[str, ...], str]:
    depth = n - 2
    parts = [_PACKED_PRELUDE]
    for mask in range(16):
        a, b, c, d = ("0" + "zo"[int(bit)] for bit in f"{mask:04b}")
        name = ascii_letters[mask]
        body = f"((({a})({b})0u)(({c})({d})0u)0n)"
        parts.append(name + body + name)
        for height in (1, 2):
            token = ascii_letters[16 * height + mask]
            parts.append(token + name + "0n)" * height + "(" * height + token)

    gaps = ["", "", ""]
    for height in range(3, depth):
        token = ascii_letters[45 + height] if height <= 6 else f"{height}G"
        body = "0n)" * 3 + "(((" if height == 3 else "0n)" + gaps[-1] + "("
        parts.append(token + body + token)
        gaps.append(token)
    parts.append("(" * (depth - 1))
    return "".join(parts), tuple(gaps), "0n" + ")0n" * (depth - 1)


def packed_size(n: int) -> int:
    """Return the four-row dictionary size at n >= 10."""
    start, gaps, end = _packed_frame(n)
    slots = 1 << (n - 2)
    return (
        len(start)
        + slots
        + sum(len(gap) * (slots >> (height + 1)) for height, gap in enumerate(gaps))
        + len(end)
    )


def _packed(table: str, n: int) -> str:
    start, gaps, end = _packed_frame(n)
    parts = [start]
    for offset in range(0, len(table), 4):
        mask = int(table[offset : offset + 4], 2)
        after = offset // 4 + 1
        height = (after & -after).bit_length() - 1 if offset + 4 < len(table) else 0
        if height <= 2:
            parts.append(ascii_letters[16 * height + mask])
        else:
            parts.extend((ascii_letters[mask], gaps[height]))
    parts.append(end)
    return "".join(parts)


def smu(truth_table: str) -> str:
    """Return a Smu program printing ``truth_table``'s row for its input bytes."""
    n = _validate_truth_table(truth_table)
    if (digit_value := constant_output(truth_table)) is not None:
        bit = int(digit_value)
        delimiter = _DELIMS["W"] if n > 5 else ""
        close = "W" if n > 5 else ")m"
        return (
            _SKIP
            + _PAD
            + _FINAL_PAD
            + _LEAVES[bit]
            + delimiter
            + "(" * n
            + "zo"[bit]
            + ")0v"
            + close * (n - 1)
        )
    shared = _drop_unused(_shared_tree(truth_table, n))
    counted = _counted(truth_table, n)
    summed = [
        _summed(lookup, group)
        for lookup in signed_sums(input_weights(truth_table, n))
        for group in (1, 8)
    ]
    shared = min([shared, *([counted] if counted else []), *summed], key=len)
    packed = n >= 10 and packed_size(n) < len(shared)
    best = packed_size(n) if packed else len(shared)
    walks = (walked(truth_table, n, best), looped(truth_table, best))
    stepped = min(filter(None, walks), key=len, default=None)
    if stepped is not None and len(stepped) < best:
        return stepped
    return _packed(truth_table, n) if packed else shared


#: Drop the run's bit, then the first answer of the list named ``=``.
_TAIL = "(())=(=)()+|(())=(=)=()"
#: Drop the run's bit; output the list's first answer and seven fixed bits.
_ANSWER = "(())=(=)()+|(|)=(())=(|||++||)(+)=(|)(+)+"


def _counted(truth_table: str, n: int) -> str | None:
    """Drop one answer from a list for each set input, or None.

    A table symmetric in its essential inputs.  The bit's own name holds
    the program its second run takes: ``+`` drops an answer, ``|`` skips.
    The first run lays the whole schedule on the stack, so a later input's
    program is ``()+()`` and the answers are stored once.
    """
    used = essential_inputs(truth_table, n)
    answers = symmetric_outputs(read_at(truth_table, used, n), len(used))
    if answers is None:
        return None
    stage, idle = "(()+())kkkkkk", "kkkkkkkk"
    later = [stage if i in used else idle for i in range(n - 1, 0, -1)]
    head = _SKIP
    for name, text in (("s", stage), ("j", idle)):
        # A definition spends its text and its name twice.
        if later.count(text) * (len(text) - 1) > len(text) + 2:
            head += name + text + name
            later = [name if item == text else item for item in later]
    schedule = f"(())=({_ANSWER})kkkkk{''.join(later)}()"
    first = "(||)+()" if 0 in used else "(())=(|)(||)+()"
    stored = answers.translate(str.maketrans("01", "|+"))
    return f"{head}({_TAIL})(+)=k(|)=({schedule})(||)=({stored})(=)={first}"


def _summed(lookup: SignedSum, group: int) -> str:
    """Drop each input's weight in answers from a list, as :func:`_counted`.

    A stage binds its bit's program: :data:`_TAIL` once a unit of weight, to
    ``+``, or under a negative weight to ``|``.  A binding that already
    stands is not repeated.  ``u`` is ``group`` units, if that is over one.
    """
    weights, _, answers = lookup
    bound = {"+": "", "|": ""}

    def bind(weight: int) -> str:
        units, rest = divmod(abs(weight), group)
        drop = "(" + ("u" * units + "t" * rest if group > 1 else "t" * units) + ")"
        wanted = {"+": "k", "|": drop} if weight < 0 else {"+": drop, "|": "k"}
        text = "".join(
            f"{program}({name})="
            for name, program in wanted.items()
            if bound[name] != program
        )
        bound.update(wanted)
        return text

    if weights[0]:
        opening, first = bind(weights[0]), "(||)+()"
    else:
        opening, first = "k(|)=", "(())=(|)(||)+()"
        bound["|"] = "k"
    stages = [f"({bind(w)}()+())j" if w else "jkk" for w in weights[1:]]
    head = f"{_SKIP}t{_TAIL}tjkkkkkkj"
    if group > 1:
        head += "u" + "t" * group + "u"
    schedule = f"(())=({_ANSWER})kkkkk{''.join(reversed(stages))}()"
    stored = answers.translate(str.maketrans("01", "|+"))
    return f"{head}{opening}({schedule})(||)=({stored})(=)={first}"


#: A macro name: digits, then one ASCII letter.
_NAME = re.compile(r"\d*[A-Za-z]")


def _drop_unused(program: str) -> str:
    """Remove fixed macro definitions no other text names.

    A table with no inner node never names ``n``, one with no pad ``m``;
    a definition is its name, its body and its name again, so a name seen
    only twice is defined and never expanded.
    """
    while True:
        counts = Counter(_NAME.findall(program))
        dead = [d for d in _FIXED if counts[d[: d.index("(")]] == 2 and d in program]
        if not dead:
            return program
        for definition in dead:
            program = program.replace(definition, "", 1)


def _shared_tree(truth_table: str, n: int) -> str:
    diagram = decision_layers(truth_table)
    kids: dict[tuple[int, int], tuple[tuple[int, int], ...]] = {}
    text: dict[tuple[int, int], str] = {}

    def place(level: int, node: int) -> tuple[int, int]:
        key = (level, node)
        if key in kids:
            return key
        if level == n:
            kids[key] = ()
            text[key] = "zo"[node]
        else:
            low, high = diagram.children[level][node]
            zero, one = place(level + 1, low), place(level + 1, high)
            kids[key] = (zero,) if zero == one else (zero, one)
        return key

    # Macro names and definitions retain zero-first dependency order.
    root = place(0, diagram.root)
    uses = Counter(child for pair in kids.values() for child in pair)
    shared = sorted((k for k in kids if uses[k] > 1 and kids[k]), key=uses.__getitem__)
    names = {key: _name(index) for index, key in enumerate(reversed(shared))}

    def render(delims: str) -> str:
        """The program with the delimiter macros in ``delims`` defined."""
        join, close, pad = (c if c in delims else _DELIMS[c][1:-1] for c in "XYW")
        parts = [_MACROS + "".join(_DELIMS[c] for c in delims)]
        body: dict[tuple[int, int], str] = {}
        for key, pair in kids.items():  # post-order: children are rendered first
            final = key[0] == n - 1
            if len(pair) == 1:
                end = ")0v" if final else pad
                body[key] = f"({body[pair[0]]}{end}"
            elif pair:
                zero, one = (body[child] for child in pair)
                end = ")0u" if final else close
                body[key] = f"({zero}{join}{one}{end}"
            else:
                body[key] = text[key]
            name = names.get(key)
            if name and (uses[key] - 1) * len(body[key]) > (uses[key] + 2) * len(name):
                parts.append(name + body[key] + name)
                body[key] = name
        parts.append(body[root])
        return "".join(parts)

    used = render("XYW")[len(_MACROS) + 12 :]
    return render("".join(c for c in "XYW" if used.count(c) > 4))


def smu_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return smu(request.table)
