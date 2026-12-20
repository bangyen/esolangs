"""Longest feasible execution of a generated Smallfuck template."""

from esolangs.languages.smallfuck.lookup import suffix_bits
from esolangs.runtime.brackets import match_brackets

type _State = tuple[int, int, int, int]


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Resolve each independent input bit only when a loop first tests it."""
    prefix = len(">>*<<") if program.startswith(">>*<<") else 0
    bit_two = 1 << 2 if prefix else 0
    # Both setters take four commands, including the zero setter's no-op.
    cursor = prefix + 4 * n
    unknown = sum(1 << (3 * level) for level in range(n))
    pending: list[tuple[_State, int]] = [((cursor, 3 * n, bit_two, unknown), cursor)]
    brackets = match_brackets(program)
    reached: dict[_State, int] = {}
    longest = 0
    while pending:
        state, commands = pending.pop()
        cursor, pointer, ones, unknown = state
        if cursor == len(program):
            longest = max(longest, commands)
            continue
        if commands <= reached.get(state, -1):
            continue
        reached[state] = commands
        command = program[cursor]
        cell = 1 << pointer
        if command == "*":
            # A flipped but untested input is still independently 0 or 1.
            ones ^= cell & ~unknown
        elif command == ">":
            pointer += 1
        elif command == "<":
            pointer -= 1
        elif command in "[]":
            if unknown & cell:
                unknown ^= cell
                value_on_jump = ones | cell if command == "]" else ones
                pending.append(
                    (
                        (brackets[cursor] + 1, pointer, value_on_jump, unknown),
                        commands + 1,
                    )
                )
                if command == "[":
                    ones |= cell
            elif bool(ones & cell) == (command == "]"):
                cursor = brackets[cursor]
        pending.append(((cursor + 1, pointer, ones, unknown), commands + 1))
    return {"E": longest}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Count full prefix forks, word tours and the address-dependent copies."""
    if n <= 5:
        return {"F": (16, 83, 136, 239, 429)[n - 1]}
    k = suffix_bits(n)
    h = n - k
    w = 1 << k
    rows = 1 << n
    reach = max(w + 1, 3 * k)  # From cell 3h to the moved suffix bits.
    fixed = 13 * n + h * (h + 12) + k * (2 * h + 10 - k) + (k + 6) * w - 41
    return {
        "F": 3 * rows // 2 + 15 * (rows >> k) + (4 * k + 2) * reach + fixed,
    }


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """R: the last cell reached, a word's suffix bits past its last mark."""
    if n <= 5:
        return {"R": 3 * n}
    k = suffix_bits(n)
    return {"R": max(3 * n, 3 * (n - k) + (1 << k) + 1) + k - 1}
