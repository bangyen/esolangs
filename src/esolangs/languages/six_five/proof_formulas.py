"""Command and size bounds for trees and positional walks."""

from esolangs.languages.six_five.generator import (
    _SIX_FIVE_MAX_LABEL,
    _SIX_FIVE_NORMALIZE,
    _six_five_walk,
    six_five,
)
from esolangs.languages.six_five.interpreter import _ADD, _markers, _operand, _tokens

type _Cell = int | tuple[int, int]


def _tree_commands(tokens: list[str], markers: tuple[int, ...]) -> int:
    # Each unresolved cell is an independent fresh read. The emitted tree
    # never copies a cell, so resolving its value at the first test suffices.
    pending: list[tuple[int, int, tuple[_Cell, ...], int]] = [(0, 0, (0,), 0)]
    longest = 0
    while pending:
        cursor, position, cells, commands = pending.pop()
        tape = list(cells)
        while cursor < len(tokens):
            token = tokens[cursor]
            commands += 1
            if token == "0":
                break
            if token == "B":
                tape[position] = (48, 49)
            elif token == "1":
                position += 2
                tape.extend([0] * max(0, position + 1 - len(tape)))
            elif token == "3":
                if position:
                    position -= 1
                else:
                    tape.insert(0, 0)
            elif token in _ADD:
                delta = _ADD[token]
                current = tape[position]
                tape[position] = (
                    current + delta
                    if isinstance(current, int)
                    else (current[0] + delta, current[1] + delta)
                )
            elif token[0] == "8":
                label = _operand(token)
                if 1 <= label <= len(markers):
                    cursor = markers[label - 1]
            elif token[0] == "7":
                match = _operand(token)
                current = tape[position]
                if isinstance(current, int):
                    cursor += current == match
                elif match in current:
                    tape[position] = current[1] if current[0] == match else current[0]
                    pending.append((cursor + 1, position, tuple(tape), commands))
                    tape[position] = match
                    cursor += 1
            cursor += 1
        longest = max(longest, commands)
    return longest


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Price the longest path, counting the walk's return in closed form."""
    tokens = _tokens(program)
    markers = _markers(tokens)
    if tokens[:2] == ["1", "3"]:
        # The guarded walk's all-ones row skips the first jump and takes
        # every stride. All other rows execute at most that many tokens.
        return {"E": len(tokens) - 1}
    tests = tokens.count("79")
    # A packed walk ends in two answer blocks; its decoder's path depends on
    # the stored pair, so it is explored like a tree.
    if tests and tokens.count("A") == 1:
        # All ones skips the jump at every tested bit. Taking a jump
        # would skip at least one stride and the accompanying marker.
        commands = len(tokens) - tests
        home = markers[0]
        if tokens[home : home + 4] == ["4", "3", "75", "81"]:
            distance = 2 * tokens[:home].count("1")
            # Previous iterations execute 3, 75 and 81. The last omits 81.
            commands += 3 * (distance - 1) - 1
        return {"E": commands}
    return {"E": _tree_commands(tokens, markers)}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Exact short-tree sizes and the minimum zero count at n=10..34."""
    # Exhaustive to four inputs, then the shared tree count.
    short = (19, 47, 71, 105, 163, 265)
    return {
        "F": short[n - 1] if n <= len(short) else 0,
        "Z": 2 + (n <= 18) + (n <= 13) + (n == 10),
    }


def workspace(n: int, program: str) -> int:
    """Worst bits of a walk: 2T + 6n + bl(n) + bl(K) plus 6, 7 or 8.

    Every walk ends with T + 2n - 3 tape cells (packed) or 2T + 2n - 1
    (plain, guarded), all 0 or 1 but the packed pairs (0, 6, -5, -6: one,
    three, four, four bits), n reads of 8/9 (four), the landing cell (at
    most five) and its two neighbours (four and six).  The most frequent
    pair stores 0, so the pairs cost at most 3T/2 at equal counts: the
    tape is 2T + 5n + 6 on every route.  The pointer adds bl(cells) (n+1
    packed, n+2 otherwise), the cursor bl(n), the instruction bl(K) for
    K tokens; the plain walk's sentinel 5 and answer cell take one bit
    from the tape.  Trees use a few cells.
    """
    packed = "63B" + _SIX_FIVE_NORMALIZE + "79" in program
    route = 8 if n > _SIX_FIVE_MAX_LABEL else 7 if packed else 6
    return (
        2 * (1 << n)
        + 6 * n
        + route
        + n.bit_length()
        + len(_tokens(program)).bit_length()
    )


def route_sizes(table: str) -> dict[str, int]:
    """The positional walk's length; at n=7 the walk always races the tree.

    A constant or AND table ships its own fixed program.
    """
    ones = table.count("1")
    if ones in (0, len(table)) or (ones == 1 and table[-1] == "1"):
        return {"walk": len(six_five(table))}
    return {"walk": len(_six_five_walk(table, complement=2 * ones > len(table)))}
