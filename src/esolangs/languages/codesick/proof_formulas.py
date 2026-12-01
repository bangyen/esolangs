"""Exact workspace for generated Codesick decision routes."""

from esolangs.languages.codesick.interpreter import _load


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price cursor and variable peaks on the same feasible route."""
    instructions, _ = _load(program)
    if instructions[0][2] == ("out",):
        return {"W": 1}  # Only the instruction cursor changes.
    labels = {
        label: index
        for index, (_, label, *_) in enumerate(instructions)
        if isinstance(label, str)
    }
    pending = [(0, n, 1, 0)]
    reached: dict[tuple[int, int, int], int] = {}
    longest = 0
    while pending:
        index, unread, cursor_peak, value_peak = pending.pop()
        cursor_peak = max(cursor_peak, index.bit_length())
        key = index, unread, cursor_peak
        if value_peak <= reached.get(key, -1):
            continue
        reached[key] = value_peak
        _, _, action, marker, _, hit, miss = instructions[index]
        if action == ("out",):
            longest = max(longest, cursor_peak + 8 * (n + value_peak))
            continue
        assert isinstance(marker, str)
        assert isinstance(hit, str)
        assert isinstance(miss, str)
        # A hit consumes the trailing bit and marker together. A miss
        # keeps the whole marked value until its delete or print.
        for label, length in ((hit, unread - 1), (miss, unread + len(marker))):
            target = labels[label]
            bits = cursor_peak
            if instructions[target][3] == "":
                # A hit forwarder sees no marker. A miss deletes it,
                # retries the same instruction, then jumps onward.
                bits = max(bits, target.bit_length())
                onward = instructions[target][6]
                assert isinstance(onward, str)
                target = labels[onward]
            pending.append((target, unread - 1, bits, max(value_peak, length)))
    return {"W": longest}
