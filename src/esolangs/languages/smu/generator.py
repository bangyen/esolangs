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
the way down to its leaf.  ``X`` = ``)(`` and ``Y`` = ``)n`` spell a node as
``(aXbY``: 3 characters a node and a pad.

Equal subtables at one level are one subtree, and a subtree two parents
reach is a macro of its own when that is shorter: defined once, named at
each use.

Where shorter, a state machine walks the inputs, each state a program in a
variable, looping to the input's end (walk.py): two adjacent ones at n=12:
334 -> 172 chars.

Size:
    O(T) worst case.  O(n) steps, one run per input bit.  n=10 parity: 152 chars,
    n=10 and: 152 chars, n=10 random 1847: 1,256 chars. Constants: n=8: 109 chars;
    55n-1 commands.

Decisions:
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
from string import ascii_letters

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.smu.walk import walked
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
#: Delimiter macros: between a node's halves, and after them.
_DELIMITERS = ("X", "Y")
_FIXED = (_SKIP, _NODE, _PAD, *_LEAVES, _FINAL_NODE, _FINAL_PAD, "X)(X", "Y)nY")


#: Macro names end in one of 44 unreserved letters; digits extend them.
_LETTERS = "".join(c for c in ascii_letters if c not in "knmzoXY")


def _name(index: int) -> str:
    """Return the ``index``-th macro name, shortest first."""
    digits, letter = divmod(index, len(_LETTERS))
    return f"{digits or ''}{_LETTERS[letter]}"


def smu(truth_table: str) -> str:
    """Return a Smu program printing ``truth_table``'s row for its input bytes."""
    _validate_truth_table(truth_table)
    tree = _drop_unused(_shared_tree(truth_table))
    return min(filter(None, (tree, walked(truth_table))), key=len)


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
        dead = [
            d for d in _FIXED if counts[d[: d.index(d[-1]) + 1]] == 2 and d in program
        ]
        if not dead:
            return program
        for definition in dead:
            program = program.replace(definition, "", 1)


def _shared_tree(truth_table: str) -> str:
    """The decision tree, a subtree that two parents reach a macro where that pays."""
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    kids: dict[tuple[int, int], tuple[tuple[int, int], ...]] = {}
    leaf: dict[tuple[int, int], str] = {}

    def place(level: int, at: int) -> tuple[int, int]:
        key = (level, ids[level][at])
        if key in kids:
            return key
        if level == n:
            kids[key] = ()
            leaf[key] = "zo"[int(truth_table[at])]
        else:
            zero, one = place(level + 1, 2 * at), place(level + 1, 2 * at + 1)
            kids[key] = (zero,) if zero == one else (zero, one)
        return key

    # Macro names and definitions retain zero-first dependency order.
    root = place(0, 0)
    uses = Counter(child for pair in kids.values() for child in pair)
    shared = sorted((k for k in kids if uses[k] > 1 and kids[k]), key=uses.__getitem__)
    names = {key: _name(index) for index, key in enumerate(reversed(shared))}
    parts = [*_FIXED]
    joint, close = _DELIMITERS
    body: dict[tuple[int, int], str] = {}
    for key, pair in kids.items():  # post-order: children are rendered first
        final = key[0] == n - 1
        if len(pair) == 1:
            body[key] = f"({body[pair[0]]}{')0v' if final else ')m'}"
        elif pair:
            zero, one = (body[child] for child in pair)
            body[key] = f"({zero}{joint}{one}{')0u' if final else close}"
        else:
            body[key] = leaf[key]
        name = names.get(key)
        if name and (uses[key] - 1) * len(body[key]) > (uses[key] + 2) * len(name):
            parts.append(name + body[key] + name)
            body[key] = name
    return "".join([*parts, body[root]])


def smu_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return smu(request.table)
