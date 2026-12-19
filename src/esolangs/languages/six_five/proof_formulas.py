"""Command and size bounds for trees and positional walks."""

from esolangs.languages.six_five.generator import (
    _SIX_FIVE_MARKS,
    _SIX_FIVE_MAX_LABEL,
    _six_five_const,
    _six_five_loops,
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
    # A marked walk ends in two answer blocks; its decoder's path depends on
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


def _mark_codes(loops: int) -> list[tuple[int, int]]:
    """Return each mark level's value and count, commonest first."""
    return [(_SIX_FIVE_MARKS[k], 1 << loops - 1 - k) for k in range(loops)]


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Return F, the short trees' size, and M, a marked walk's beside its pairs.

    Trees are exhaustive to four inputs, then the shared tree count.
    """
    if n <= 5:
        return {"F": (19, 47, 71, 105, 163)[n - 1], "M": 0}
    loops = _six_five_loops(n - 1)
    marks = sum(
        count * (1 + len(_six_five_const(value))) for value, count in _mark_codes(loops)
    )
    direct = n - 1 - loops
    # Home 8, the odd lane's entry and exit 4, the decoder with equal keys 74.
    return {"F": 0, "M": marks + 17 * loops + 9 * direct + (1 << direct) - 1 + 86}


def workspace(n: int, program: str) -> int:
    """Worst bits of a walk, at the all-ones row.

    The pairs 0, 6, -5, -6 take one, three, four and four bits and the most
    frequent stores 0, so T/2 cells and the odd cells between cost at most
    2T.  Each of the n-1 walk reads leaves a 32 in its own odd cell, five
    bits over a blank.  Marks add their values and an odd cell each.  The
    home cell, the two cells left of it, the select and answer cells and the
    accumulator take the last 20; then the pointer, cursor and instruction.

    Past 29 inputs a plain walk keeps 2T + 2n - 1 cells of 0/1, n reads of
    8/9 and a landing cell, 2T + 5n + 6 in all, two more if guarded.
    """
    bits = n.bit_length() + len(_tokens(program)).bit_length()
    if "437A81" not in program:
        return 2 * (1 << n) + 6 * n + 6 + 2 * (n > _SIX_FIVE_MAX_LABEL) + bits
    loops = _six_five_loops(n - 1)
    marks = sum(count * (value.bit_length() + 1) for value, count in _mark_codes(loops))
    cells = (1 << n) + (2 << loops)
    return 2 * (1 << n) + marks + 5 * n + 15 + cells.bit_length() + bits
