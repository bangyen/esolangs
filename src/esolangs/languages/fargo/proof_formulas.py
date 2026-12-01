"""Resource proofs for generated straight-line Boolean expressions."""

from esolangs.languages.fargo.interpreter import _prepare_source


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Compute peak continuation bits for the default emitted program."""
    definitions: dict[str, int] = {}
    frames = 0
    for line in program.splitlines():
        tokens = line.split()
        name = tokens.pop(0) if tokens[0].isalpha() else ""
        # Token text, function name and one-bit result are live throughout.
        fixed = 8 * (len(name) + sum(map(len, tokens))) + 1
        peak = fixed + 1
        pending: list[tuple[int, int]] = []
        bits = 0
        for position, token in enumerate(tokens, 1):
            frame = fixed + position.bit_length()
            if token in definitions:
                peak = max(peak, frame + bits + definitions[token])
            if token in "%@&|^" and len(token) == 1:
                arity = 1 if token == "@" else 2
                pending.append((arity, 0))
                bits += 8 + arity.bit_length()
            else:
                # A literal or a returned value supplies one argument.
                # Completed calls deliver their own one-bit result immediately.
                while pending:
                    arity, supplied = pending.pop()
                    if supplied + 1 < arity:
                        pending.append((arity, supplied + 1))
                        bits += 1
                        break
                    bits -= 8 + arity.bit_length() + supplied
            peak = max(peak, frame + bits)
        if name:
            definitions[name] = peak
        else:
            frames = max(frames, peak)
    # Input is loaded before sampling. Only the false literal leaves output
    # untouched on every row, and it has one top-level call instead of two.
    return {"F": frames, "D": int(program == "$")}


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Count eager expression tokens and frame exits without unfolding calls."""
    definitions, calls = _prepare_source(program)
    cost: dict[str, int] = {}

    def tokens_cost(tokens: tuple[str, ...]) -> int:
        return len(tokens) + sum(cost.get(token, 0) for token in tokens)

    # Definitions are emitted children first. The reference token already
    # pays for frame entry; each callee needs just one separate exit step.
    for name, definition in definitions.items():
        cost[name] = 1 + tokens_cost(definition.code)
    return {"E": sum(2 + tokens_cost(call) for call in calls)}
