"""Execution and workspace bounds for generated trees and dispatch banks."""

from esolangs.languages.sstack.interpreter import _NAMES, _advance, _parse, _State


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Count parsed commands to bound the cursor."""
    return {"K": len(_parse(program))}


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Find the longest feasible command path through the emitted dispatch."""
    operations = _parse(program)
    pending: list[tuple[_State, int]] = [((0, (None,) * len(_NAMES)), 0)]
    reached: dict[_State, int] = {}
    longest = 0
    while pending:
        state, commands = pending.pop()
        position, stacks = state
        if position == len(operations):
            longest = max(longest, commands)
            continue
        if commands <= reached.get(state, -1):
            continue
        # Identical positions and stacks have identical continuations.
        reached[state] = commands
        kind, target, _, _ = operations[position]
        if kind != ";":
            pending.append((_advance(state, operations), commands + 1))
        elif _NAMES[target] == "d":
            # The generator drains unused bytes onto d and never reads it.
            pending.append(((position + 1, stacks), commands + 1))
        else:
            pending.extend(
                (_advance(state, operations, byte), commands + 1)
                for byte in (ord("0"), ord("1"))
            )
    return {"E": longest}
