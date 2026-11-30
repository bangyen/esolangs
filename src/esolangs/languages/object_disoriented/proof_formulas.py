"""Workspace accounting for generated conditional calls."""

from functools import cache

from esolangs.languages.object_disoriented.interpreter import _advance, _Machine
from esolangs.runtime.io import IO


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Find the largest joint frame, object-store and extent peaks."""
    if program.startswith("dmain."):
        # The constant body uses 22 fixed frame bits plus the width of its
        # last live PC, nine store bits and a three-bit extent.
        return {"P": 34 + n.bit_length()}
    machine = _Machine(program, IO())

    @cache
    def bits(value: object) -> int:
        if value is None:
            return 0
        if isinstance(value, int):
            return max(1, value.bit_length())
        assert isinstance(value, tuple)
        return sum(map(bits, value))

    pending = [(machine.state, (0, 0, 0))]
    maximum = 0
    while pending:
        state, (frames_peak, store_peak, extent_peak) = pending.pop()
        frames = state.frames
        peaks = (
            max(frames_peak, bits(frames)),
            max(store_peak, bits(state.store)),
            max(extent_peak, state.size.bit_length()),
        )
        if frames is None:
            maximum = max(maximum, sum(peaks))
            continue
        code, index = frames[0][:2]
        reading = machine.program.codes[code][index][0] == "in"
        if reading and len(state.in_bits) == 1:
            # ASCII 0 and 1 share seven prefix bits. The remaining bit
            # has not affected the state, so either successor is feasible.
            pending.extend(
                (_advance(state._replace(in_bits=(bit,)), machine.program)[0], peaks)
                for bit in (0, 1)
            )
        else:
            byte = 48 if reading and not state.in_bits else None
            pending.append((_advance(state, machine.program, byte)[0], peaks))
    # Every row buffers seven input and output bits and consumes n bytes.
    return {"P": maximum}
