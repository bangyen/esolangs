"""Sweep lengths and peak live tape payload for the generated layouts."""

from esolangs.languages.turing_code.interpreter import _parse


def _width(x: int) -> int:
    return max(1, x.bit_length())


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Count both trips over the remaining input and table at each live read."""
    prefix = program.split("[", 1)[1].split("]", 1)[0].split(",")
    if '""' not in prefix:
        return {"E": n + 1 + int("0,1,Z,H" in program)}
    marker = prefix.index('""')
    cells = len(prefix) - marker - 2
    essential = [
        i
        for i in range(marker)
        if prefix[i] == "?" and (i == 0 or prefix[i - 1] != "3")
    ]
    steps = sum(2 * cells + 2 * (marker - i - 1) + 5 for i in essential)
    return {"E": steps + 2 * (n - len(essential)) + cells + 3}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Maximize a partial decode sweep over reachable prefixes and head positions."""
    rules, tape, initial = _parse(program.replace("?", "2"))
    if initial == "C":
        return {
            "W": sum(_width(i) + 2 for i in range(n)) + _width(n) + 8 * ("H" in program)
        }
    marker = next(i for i, value in tape.items() if value == "")
    end = max(tape)
    cells = [int(tape[i]) for i in range(marker + 1, end)]
    # All unread slots attain width two. A skip marker also costs two bits.
    suffix = [0] * (marker + 1)
    for i in reversed(range(marker)):
        suffix[i] = suffix[i + 1] + _width(i) + 2
    reads = [i for i in range(marker) if tape[i] != 3 and (i == 0 or tape[i - 1] != 3)]
    depth = len(reads) - (len(cells).bit_length() - 1)
    best = suffix[0] + sum(map(_width, cells))

    def decode(level: int, values: list[int]) -> None:
        nonlocal best
        if level == depth:
            return
        start = suffix[reads[level] + 1] + sum(map(_width, values))
        for state in ("K", "D"):
            live = start
            children = []
            for value in values:
                child = int(rules[state][value][0])
                live += _width(child) - _width(value)
                best = max(best, live)
                children.append(child)
            decode(level + 1, children)

    decode(0, cells)
    # All address bits, marker and end survive decoding. Filtering only erases
    # cells. Every run reaches the end address and writes a one-character state.
    fixed = sum(_width(i) for i in range(marker, end + 1)) + 8
    return {"W": fixed + best + _width(end) + 8}
