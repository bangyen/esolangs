"""Walk a state machine over the inputs, one labelled block a state.

The deque holds a token an input.  A block answers once none is left, else
drops one, reads an input and jumps to the next state's block::

    :<s>%<answer><Y?X?X~X<next on 1>#<next on 0>

A block standing before its next state on 0 falls into it.  An ignored
input's token is 1, and ``~Y<s>`` after the read has it repeat the block; where
only the first inputs are ignored, plain reads go before the walk instead.

Two numbers walk in step (:func:`paired`), the deque holding bits for tokens.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from esolangs.generation.machine import Machine, machine, machines

#: Read an input, ``0`` or ``1``, into X; Y may hold its token.
_READ = "?X?X"


def walked(table: str, essential: Sequence[int], arity: int) -> str | None:
    """Return the walk of ``table`` over its essential inputs, if one is found."""
    if (found := machine(table)) is None:
        return None
    first = min(essential)
    marks = "".join(str(int(i not in essential)) for i in range(first, arity))
    return _READ * first + f"*{marks}" + _blocks(found, marked="1" in marks)


def paired(table: str, n: int) -> Iterator[str]:
    """Yield the walks of ``table`` that take the inputs out of order.

    The deque holds every input in the walk's order, popped from the front or,
    for the walks from the last input, the back.  In step, it can instead hold
    the first number alone, a state popping its bit and the next reading the
    second's: no reordering, but a state taking both stands twice.
    """
    half = (n + 1) // 2
    store = _READ + "*X"
    # Each second bit goes in behind the first bit that it follows.
    step = store * half + ("<X*X" + store) * (n - half) + "<X*X" * (n % 2)
    for order, found in machines(table, n):
        if order == list(range(n)):
            continue  # As read: :func:`walked`.
        back = order[-1] == 0
        held = store * n if order == list(range(n))[::-1] else step
        yield held + _blocks(found, take=[">X" if back else "<X"] * len(found.answers))
        if not back:
            twice, reads = _phased(found)
            takes = [_READ if read else "<X" for read in reads]
            ends = [read == bool(n % 2) for read in reads]
            yield store * half + _blocks(twice, take=takes, ends=ends)


def _phased(found: Machine) -> tuple[Machine, list[bool]]:
    """Return ``found`` split by whose bit is next, and whether it is read."""
    number = {(found.start, False): 0}
    pairs = list(number)
    # The list grows as it is read.
    for state, second in pairs:
        for half in found.moves:
            to = half[state]
            if to is not None and (to, not second) not in number:
                number[to, not second] = len(number)
                pairs.append((to, not second))
    zero, one = (
        tuple(
            None if (to := half[state]) is None else number[to, not second]
            for state, second in pairs
        )
        for half in found.moves
    )
    answers = tuple(found.answers[state] for state, _ in pairs)
    return Machine((zero, one), answers, 0), [second for _, second in pairs]


def _blocks(
    found: Machine,
    *,
    marked: bool = False,
    take: Sequence[str] | None = None,
    ends: Sequence[bool] | None = None,
) -> str:
    """Return the states' blocks and the two answers' ends.

    ``take`` spells how each state gets its bit into X, by default a read a
    token; only a state with ``ends`` tests for an empty deque.
    """
    # A move no row makes goes with the other one.
    pairs = [*zip(*found.moves, strict=True)]
    zeros = [one if zero is None else zero for zero, one in pairs]
    ones = [zero if one is None else one for zero, one in pairs]
    code = ""
    left = set(range(len(found.answers)))
    state: int | None = found.start
    while left:
        if state not in left:
            # One that no block left could fall into, where there is one.
            state = min(left, key=lambda s: (s in {zeros[t] for t in left - {s}}, s))
        left.remove(state)
        zero, one = zeros[state], ones[state]
        name = _name(state)
        # A block only fallen into needs no label.
        code += f"\n{name}\n"
        if ends is None or ends[state]:
            code += f"%{int(bool(found.answers[state]))}"
        if zero is None or one is None:
            # Every essential input is read: only ignored ones can be left.
            code += f"<Y{_READ}#{name}" if marked else ""
            continue
        code += f"<Y{_READ}" if take is None else take[state]
        code += f"~Y{name}" if marked else ""
        code += f"~X{_name(one)}" if one != zero else ""
        code += "" if zero in left else f"#{_name(zero)}"
        state = zero
    code += ":0!30@:1!31@"
    for name in map(_name, range(len(found.answers))):
        jumped = any(f"{jump}{name}" in code for jump in ("~X", "~Y", "#"))
        code = code.replace(f"\n{name}\n", f":{name}" if jumped else "")
    return code


def _name(state: int) -> str:
    return f"{state + 2:X}"
