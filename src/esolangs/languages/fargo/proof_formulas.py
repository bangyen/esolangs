"""Workspace proof for generated straight-line Boolean expressions."""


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
