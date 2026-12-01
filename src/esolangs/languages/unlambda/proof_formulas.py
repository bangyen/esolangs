"""Exact command counts for generated Unlambda promises."""

from esolangs.languages.unlambda.interpreter import (
    _READ,
    _advance,
    _Apply,
    _Cmd,
    _Eval,
    _parse,
    _Query,
    _State,
)

_UNRESOLVED = "\0"
_ECHO = _Cmd("|")


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Follow each feasible continuation, resolving only observed input bits."""
    initial: _State = (_Eval(_parse(program)), None, None, False)
    pending = [(initial, 0, 0)]
    longest = 0
    while pending:
        state, read, steps = pending.pop()
        while not state[3]:
            task, kont, char, _ = state
            if isinstance(task, _Apply):
                if task.f == _READ:
                    # '@' observes success, but only a query or echo
                    # observes the byte. An overwritten byte never forks.
                    assert read < n
                    read += 1
                    state, _ = _advance(state, _UNRESOLVED)
                    steps += 1
                    continue
                if char == _UNRESOLVED and (
                    isinstance(task.f, _Query) or task.f == _ECHO
                ):
                    pending.append(((task, kont, "1", False), read, steps))
                    state = task, kont, "0", False
            state, _ = _advance(state)
            steps += 1
        assert read == n
        longest = max(longest, steps)
    return {"E": longest}
