"""Exact command and workspace peaks along feasible Qrain queue routes."""

from functools import lru_cache
from typing import NamedTuple

from esolangs.languages.qrain.interpreter import _advance, _State
from esolangs.runtime.brackets import match_brackets

# Every read contributes one independent unresolved bit and the ASCII tail.
_UNKNOWN = 2
_BYTE = (_UNKNOWN, 0, 0, 0, 1, 1, 0, 0)


class _Route(NamedTuple):
    control: _State
    queues: dict[int, tuple[int, ...]]
    output: tuple[int, ...] = ()
    steps: int = 0
    control_peak: int = 2
    queue_peak: int = 0
    output_peak: int = 0


def _width(value: int) -> int:
    return (value.bit_length() or 1) + (value < 0)


@lru_cache(maxsize=1)
def _peaks(n: int, source: str) -> tuple[int, int]:
    brackets = match_brackets(source)
    pending = [_Route(_State(0, 0), {})]
    execution = workspace = 0
    while pending:
        state, queues, output, steps, control_peak, queue_peak, output_peak = (
            pending.pop()
        )
        while state.pc < len(source):
            command = source[state.pc]
            pointer = state.ptr
            queue = queues.get(pointer, ())
            front = queue[0] if queue else 0
            if front == _UNKNOWN and command in "+[]":
                # The unresolved bit has one queue position. Fork its
                # two possible readings and retain that value if it stays.
                other = queues.copy()
                other[pointer] = (1, *queue[1:])
                pending.append(
                    _Route(
                        state,
                        other,
                        output,
                        steps,
                        control_peak,
                        queue_peak,
                        output_peak,
                    )
                )
                queue = (0, *queue[1:])
                queues[pointer] = queue
                front = 0
            if command == ",":
                queue += _BYTE
            elif command == "+":
                # Generated programs finish printing without further adds.
                assert not output
                queue += (1 - front,)
            elif command == "-":
                queue = queue[1:]
            elif command == ".":
                output += queue[:8]
                if len(output) >= 8:
                    output = output[8:]
                queue = queue[8:]
            if queue:
                queues[pointer] = queue
            else:
                queues.pop(pointer, None)
            state = _advance(state, command, front, brackets)
            steps += 1
            control_peak = max(control_peak, _width(state.pc) + _width(state.ptr))
            queue_peak = max(
                queue_peak,
                sum(_width(cell) + len(bits) for cell, bits in queues.items()),
            )
            output_peak = max(output_peak, len(output))
        execution = max(execution, steps)
        workspace = max(workspace, control_peak + queue_peak + output_peak + _width(n))
    return execution, workspace


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Return the longest feasible route."""
    return {"E": _peaks(n, program)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Return the sum of component peaks on a maximizing feasible route."""
    return {"W": _peaks(n, program)[1]}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Return the finite maximum proved in docs/proofs/qrain-size.md."""
    maxima = (
        53,
        97,
        175,
        310,
        536,
        981,
        1849,
        3552,
        6916,
        13627,
        27034,
        53825,
        107392,
        214519,
        428689,
        856998,
        1713674,
    )
    return {"F": maxima[n - 1] if 1 <= n <= len(maxima) else 0}
