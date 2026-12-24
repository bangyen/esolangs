"""SendStuff's state-machine walk: which node holds the number is the state.

``InputNumber`` reads the inputs as one number, and ``x = 100 V + 20`` keeps
their digits above a 2.  With T the top digit's weight, ``x < T`` is a 0,
``T < x < 2T`` a 1 and ``2T`` the end.  A state's node sends to its two
moves, each passing only its own digit, stripped and the rest multiplied by
10, and to its answer.  A move passes ``y < T`` by two reflections with a ``Subtract``
between: ``11T % (y + 9T)`` is ``2T - y``.
"""

from __future__ import annotations

from esolangs.generation.machine import STATES, Machine, machine
from esolangs.generation.projection import essential_inputs, read_at

#: What a state costs, about: a machine past the length to beat is not sought.
_STATE_CHARS = 30


def _nodes(found: Machine, order: list[int], states: str, ends: str) -> list[str]:
    """Return the states' nodes in ``order``.

    A state sent to before its own node is named by a bare one, and an unnamed
    node later sends it its moves (``<``).
    """
    out: list[str] = []
    named: set[int] = set()
    for state in order:
        targets = [half[state] for half in found.moves]
        for to in targets:
            if to not in (None, state) and to not in named:
                named.add(to)
                out.append(f"|{states[to]}(Add)")
        if state in named:
            text = f"|(Add<{states[state]}"
        else:
            named.add(state)
            text = f"|{states[state]}(Add"
        for macro, to in zip("zy", targets, strict=True):
            if to is not None:
                text += f"!{macro} {states[to]}"
        if (answer := found.answers[state]) is not None:
            # The space ends a macro's argument.
            text += f" >{ends[answer]}"
        out.append(text + ")")
    return out


def _length(nodes: list[str]) -> int:
    return sum(map(len, nodes))


def walked(table: str, n: int, names: str, beat: int) -> str | None:
    """Return the walk, named from ``names``, or None past ``beat`` or 62 states."""
    used = essential_inputs(table, n)
    if not used:
        return None
    # Ignored inputs at either end are cut off the number; inside, walked.
    span = list(range(used[0], used[-1] + 1))
    limit = min(STATES, len(names) - 2, beat // _STATE_CHARS)
    found = machine(read_at(table, span, n), limit) if limit else None
    if found is None:
        return None
    t = 10 ** (len(span) + 1)
    states = names[: len(found.answers)]
    ends = names[len(states) : len(states) + 2]
    out = [
        f"@z(>(Add {3 * t}>(Modulo {5 * t}>(Subtract {t + 1}>"
        f"(Add {t + 1}>(Modulo {2 * t}>(Multiply 10>%)))))))",
        f"@y(>(Subtract {t}!z %))",
    ]
    # An answer prints where x is 2 T; the second adds 1 and shares the first.
    end, other = ends[0], ends[1]
    out.append(f"|{end}(Subtract {2 * t}>(Add 48>(Output)))")
    if True in found.answers:
        out.append(f"|{other}(Add 1>{end})")
    count = len(found.answers)
    # The later of a machine's states mostly lead back to the earlier ones.
    orders = (list(range(count)), list(range(count))[::-1])
    out += min((_nodes(found, order, states, ends) for order in orders), key=_length)
    start = []
    if low := n - 1 - used[-1]:
        start.append(f"DivideBy {10**low}")
    if used[0]:
        start.append(f"ModuloBy {10 ** len(span)}")
    body = ["InputNumber", *start, "Multiply 100", "Add 20"]
    out.append("".join(f">({step}" for step in body))
    out.append(f">{states[found.start]}" + ")" * len(body))
    return "".join(out)
