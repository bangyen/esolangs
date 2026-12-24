"""!dragon!eater!67!loves!eating!children! walk: one loop feeds a state machine.

The start queue holds ``J``, an entry an input, then ``X``: as in
:mod:`.shared`, state ``i`` is one hot entry at position ``2i + 1`` of empty
ones.  An entry of ``J`` is hot on a 1.  While ``J`` holds any, a hot one goes
empty and rotates ``X`` by one, and the hot position's body builds the next
state's queue behind before the old ``X`` goes.

The entries are all there before the first input, so ``J`` may turn by more
than one between inputs: turned by two, two numbers' bits come in step.

``X`` is left in front, never empty; where the answer is a 1 its hot position
puts an empty queue before it.
"""

from math import isqrt

from esolangs.generation.machine import STATES, Machine, machines, numberings
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.dragon_eater_67_loves_eating_children.descriptor import PAIR

_SLOT = InputSlot(1, PAIR)


def walk_dragon(truth_table: str, beat: int) -> TemplateLayout | None:
    """Return the shortest walk, or None where none can be under ``beat`` chars."""
    n = len(truth_table).bit_length() - 1
    # Each state but the start is built, in 18 and two for each before it: S of
    # them take S * S + 15 * S - 16 characters or more.
    states = isqrt(beat + 73) - 7
    found = [
        (start, _load(order), loop)
        for order, one in machines(truth_table, n, min(STATES, states))
        for start, loop in map(_code, numberings(one))
    ]
    if not found:
        return None
    start, turns, loop = min(
        found, key=lambda code: len(code[0]) + sum(code[1]) + len(code[2])
    )
    parts: list[str | InputSlot] = [start + "!" * n]
    for turn in turns:
        parts += ["v!", _SLOT, "^" + "." * turn]
    return layout_fragments((*parts, loop))


def _load(order: list[int]) -> list[int]:
    """Return how far each input turns ``J`` to the next one's place."""
    places = sorted(range(len(order)), key=order.__getitem__)
    ends = zip(places, [*places[1:], 0], strict=True)
    return [(end - at) % len(order) for at, end in ends]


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
    loop = "^[v[v,^^.v.^.v],^.v" + _scan(bodies) + "^,]"
    return start, (loop + ",v" + _scan(answers) + "^.").replace("v^", "")


def _scan(bodies: dict[int, str]) -> str:
    """Try each position in turn; the hot one's body leaves no hot entry."""
    return ".".join(bodies.get(at, "") for at in range(max(bodies, default=0) + 1))
