"""Exact execution and workspace for generated Forþ scope dispatch."""

from esolangs.languages.for_thorn._scopes import _prepare_source
from esolangs.languages.for_thorn.interpreter import (
    _advance,
    _finalize,
    _Machine,
    _State,
)
from esolangs.runtime._linked_stack import values
from esolangs.runtime.io import IO


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Price the longest scope path after the fixed setup and reads."""
    if program.startswith("0{") or program.endswith("(0*+2/0)+2%68*+."):
        frames, leaves = _lookup_blocks(program)
        leaf_start, _ = leaves[0]
        b = program.index("*", leaf_start) - leaf_start - 2
        k = b.bit_length() + 1
        h = len(frames) - 1
        return {"E": 8 * h + 7 * b + 6 * k + 15 + 4 * (n - h - k)}
    if program.startswith(",;"):
        return {"E": len(program) + 1}

    setup, _separator, reads = program.partition(",")
    machine = _Machine(setup, IO(), track_ancestors=False)
    state = _State(None, machine.table, machine.frames, error=False)
    steps = 0
    while state.frames and state.frames[-1].pc < len(setup):
        state = _advance(state)
        steps += 1

    scopes = state.table
    costs: dict[int, int] = {}
    # A dispatch descends one level. A shared scope jumps backward within
    # its own level without consuming a bit. Both child choices are feasible.
    for key in sorted(scopes, key=lambda key: (-(key + 1).bit_length(), key)):
        body = scopes[key]
        cost = len(body)
        if body == "2*1++:;":
            cost += max(costs[2 * key + 1], costs[2 * key + 2])
        elif body.endswith("-:;"):
            distance = 0
            for digit in body[:-3].split("F*"):
                distance = 15 * distance + int(digit[0], 16)
            cost += costs[key - distance]
        costs[key] = cost

    # The first comma was outside the suffix. One final step retires the
    # completed top-level frame after its output command.
    return {"E": steps + len(reads) + max(costs[1], costs[2]) + 2}


def _width(value: int) -> int:
    return max(1, value.bit_length()) + (value < 0)


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price scope definitions and joint operand and frame peaks."""
    if program.startswith("0{") or program.endswith("(0*+2/0)+2%68*+."):
        lengths, leaves = _lookup_blocks(program)
        leaf_start, _ = leaves[0]
        b = program.index("*", leaf_start) - leaf_start - 2
        k = b.bit_length() + 1
        payload = max(
            sum(_width(int(digit, 16)) for digit in program[start : start + b])
            for start, _ in leaves
        )
        h = len(lengths) - 1
        stack = payload + 2 * h + k + 6
        scopes = 2 + 16 * lengths[1] if h else 0
        frames = sum(8 * size + _width(size) + 1 for size in lengths[:-1])
        leaf = lengths[-1]
        frames += 8 * leaf + _width(leaf - 8) + 1 + 52
        return {"P": stack + scopes + frames}
    if program.startswith(",;"):
        # One live frame. The false literal briefly pushes 8, while the
        # true literal's two sevens fit in the width of its final byte.
        return {
            "P": 8 * len(program)
            + 9
            + int(program.endswith("68*."))
            + (2 * n).bit_length()
        }

    machine = _Machine(program, IO(), track_ancestors=False)
    start = _State(None, machine.table, machine.frames, error=False)
    pending = [(start, 0, 0)]
    scope_bits = None
    maximum = 0
    while pending:
        state, operands, frames = pending.pop()
        operands = max(operands, sum(map(_width, values(state.stack))))
        frames = max(
            frames,
            sum(8 * len(frame.code) + _width(frame.pc) + 1 for frame in state.frames),
        )
        ready = _finalize(state)
        if not ready.frames:
            # All scopes are defined before the first input and none is
            # overwritten. The full dictionary is present on every path.
            if scope_bits is None:
                scope_bits = sum(
                    _width(key) + 8 * len(body) for key, body in ready.table.items()
                )
            maximum = max(maximum, operands + frames + scope_bits)
            continue
        frame = ready.frames[-1]
        command = frame.code[frame.pc]
        if command == ",":
            # An ignored byte is multiplied by zero. Both ASCII digits
            # have the same width before that multiply.
            choices = ("0",) if frame.code.startswith(",0*+", frame.pc) else ("0", "1")
            pending.extend(
                (_advance(ready, value), operands, frames) for value in choices
            )
        else:
            pending.append((_advance(ready), operands, frames))
    return {"P": maximum}


def _lookup_blocks(program: str) -> tuple[list[int], list[tuple[int, int]]]:
    """Read each leaf once. Both child scopes have the same encoded length."""
    ends = _prepare_source(program).ends
    assert ends is not None
    blocks = [(0, len(program))]
    lengths = [len(program)]
    while program.startswith("0{", blocks[0][0]):
        children: list[tuple[int, int]] = []
        for start, _ in blocks:
            middle = ends[start + 1]
            children.extend(
                ((start + 2, middle - 1), (middle + 2, ends[middle + 1] - 1))
            )
        blocks = children
        start, stop = blocks[0]
        lengths.append(stop - start)
    return lengths, blocks
