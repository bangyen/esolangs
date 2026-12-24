"""!dragon!eater!67!loves!eating!children! walk: one loop feeds a state machine.

The start queue holds ``J``, the inputs, then ``X``: as in :mod:`.shared`,
state ``i`` is one hot entry at position ``2i + 1`` of empty ones.  ``J`` starts
as a hot entry an input; each keeps its own on a 1, or drops it, before an empty
one.  While ``J`` holds any, a hot one rotates ``X`` by one, and the hot
position's body builds the next state's queue behind before the old ``X`` goes.

``X`` is left in front, never empty; where the answer is a 1 its hot position
puts an empty queue before it.
"""

from esolangs.generation.machine import Machine, machine, numberings
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.dragon_eater_67_loves_eating_children.descriptor import PAIR

_SLOT = InputSlot(1, PAIR)


def walk_dragon(truth_table: str) -> TemplateLayout | None:
    """Return the walk of ``truth_table``, or None where it needs too many states."""
    if (found := machine(truth_table)) is None:
        return None
    n = len(truth_table).bit_length() - 1
    start, loop = min(
        map(_code, numberings(found)), key=lambda code: sum(map(len, code))
    )
    parts: list[str | InputSlot] = [start + "!" * n + "v!^." * n]
    for _ in range(n):
        parts += [_SLOT, "!"]
    return layout_fragments((*parts, loop))


def _state(index: int) -> str:
    """Fill the empty front queue as state ``index``'s."""
    return "v!v!^" + "!" * (2 * index + 1) + ".^"


def _code(found: Machine) -> tuple[str, str]:
    """Return what comes before the markers, inside ``J``, and what comes after."""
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
    start = "!" + _state(found.start) + "!.v"
    loop = "^[v[,^.v.^.v],^.v" + _scan(bodies) + "^,]"
    return start, (loop + ",v" + _scan(answers) + "^.").replace("v^", "")


def _scan(bodies: dict[int, str]) -> str:
    """Try each position in turn; the hot one's body leaves no hot entry."""
    return ".".join(bodies.get(at, "") for at in range(max(bodies, default=0) + 1))
