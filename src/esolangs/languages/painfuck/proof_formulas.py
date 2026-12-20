"""Exact workspace for generated Boolean programs."""

from esolangs.languages.painfuck._transition import _advance, _NeedRead, _State
from esolangs.languages.painfuck.interpreter import _translate


def _width(value: int) -> int:
    return max(1, value.bit_length()) + (value < 0)


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Find the largest sum of component peaks on one feasible path."""
    code = _translate(program)
    size = len(code)
    # Constants overwrite a single cell with each read. A one input
    # writes that cell, and only the true literal subsequently reaches 2.
    if code.endswith(("zo", "zpso")) and not set(code[: code.rindex("z")]) - {"i", "c"}:
        return {"P": 1 + int(code.endswith("zpso"))}

    initial: _State = (((), ()), (), 0, 0, 1, (0, 0))
    pending = [(initial, (0, 0, 0, 0))]
    longest = 0
    while pending:
        state, (tape, stack, pointer, origin) = pending.pop()
        (positions, values), loops, position, index, repeat, (low, high) = state
        # An untouched initial tape and pointer are read-only.
        if positions or low != high:
            tape = max(tape, high - low + 1 + sum(_width(v) - 1 for v in values))
        stack = max(stack, sum(map(_width, loops)))
        if position != low:
            pointer = max(pointer, _width(position - low))
        if low:
            # The start's index counts once the tape has grown left.
            origin = max(origin, _width(-low))
        peaks = tape, stack, pointer, origin
        if index == size:
            # An explicit halt changes the repeat counter from one to zero.
            longest = max(longest, sum(peaks) + (repeat == 0))
            continue
        try:
            following, _effects = _advance(state, code, size, (), ())
        except _NeedRead:
            # Nonconstant forms read a single fresh bit per input command.
            pending.extend(
                (_advance(state, code, size, (bit,), ())[0], peaks)
                for bit in ("0", "1")
            )
        else:
            pending.append((following, peaks))
    # The two input counters and final instruction are fixed.
    return {"P": longest}
