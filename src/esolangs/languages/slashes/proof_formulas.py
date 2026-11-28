"""Written string peaks, including expanded sweep macros and row rules."""


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Measure the decoder, ignored input preamble and sweep layout."""
    from esolangs.languages.slashes.generator import (
        _DECODE,
        _DROP_INPUTS,
        _IGNORE,
        _SWEEP,
        _SWEEP_DEF,
        _UNARY,
    )

    prefix, delimiter, data = program.partition(_DECODE)
    if not delimiter:
        rules, rows, _data = program.partition(_DROP_INPUTS)
        # Q marks the row route; R counts its minority-row rules.
        row = {"Q": int(bool(rows)), "R": rules.count("/") // 3}
        return {"D": 0, "S": 0, "P": 0, "X": 0, "M": 0, "K": 0, **row}
    slots, _separator, table = data.partition(">")
    size = len(table) // 2
    ignored = slots.count("X")
    preamble = len(_IGNORE) if ignored else 0
    body = prefix[preamble + len(_UNARY) :]
    macro = body.startswith(_SWEEP_DEF)
    count = len(body) - len(_SWEEP_DEF) if macro else len(body) // len(_SWEEP)
    return {
        "D": 1,
        "S": size,
        "P": preamble,
        "X": ignored,
        "M": int(macro),
        "K": count,
        "Q": 0,
        "R": 0,
    }
