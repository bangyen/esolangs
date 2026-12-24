"""artppeice walk: one pass of the log reads one input and moves a state.

A state is a queue.  The current one holds ``1 0`` when its line runs and every
other one ``0``, so its line alone sends its words into queue ``1``: the next
states on 1 and on 0, then their answer queues.  A 1 put a word ahead of
them, so dropping one word, then taking two, picks by the bit.  The pick gets
the marker ``1``, and its answer queue, ``U`` or ``V``, a word ahead of the
``F`` that the counter ``N`` sends both on the last pass alone.  So ``F``
gets a digit only then, and the third word of ``N`` a pass halts after it.
"""

from itertools import count, islice
from string import ascii_lowercase, ascii_uppercase

from esolangs.generation.machine import Machine

#: Letters clear of the queues ``E``, ``F``, ``N``, ``U``, ``V`` and ``x``.
_LETTERS = [c for c in ascii_lowercase + ascii_uppercase if c not in "EFNUVx"]


def state_names(states: int) -> list[str]:
    """Return ``states`` queue names, one letter while they last."""
    long = (f"{c}{i}" for i in count() for c in _LETTERS)
    return [*_LETTERS, *islice(long, max(0, states - len(_LETTERS)))][:states]


def walk(found: Machine, n: int) -> str:
    """Return the log walking ``found`` over ``n`` inputs."""
    names = state_names(len(found.answers))
    queues = ["U", "V"]
    answer = ["U" if a else "V" for a in found.answers]
    targets = " ".join([*names, *queues, *queues, "E"])
    lines = [
        "-!- 0 has joined. ()",
        f"-!- E has joined. ({targets})",
        f"-!- N has joined. ({'0 0 0 ' * (n - 1)}U V)",
        *[
            f"-!- {name} has joined. ({'1' if state == found.start else ''})"
            for state, name in enumerate(names)
        ],
        "-!- U has joined. ()",
        "-!- V has joined. ()",
        "-!- F has joined. ()",
        # Only the first pass runs the joins above: the queues then exist, or
        # are empty again as these lines left them.
        "-!- x has joined.",
        "-!- 1 has joined. ()",
        "<x> 0",
        *["<E> 0"] * len(names),
    ]
    for state, name in enumerate(names):
        zero, one = (
            state if (to := half[state]) is None else to for half in found.moves
        )
        lines.append(
            f"<{name}> {names[one]} {names[zero]} {answer[one]} {answer[zero]}"
        )
    lines += [
        "<1>",
        *[f"-!- {name} has quit. ()" for name in names],
        *[f"-!- {name} has joined. ()" for name in names],
        "<1> 1",
        "<1>",
        "<1> 0",
        "<N> F",
        "<N> F",
        "<E> 0",
        "<E> 0",
        "<U>",
        "<V>",
        "<E> 0",
        "<E> 0",
        "<U> 1",
        "<V> 0",
        "-!- F has quit.",
        "<N>",
        "-!- U has quit. ()",
        "-!- V has quit. ()",
        "-!- 1 has quit. ()",
        "-!- x has quit. ()",
        f"<E> {targets}",
    ]
    return "\n".join("00:00:00 " + line for line in lines)
