"""brainif generator tests."""

import random

import pytest

import esolangs
from esolangs import run as execute
from esolangs.languages.brainif import generator as boolean
from esolangs.languages.brainif.bank import word_bank
from esolangs.runtime.io import ScriptedIO
from tests.generators.boolean_runners import _runner, assert_runner_rows
from tests.support.event_io import ReadFirstIO
from tests.support.witness_tables import witnesses

run_brainif = _runner("brainif", lines=True)


def test_constant_subtrees_fold() -> None:
    """A constant slice stops the branching, though not the reads."""
    sizes = [len(boolean.brainif(t)) for t in ("11111111", "11110000", "10010110")]
    assert sizes == sorted(set(sizes))


def test_all_small_tables_execute() -> None:
    from esolangs.languages.brainif.interpreter import run

    for n in range(1, 4):
        for table in witnesses(n):
            program = boolean.brainif(table)
            for row, expected in enumerate(table):
                bits = list(format(row, f"0{n}b"))
                io = ScriptedIO("".join(bits) + "sentinel")
                run(program.splitlines(), io)
                assert io.getvalue() == expected
                assert io.input_str() == "sentinel"


def test_public_and_larger_samples() -> None:
    for n in range(2, 7):
        table = "".join(str((row * 73 + row // 3) % 2) for row in range(2**n))
        program = esolangs.generate("BrainIf", table).source
        for row in [0, 1, 2**n // 3, 2**n - 1]:
            stdin = format(row, f"0{n}b")
            assert (
                execute("BrainIf", program, stdin=stdin).unwrap().output == table[row]
            )
            assert (
                execute("BrainIf", str(program), stdin=stdin).unwrap().output
                == table[row]
            )


def test_a_jump_line_the_next_group_repeats_is_left_out() -> None:
    """Every row of a bank whose groups share most of their words."""
    rng = random.Random(8)
    words = [rng.choice(["0110", "0110", "1000", "0111"]) for _ in range(64)]
    table = "".join(words)
    program = word_bank(table)
    assert program is not None
    jumps = sum(
        f"if {i} goto " in line for i in range(8) for line in program.split("\n")
    )
    assert jumps < len(words)
    for row, expected in enumerate(table):
        assert run_brainif(program, list(f"{row:08b}")) == expected


@pytest.mark.parametrize("off", [(), ("_SPARSE",), ("_CHAINED",), ("_INTO_OUTS",)])
def test_every_bank_layout_answers_every_row(
    off: tuple[str, ...], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sparse entries, chained words and pairs into the outs, each off or not."""
    from esolangs.languages.brainif import bank

    for name in off:
        monkeypatch.setattr(bank, name, False)
    rng = random.Random(7)
    dense = "".join(rng.choice("01") for _ in range(128))
    # An ignored input before the last two keeps the words from chaining.
    ignored = "".join(dense[row >> 2 << 1 | row & 1] for row in range(128))
    for table in (dense, ignored):
        program = word_bank(table)
        assert program is not None
        for row, expected in enumerate(table):
            stdin = esolangs.encode_inputs("BrainIf", [int(b) for b in f"{row:07b}"])
            result = execute("BrainIf", program, stdin=stdin).unwrap()
            assert (result.output, result.input_reads) == (expected, 7)


def test_bank_layouts_are_shorter_than_without_them(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each piece off lengthens the n=7 random 1847 bank."""
    from esolangs.languages.brainif import bank

    table = format(random.Random(1847).getrandbits(128), "0128b")
    full = len(word_bank(table) or "")
    for name in ("_SPARSE", "_CHAINED", "_INTO_OUTS"):
        with monkeypatch.context() as patch:
            patch.setattr(bank, name, False)
            assert len(word_bank(table) or "") > full, name


def test_constants_read_first_and_leave_the_next_record(
    subtests: pytest.Subtests,
) -> None:
    for n in [1, 3, 4, 5, 6, 8, 12, 13]:
        with subtests.test(n=n):
            from esolangs.languages.brainif.interpreter import run

            for bit in "01":
                for options in ({}, {"width": 1}, {"balance": True}):
                    program = esolangs.generate(
                        "BrainIf", bit * (1 << n), **options
                    ).source
                    if not options:
                        tree, walk = (770, 916) if bit == "0" else (11, 175)
                        assert len(program) == min(28 * n + tree, 15 * n + walk)
                    rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
                    for row in rows:
                        io = ReadFirstIO(format(row, f"0{n}b") + "Q", expected=n)
                        run(program.splitlines(), io)
                        assert io.getvalue() == bit
                        assert io.reads == n
                        assert io.input_char() == ord("Q")


def test_emitted_spelling_and_targets_match_the_spec() -> None:
    for table in ("00", "11", "0001", "0" * 31 + "1"):
        lines = boolean.brainif(table).splitlines()
        for line in lines:
            _, _, command = line.split(maxsplit=2)
            if command.startswith("goto "):
                assert 1 <= int(command.split()[1]) <= len(lines)
            else:
                assert command in {
                    "increment",
                    "move left",
                    "move right",
                    "input",
                    "output",
                }
        assert_runner_rows(run_brainif, "\n".join(lines), table)
