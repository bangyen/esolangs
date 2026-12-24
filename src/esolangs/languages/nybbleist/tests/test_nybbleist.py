"""Nybbleist byte framing, bracket history and selector lanes."""

import esolangs
from esolangs.languages.nybbleist.interpreter import run
from esolangs.languages.nybbleist.tests.oracle_checks import check_raw_nybbleist
from esolangs.languages.nybbleist.walk import walked
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import assert_three_parts, assert_two_halves
from tests.support.witness_tables import SMALL_TABLES, row_bits, witnesses


def test_nybbleist_execution() -> None:
    for source, stdin, expected in (
        ("*7#1#1>X!3X@ [|%0 >X +X1 *X !3X #2 :0 *3 :2]1", "", "47"),
        ("[!41]1#1@", "", "AA"),
        ("!414", "", "A@"),
        ("*E2<X>Y$&YF-XF!XY!4@", "", "1@"),
        ("?X?Y*X~X1~X1~X1~X1<X-X1*X:1>X-Y1!XY@", "@", "O"),
    ):
        io = ScriptedIO(stdin)
        run(source, io)
        assert io.getvalue() == expected

    for table in (*SMALL_TABLES, *witnesses(3), *witnesses(4), *witnesses(5)):
        n = len(table).bit_length() - 1
        program = esolangs.prepare("Nybbleist", esolangs.generate("Nybbleist", table))
        for row, answer in enumerate(table):
            stdin = esolangs.encode_inputs("Nybbleist", row_bits(row, n))
            result = program.run(stdin=stdin + "Q").unwrap()
            assert (result.output, result.input_reads, result.input_position) == (
                answer,
                n,
                n,
            ), (table, row)


def test_nybbleist_model() -> None:
    check_raw_nybbleist()


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 1,345 chars as one lookup."""
    assert_two_halves("Nybbleist", 248)
    # Three tables of four inputs xored: 278 chars as two lookups.
    assert_three_parts("Nybbleist", 232)
    _check_walks()


def _check_walks() -> None:
    """A state is a block; an ignored input's token has it repeat."""
    for rule, sizes in (
        (lambda row: row & row >> 1 > 0, (63, 67)),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, (107, 111)),
    ):
        for n, size in zip((8, 12), sizes, strict=True):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            assert len(esolangs.generate("Nybbleist", table).source) == size
        for n, kept in (
            (5, (0, 1, 2, 3, 4)),
            (6, (0, 2, 3)),
            (6, (1, 2, 4)),
            (6, (2, 3, 4, 5)),
        ):
            core = "".join(str(int(rule(row))) for row in range(1 << len(kept)))
            code = walked(core, kept, n)
            assert code is not None
            for row in range(1 << n):
                bits = f"{row:0{n}b}"
                io = ScriptedIO(bits)
                run(code, io)
                assert io.getvalue() == core[int("".join(bits[i] for i in kept), 2)]
