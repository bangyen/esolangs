"""Exact execution and workspace terms for CV(N)(C)."""

from esolangs.languages.cvnc.interpreter import (
    _READ_NUM,
    _advance,
    _prepare_source,
    _State,
)


def workspace_terms(_n: int, program: str) -> dict[str, int]:
    """Count commands and syllables, and identify the constant reader."""
    image = _prepare_source(program)
    return {
        "K": len(image.tokens),
        "S": len(image.starts),
        "C": int(image.tokens[0] == "s"),
    }


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Price the longest feasible route, merging repeated climb states."""
    tokens, starts, pairs, offsets = _prepare_source(program)
    initial: _State = (0, (), (), 0)
    pending = [(initial, n, 0)]
    reached: dict[tuple[_State, int], int] = {}
    longest = 0
    while pending:
        state, remaining, count = pending.pop()
        cursor = state[3]
        if cursor >= len(tokens):
            assert remaining == 0
            longest = max(longest, count)
            continue
        key = state, remaining
        if count <= reached.get(key, -1):
            continue
        reached[key] = count
        token = tokens[cursor]
        after = (*state[:3], cursor + 1)
        # Each read is independent; after a shared climb the full native
        # state and remaining inputs determine all future costs.
        if token == _READ_NUM:
            assert remaining > 0
        lines = ("0", "1") if token == _READ_NUM else (None,)
        for line in lines:
            successor, _ = _advance(
                after, token, starts, pairs, offsets, len(tokens), line
            )
            pending.append((successor, remaining - (line is not None), count + 1))
    return {"E": longest}
