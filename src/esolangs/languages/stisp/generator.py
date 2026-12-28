"""Stisp Boolean program generator: an equation a row, a packed lookup or a walk.

The rows name a list of the inputs under one frame: an equation per row that
answers 1, an ignored input a variable, then a variable default.  For AND:

    (1 1)->s[]=1;x->s[]=0;($ $)->s[]

:func:`_indexed` stores the table as nested lists of four-answer atoms, 2**7
a level, selected by one shared indexer (a random table at 14 inputs: 9,231
chars as lists of four or sixteen with a select per level -> 8,651),
:func:`_five` flattens chunks of 2**9 answers held as five-answer atoms
(that table -> 7,472, 2026-12-27), :func:`_two_rows` holds two rows an atom
as a function of the last input, up to n=9 (random 1847 at n=8: 536 -> 387,
2026-12-28), and :func:`_walk` gives a state machine an equation a move,
catch-alls covering the commonest: contains 01011 at n=12 2,879 -> 252 chars
(2026-12-26) -> 186 with them (2026-12-28).

Size:
    O(T): n=4 parity: 45 chars, n=10 random 1847: 933 chars.
"""

from string import ascii_uppercase

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.stisp.descriptor import PAIR

#: Each input is one atom, ``0`` or ``1``.
_INPUT = InputSlot(1, PAIR)


def _inputs(n: int, space: str) -> list[TemplateToken]:
    """Return ``n`` slots with ``space`` between them."""
    return [_INPUT, *(space, _INPUT) * (n - 1)]


def _rows(table: str, n: int) -> TemplateLayout:
    """``(row)->s[]=1`` equations, a variable default, one frame.

    The first matching equation rewrites, so an unlisted row falls to the
    default ``x``, and the frame's removal halts on the answer atom.
    """
    used = essential_inputs(table, n)

    def head(row: int) -> str:
        bits = dict(zip(used, f"{row:0{len(used)}b}", strict=False))
        atoms = [bits.get(slot, f"v{slot}") for slot in range(n)]
        return atoms[0] if n == 1 else f"({' '.join(atoms)})"

    equations = "".join(
        f"{head(row)}->s[]=1;"
        for row, answer in enumerate(read_at(table, used, n))
        if answer == "1"
    )
    default = "0"
    if (bit := constant_output(table)) is not None:
        equations, default = "", bit
    slots = _inputs(n, " ")
    if n > 1:
        slots = ["(", *slots, ")"]
    return layout_fragments((f"{equations}x->s[]={default};", *slots, "->s[]"))


#: The most inputs a list level takes: a row's rewrites stay O(n * 2**7).
_LEVEL = 7
#: A frame ``->v[(b1 ... bk)]`` drops 2**len(rest) elements for each 1 bit,
#: by doubling in ``u``, then takes the head.
_INDEX = (
    "x->v[(1.r)]=x->u[r]->v[r];x->v[(0.r)]=x->v[r];(a.x)->v[()]=a;"
    "(a.x)->u[()]=x;x->u[(y.r)]=x->u[r]->u[r];"
)


def _indexed(table: str, n: int) -> TemplateLayout:
    """Nest lists of four-answer atoms, 2**7 a level under any remainder.

    One shared indexer selects at every level and in the atom's spelt answers,
    each by a frame holding a list of its inputs.  ``(1.r)`` needs no spaces:
    the page asks for whitespace only between consecutive identifiers.
    """
    top, deep = divmod(n - 2, _LEVEL)[::-1]
    levels = [top] * (top > 0) + [_LEVEL] * deep
    heads = [f"{int(table[at : at + 4], 2):X}" for at in range(0, len(table), 4)]
    for bits in reversed(levels):
        space = "" if heads[0][0] == "(" else " "
        step = 1 << bits
        heads = [
            f"({space.join(heads[at : at + step])})"
            for at in range(0, len(heads), step)
        ]
    masks = "".join(f"{v:X}->m[]=({' '.join(f'{v:04b}')});" for v in range(16))
    tokens: list[TemplateToken] = [_INDEX + masks + heads[0]]
    for bits in levels:
        tokens += ["->v[(", *_inputs(bits, " "), ")]"]
    return layout_fragments((*tokens, "->m[]->v[(", *_inputs(2, " "), ")]"))


#: Five-row atoms: 32 of the page's identifier first characters.
_FIVE = "0123456789ABCDEFGHIJKLMNOPQRSTUV"
#: The inputs a bottom chunk of five-row atoms covers.
_CHUNK = 9
#: ``->f[]`` flattens a chunk: each atom's mask list is appended to the rest.
_FLAT = (
    "(a.x)->f[]=a->m[]->j[x];()->j[x]=x->f[];"
    "(b.y)->j[x]=y->j[x]->c[b];t->c[b]=(b.t);()->f[]=();"
)
#: Module switch for :func:`_five`.
FIVE_ROW_ATOMS = True


def _five(table: str, n: int) -> TemplateLayout | None:
    """Chunks of 2**9 answers as five-row atoms, nested as :func:`_indexed`.

    An atom is one character of ``0-9A-V``.  The shipped levels select a
    chunk, ``->f[]`` flattens its atoms' masks into one list of answers, and
    the indexer takes the last nine inputs' entry (2026-12-27).
    """
    if n <= _CHUNK:
        return None
    top, deep = divmod(n - _CHUNK, _LEVEL)[::-1]
    levels = [top] * (top > 0) + [_LEVEL] * deep
    size = 1 << _CHUNK
    heads, used = [], set()
    for at in range(0, len(table), size):
        chunk = table[at : at + size]
        chunk += "0" * (-len(chunk) % 5)
        atoms = [int(chunk[i : i + 5], 2) for i in range(0, len(chunk), 5)]
        used |= set(atoms)
        heads.append(f"({' '.join(_FIVE[a] for a in atoms)})")
    for bits in reversed(levels):
        step = 1 << bits
        heads = [
            f"({''.join(heads[at : at + step])})" for at in range(0, len(heads), step)
        ]
    masks = "".join(f"{_FIVE[v]}->m[]=({' '.join(f'{v:05b}')});" for v in sorted(used))
    tokens: list[TemplateToken] = [_INDEX + masks + _FLAT + heads[0]]
    for bits in levels:
        tokens += ["->v[(", *_inputs(bits, " "), ")]"]
    return layout_fragments((*tokens, "->f[]->v[(", *_inputs(_CHUNK, " "), ")]"))


#: State names: a lower-case atom would be a variable.
_STATES = ascii_uppercase + "0123456789"
#: Module switch for the walk's catch-all equations.
WALK_CATCH_ALLS = True


def _named(answers: tuple[bool | None, ...]) -> list[list[str]]:
    """Return the state namings tried: letters, and answers where each has one.

    A state named for its answer, ``0`` or ``1``, needs no ``->f[]`` frame.
    """
    count = len(answers)
    namings = [list(_STATES[:count])]
    if not WALK_CATCH_ALLS:
        return namings
    if all(answers.count(bit) <= 1 for bit in (False, True)):
        letters = (name for name in _STATES if name not in "01")
        namings.append(
            [str(int(a)) if a is not None else next(letters) for a in answers]
        )
    return namings


def _moves(moves: tuple[tuple[int | None, ...], ...], names: list[str]) -> str:
    """Return the shortest move equations a fixed list of catch-alls allows.

    Per input bit no catch-all, a self-loop ``x->s[b]=x`` or a fixed target;
    one ``x->s[y]=`` when both bits take the same; for two states named 0 and 1,
    ``x->s[x]=..;x->s[y]=..;`` where it fits.
    """

    def listed(bit: int, catch: int | str | None) -> str:
        return "".join(
            f"{names[state]}->s[{bit}]={names[to]};"
            for state, to in enumerate(moves[bit])
            if to is not None and not (catch == "x" and to == state)
            if catch in (None, "x") or to != catch
        )

    def tail(catch: int | str | None, var: object) -> str:
        if catch is None:
            return ""
        return f"x->s[{var}]={names[catch] if isinstance(catch, int) else 'x'};"

    options: list[int | str | None] = [None]
    if WALK_CATCH_ALLS:
        options += ["x", *range(len(names))]
    found = []
    for zero in options:
        for one in options:
            body = listed(0, zero) + listed(1, one)
            if zero == one and zero is not None:
                found.append(body + tail(zero, "y"))
            else:
                found.append(body + tail(zero, 0) + tail(one, 1))
    if WALK_CATCH_ALLS and sorted(names) == ["0", "1"]:
        at = {bit: names.index(str(bit)) for bit in (0, 1)}
        same = {to for b in (0, 1) if (to := moves[b][at[b]]) is not None}
        other = {to for b in (0, 1) if (to := moves[b][at[1 - b]]) is not None}
        if len(same) <= 1 and len(other) <= 1:
            found.append(
                "".join(f"x->s[x]={names[to]};" for to in same)
                + "".join(f"x->s[y]={names[to]};" for to in other)
            )
    return min(found, key=len)


def _answers(answers: tuple[bool | None, ...], names: list[str]) -> str | None:
    """Return the answer equations, or None where the state names spell them.

    Every answer listed, or the minority's and ``x->f[]=`` the majority.
    """
    if all(
        a is None or name == str(int(a)) for a, name in zip(answers, names, strict=True)
    ):
        return None
    every = "".join(
        f"{name}->f[]={int(a)};"
        for a, name in zip(answers, names, strict=True)
        if a is not None
    )
    if not WALK_CATCH_ALLS:
        return every
    most = answers.count(True) >= answers.count(False)
    few = "".join(
        f"{name}->f[]={int(a)};"
        for a, name in zip(answers, names, strict=True)
        if a is (not most)
    )
    return min(every, few + f"x->f[]={int(most)};", key=len)


def _walk(table: str, n: int) -> TemplateLayout | None:
    """A state atom at the head, one equation a move and one frame an input.

    A last frame spells the state's answer, unless the states are named 0 and
    1 for theirs; catch-all equations cover the commonest move and answer.
    """
    if (found := machine(table, len(_STATES))) is None:
        return None
    best = None
    for names in _named(found.answers):
        equations = _moves(found.moves, names)
        answers = _answers(found.answers, names)
        tail = ["->f[]"] if answers is not None else []
        frames: list[TemplateToken] = ["->s[", _INPUT, "]"] * n
        layout = layout_fragments(
            (equations + (answers or "") + names[found.start], *frames, *tail)
        )
        if best is None or len(layout.source) < len(best.source):
            best = layout
    return best


#: Module switch for :func:`_two_rows`.
TWO_ROW_ATOMS = True
#: A two-row atom by its pair of answers: the last input, its negation, a
#: constant.  ``x->m[x]=1;`` decodes the first two: the atom equals the input.
_PAIRS = {"01": "1", "10": "0"}


def _joined(items: list[str]) -> str:
    """Join atoms and lists, a space only between two identifiers."""
    out = items[0]
    for item in items[1:]:
        space = out[-1] not in "()" and item[0] not in "()"
        out += " " * space + item
    return out


def _two_rows(table: str, n: int) -> TemplateLayout | None:
    """Two-row atoms, a 1-bit function of the last input, under the indexer.

    Identity is spelt ``1`` and negation ``0``, decoded by ``x->m[x]=1;``; the
    more common constant is ``()`` and the other ``O`` or ``Z``.  The first
    n-1 inputs select the atom as :func:`_indexed` does.
    """
    if n < 2:
        return None
    pairs = [table[at : at + 2] for at in range(0, len(table), 2)]
    empty = "00" if pairs.count("00") >= pairs.count("11") else "11"
    names = {**_PAIRS, "00": "Z", "11": "O", empty: "()"}
    used = set(pairs)
    decode = ""
    if used & {"01", "10"}:
        decode += "x->m[x]=1;"
    if "11" in used:
        decode += f"{names['11']}->m[y]=1;"
    if used & {"00", "01", "10"}:
        decode += "x->m[y]=0;"
    top, deep = divmod(n - 1, _LEVEL)[::-1]
    levels = [top] * (top > 0) + [_LEVEL] * deep
    heads = [names[pair] for pair in pairs]
    for bits in reversed(levels):
        step = 1 << bits
        heads = [
            f"({_joined(heads[at : at + step])})" for at in range(0, len(heads), step)
        ]
    tokens: list[TemplateToken] = [_INDEX + decode + heads[0]]
    for bits in levels:
        tokens += ["->v[(", *_inputs(bits, " "), ")]"]
    return layout_fragments((*tokens, "->m[", _INPUT, "]"))


def _layout(table: str) -> TemplateLayout:
    """Return the shortest of the rows, lookups and walks; ties keep the first."""
    n = _validate_truth_table(table)
    layouts = [_rows(table, n)]
    if len(set(table)) > 1:
        if n > 2:
            layouts.append(_indexed(table, n))
        if (walk := _walk(table, n)) is not None:
            layouts.append(walk)
        if FIVE_ROW_ATOMS and (five := _five(table, n)) is not None:
            layouts.append(five)
        if TWO_ROW_ATOMS and (two := _two_rows(table, n)) is not None:
            layouts.append(two)
    return min(layouts, key=lambda layout: len(layout.source))


def stisp(truth_table: str) -> str:
    """Build a Stisp template whose result is ``truth_table[row]``."""
    return _layout(truth_table).source


def stisp_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
