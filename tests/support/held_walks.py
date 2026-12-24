"""Walks over inputs held on a brainfuck tape, run row by row."""

import esolangs
from esolangs.generation.held_walk import held_walks


def check_held_walks(language: str, *, flat: bool) -> None:
    """Odd counts, ignored inputs, and the step looped or written out."""
    # a & b shares a bit, a < b, a's ones not in b are 0 mod 3.
    rules = (
        lambda a, b: a & b != 0,
        lambda a, b: a < b,
        lambda a, b: (a & ~b).bit_count() % 3 == 0,
    )
    for n, used in ((4, [0, 1, 2, 3]), (5, [0, 1, 2, 3, 4]), (7, [1, 2, 4, 5])):
        half = (len(used) + 1) // 2
        for rule in rules:
            table = ""
            for row in range(1 << n):
                bits = [row >> (n - 1 - at) & 1 for at in used]
                a, b = (
                    sum(bit << at for at, bit in enumerate(part))
                    for part in (bits[:half], bits[half:])
                )
                table += str(int(rule(a, b)))
            orders = [*held_walks(table, n, flat=flat)]
            assert len(orders) == 3
            for walks in orders:
                program = min(walks, key=len) + ">++++++[<++++++++>-]<."
                for row in range(1 << n):
                    result = esolangs.run(language, program, stdin=f"{row:0{n}b}")
                    assert result.unwrap().output == table[row], (table, row)
