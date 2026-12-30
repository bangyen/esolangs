"""!dragon!eater!67!loves!eating!children! walk: one loop feeds a state machine.

The start queue holds ``J``, an entry an input, then ``X``: state ``i`` is one
hot entry at position ``2i + 1`` of empty ones.  An entry of ``J`` is hot on a
1.  While ``J`` holds any, a hot one goes empty and rotates ``X`` by one, and
the hot position's body builds the next state's queue behind before the old
``X`` goes.

``X`` is left in front, never empty; where the answer is a 1 its hot position
puts an empty queue before it.  :data:`.chunks.EMPTY_FIRST` then drops X, so
the cursor ends in the front queue, the answer, empty or one empty queue.
"""

from esolangs.generation.machine import machine
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.dragon_eater_67_loves_eating_children.chunks import EMPTY_FIRST
from esolangs.languages.dragon_eater_67_loves_eating_children.descriptor import PAIR

_SLOT = InputSlot(1, PAIR)


def walk_dragon(truth_table: str, n: int) -> TemplateLayout | None:
    """Return the walk of a table that varies, or None past the states tried."""
    if (found := machine(truth_table)) is None:
        return None
    bodies: dict[int, str] = {}
    for bit, half in enumerate(found.moves):
        for state, to in enumerate(half):
            if to is not None:
                bodies[2 * state + 1 - bit] = "[,!^!.." + _state(to) + ".v]"
    # A short queue comes round again, so a 0's hot entry goes as well.
    ones = [state for state, answer in enumerate(found.answers) if answer]
    answers = {
        2 * state + 1: "[,!^!..v]" if state in ones else "[,!]"
        for state in range(max(ones) + 1)
    }
    loop = "^[v[v,^^.v.^.v],^.v" + _scan(bodies) + "^,]"
    return layout_fragments(
        (
            "!" + _state(found.start) + "!.v" + "!" * n,
            *("v!", _SLOT, "^.") * n,
            (loop + ",v" + _scan(answers) + "^.v" + EMPTY_FIRST).replace("v^", ""),
        )
    )


def _state(index: int) -> str:
    """Fill the empty front queue as state ``index``'s."""
    return "v!v!^" + "!" * (2 * index + 1) + ".^"


def _scan(bodies: dict[int, str]) -> str:
    """Try each position in turn; the hot one's body leaves no hot entry."""
    return ".".join(bodies.get(at, "") for at in range(max(bodies, default=0) + 1))
