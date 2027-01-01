"""Generated programs never move left of the start cell.

The page: "Negative memory addresses should NOT be assumed to exist".  The
interpreter still grows its tape left (the page lets it), so these runs use a
tape that ends at cell 0 and fail on any move past it.
"""

import random
from itertools import product

import pytest

import esolangs


def _modes(table: str) -> list[str]:
    """The table's program in the default, balanced and fixed-width layouts."""
    return [
        str(esolangs.generate("brainfuck", table).source),
        str(esolangs.generate("brainfuck", table, balance=True).source),
        str(esolangs.generate("brainfuck", table, width=20).source),
    ]


def _bounded(code: str, inputs: str) -> str:
    """Run ``code`` on a tape ending at cell 0; fail on a move left of it."""
    code = "".join(char for char in code if char in "+-<>[],.")
    jumps: dict[int, int] = {}
    open_: list[int] = []
    for at, char in enumerate(code):
        if char == "[":
            open_.append(at)
        elif char == "]":
            start = open_.pop()
            jumps[start], jumps[at] = at, start
    tape, head, pc, out, read = [0], 0, 0, [], iter(inputs)
    while pc < len(code):
        char = code[pc]
        if char == "+":
            tape[head] = (tape[head] + 1) % 256
        elif char == "-":
            tape[head] = (tape[head] - 1) % 256
        elif char == ">":
            head += 1
            if head == len(tape):
                tape.append(0)
        elif char == "<":
            head -= 1
            assert head >= 0, (code, inputs, pc)
        elif char == ",":
            tape[head] = ord(next(read))
        elif char == ".":
            out.append(chr(tape[head]))
        elif (char == "[") == (tape[head] == 0):
            pc = jumps[pc]
        pc += 1
    return "".join(out)


def _check(table: str, rows: list[int] | None = None) -> None:
    n = len(table).bit_length() - 1
    for mode, code in enumerate(_modes(table)):
        for row in range(1 << n) if rows is None else rows:
            answer = _bounded(code, format(row, f"0{n}b") if n else "")
            assert answer == table[row], (table, mode, row)


@pytest.mark.medium  # 276 tables, three modes, every row
def test_every_table_through_three_inputs_stays_right_of_the_start() -> None:
    for n in (1, 2, 3):
        for bits in product("01", repeat=1 << n):
            _check("".join(bits))


@pytest.mark.medium  # sampled rows of tables up to ten inputs
@pytest.mark.parametrize("n", [4, 5, 6, 8, 10])
def test_larger_tables_stay_right_of_the_start(n: int) -> None:
    rng = random.Random(n)
    size = 1 << n
    tables = ["".join(rng.choice("01") for _ in range(size)) for _ in range(3)]
    # Structured tables whose routes lay empty cells at the start: a greater
    # than (weighted sum) and parity (weighted sum, every cell visited).
    half = n // 2
    tables.append(
        "".join(str(int(r >> half > r & ((1 << half) - 1))) for r in range(size))
    )
    tables.append("".join(str(bin(r).count("1") & 1) for r in range(size)))
    for table in tables:
        rows = None if n <= 6 else sorted({0, size - 1, *rng.sample(range(size), 12)})
        _check(table, rows)
