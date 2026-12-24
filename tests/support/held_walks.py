"""Walks over inputs held on a tape, run row by row."""

from collections.abc import Callable, Iterable, Iterator

import esolangs
from esolangs.generation.held_walk import held_walks
from tests.support.witness_tables import row_bits


def two_number_tables() -> Iterator[tuple[int, str]]:
    """Yield two numbers' tables: even and odd counts, then ignored inputs."""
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
            yield n, table


def check_walks(
    language: str,
    walks: Callable[[str, int], Iterable[str]],
    count: int,
    arity: int | None = None,
) -> None:
    """Run each of the ``count`` programs ``walks`` gives a table on every row."""
    for n, table in two_number_tables():
        if arity not in (None, n):
            continue
        programs = [*walks(table, n)]
        assert len(programs) == count
        for program in programs:
            for row in range(1 << n):
                stdin = esolangs.encode_inputs(language, row_bits(row, n))
                output = esolangs.run(language, program, stdin=stdin).unwrap().output
                answer = esolangs.read_answer(language, output)
                assert answer == table[row], (table, row)


def check_held_walks(language: str) -> None:
    """Check brainfuck's three orders."""

    def programs(table: str, n: int) -> Iterator[str]:
        for walks in held_walks(table, n):
            yield min(walks, key=len) + ">++++++[<++++++++>-]<."

    check_walks(language, programs, 3)
