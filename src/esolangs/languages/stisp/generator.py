"""Stisp Boolean program generator: an equation a row, a packed lookup or a walk.

The rows name a list of the inputs under one frame: an equation per row that
answers 1, an ignored input a variable, then a variable default.  For AND:

    (1 1)->s[]=1;x->s[]=0;($ $)->s[]

:func:`_lookup` stores the table as nested lists of four-answer atoms, four or
sixteen a list (n=14 random 1847: 10,311 -> 9,231 chars), and
:func:`_walk` gives a state machine an equation a move: contains 01011 at n=12
2,879 -> 252 chars (2026-12-26).

Size:
    O(T): n=4 parity: 88 chars, n=10 random 1847: 1,015 chars.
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


def _select(bits: int, rest: str = "") -> str:
    """Equations picking a list's element by a frame's bits; ``rest`` ends the list."""
    names = "abcd"[: 1 << bits]
    head = _dotted(rest) if rest else f"({' '.join(names)})"
    return "".join(
        f"{head}->s[{','.join(f'{i:0{bits}b}')}]={name};"
        for i, name in enumerate(names)
    )


def _dotted(rest: str) -> str:
    """Return the pattern of four elements before ``rest``."""
    return f"(a . (b . (c . (d . {rest}))))"


#: The fewest inputs that address a list of sixteen atoms.
_WIDE = 6
#: Drop four elements for each unit of a frame's two bits.
_DROP = "x->h[0,0]=x;" + "".join(
    f"{_dotted('x')}->h[{at}]=x{then};"
    for at, then in (("0,1", ""), ("1,0", "->h[0,1]"), ("1,1", "->h[1,0]"))
)


def _lookup(table: str, n: int, *, wide: bool) -> TemplateLayout:
    """Nest lists of atoms of four answers: a frame selects by two inputs.

    An odd input goes first; the atom spells its answers as a list and the last
    two inputs select one.  ``wide`` puts sixteen atoms in a list, whose fours a
    frame drops.
    """
    levels = [1] * (n % 2) + [2] * (n // 2 - 1)
    lists = [*levels[:-2], 4] if wide else levels
    heads = [f"{int(table[at : at + 4], 2):X}" for at in range(0, len(table), 4)]
    for bits in reversed(lists):
        # Only atoms need spaces.
        space = "" if heads[0][0] == "(" else " "
        step = 1 << bits
        heads = [
            f"({space.join(heads[at : at + step])})"
            for at in range(0, len(heads), step)
        ]
    select = _select(2, "e") + _DROP if wide else _select(2)
    masks = "".join(f"{v:X}->m[]=({' '.join(f'{v:04b}')});" for v in range(16))
    tokens: list[TemplateToken] = [select + _select(1) * (n % 2) + masks + heads[0]]
    for at, bits in enumerate(levels):
        drops = wide and at == len(levels) - 2
        tokens += ["->h[" if drops else "->s[", *_inputs(bits, ","), "]"]
    return layout_fragments((*tokens, "->m[]->s[", *_inputs(2, ","), "]"))


#: State names: a lower-case atom would be a variable.
_STATES = ascii_uppercase + "0123456789"


def _walk(table: str, n: int) -> TemplateLayout | None:
    """A state atom at the head, one equation a move and one frame an input.

    A last frame spells the state's answer.
    """
    if (found := machine(table, len(_STATES))) is None:
        return None
    equations = ""
    for bit, half in enumerate(found.moves):
        for state, to in enumerate(half):
            if to is not None:
                equations += f"{_STATES[state]}->s[{bit}]={_STATES[to]};"
    for state, answer in enumerate(found.answers):
        if answer is not None:
            equations += f"{_STATES[state]}->f[]={int(answer)};"
    frames: list[TemplateToken] = ["->s[", _INPUT, "]"] * n
    return layout_fragments((equations + _STATES[found.start], *frames, "->f[]"))


def _layout(table: str) -> TemplateLayout:
    """Return the shortest of the rows, the lookup and the walks."""
    n = _validate_truth_table(table)
    layouts = [_rows(table, n)]
    if len(set(table)) > 1:
        if n > 1:
            layouts.append(_lookup(table, n, wide=False))
        if n >= _WIDE:
            layouts.append(_lookup(table, n, wide=True))
        if (walk := _walk(table, n)) is not None:
            layouts.append(walk)
    return min(layouts, key=lambda layout: len(layout.source))


def stisp(truth_table: str) -> str:
    """Build a Stisp template whose result is ``truth_table[row]``."""
    return _layout(truth_table).source


def stisp_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
