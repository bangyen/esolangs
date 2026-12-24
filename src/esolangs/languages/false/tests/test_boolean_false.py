"""false generator tests."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run as execute
from esolangs.generation.projection import essential_inputs, input_weights
from esolangs.languages.false import generator as boolean
from esolangs.languages.false.generator import false
from esolangs.languages.false.interpreter import run
from esolangs.languages.false.tests.resource_witnesses import packed_size_witness
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
    assert_constant_roots,
    assert_saved_rows,
    verify_generated,
)
from tests.support.held_walks import check_walks
from tests.support.witness_tables import row_bits, witnesses


def test_false_three_input_total() -> None:
    """Every input that matters is read by position; all 256 tables' size."""

    assert_analysis_complement("FALSE", "read_at")
    assert sum(len(false(f"{value:08b}")) for value in range(256)) == 5031


def test_false_xor_uses_a_literal_mask() -> None:
    """Osgood's interpreter represents variable references as string keys."""

    assert "+1&" in false("0110")
    assert "+b&" not in false("0110")


@pytest.mark.medium
def test_false_lookup_and_cached_formula() -> None:
    _check_lookup_and_cached_formula()
    for n in (4, 6):
        for value in (0x6996, 0x1234ABCD5678EF01):
            table = format(value % 2**2**n, f"0{2**n}b")
            assert verify_generated("FALSE", table), table


@pytest.mark.medium
def test_an_input_past_the_alphabet_leaves_the_answers_on_the_stack(
    monkeypatch,
) -> None:
    """No variable is left for it, so the row picks its answer."""
    table = format(random.Random(0).getrandbits(512), "0512b")
    monkeypatch.setattr("esolangs.languages.false.generator.machine", lambda *_: None)
    # Simulate a high input position without constructing a 2**27-entry table.
    monkeypatch.setattr(
        "esolangs.languages.false.generator.essential_inputs", lambda *_: [26]
    )

    def reject_expression(*_args, **_kwargs):
        raise AssertionError("expression variable exceeds the alphabet")

    monkeypatch.setattr(
        "esolangs.languages.false.generator._expression", reject_expression
    )
    # The simulated position has no projection to fold or list.
    monkeypatch.setattr(
        "esolangs.languages.false.generator._symmetric", lambda *_: None
    )
    monkeypatch.setattr("esolangs.languages.false.generator._listed", lambda *_: [])
    # Every input counts, whatever the simulated position says.
    monkeypatch.setattr(
        boolean, "input_weights", lambda table, n, **_: input_weights(table, n)
    )
    program = false(table)
    assert program.startswith(" ".join(reversed(table)) + "^256*")
    for row in (0, 1, 127, 255, 511):
        output = (
            execute(
                "FALSE",
                program,
                stdin=f"{row:09b}",
                limits=esolangs.ExecutionLimits(max_steps=10000),
            )
            .unwrap()
            .output
        )
        assert output == table[row]


@pytest.mark.medium
def test_false_single_character_floor_executes_every_small_table() -> None:
    for n in range(1, 4):
        for table in witnesses(n):
            program = esolangs.generate("FALSE", table, width=1).source
            assert max(map(len, program.splitlines())) == 1
            for row, expected in enumerate(table):
                stdin = format(row, f"0{n}b")
                assert (
                    execute(
                        "FALSE",
                        program,
                        stdin=stdin,
                        limits=esolangs.ExecutionLimits(max_steps=100_000),
                    )
                    .unwrap()
                    .output
                    == expected
                )


def test_folding_shortens_a_constant_table() -> None:
    """A table whose rows agree collapses below one that folds nothing."""
    assert_constant_roots("FALSE", run)
    assert len(false("00000000")) < len(false("01101001"))


def _check_lookup_and_cached_formula() -> None:
    from esolangs.languages.false.descriptor import LANGUAGE
    from esolangs.languages.false.generator import (
        _balance,
        _expression,
        _lookup,
        _OrderedExpression,
    )

    language = esolangs.Language("FALSE")
    observed = set()
    parts = _OrderedExpression._parts

    def ordered_parts(formula, table, positions):
        observed.add(len(table))
        result = parts(formula, table, positions)
        assert all(isinstance(part, str) or part[1] == positions[1:] for part in result)
        return result

    for witness in construction_boundaries(language.name)["ordered_formula"]:
        table = witness.table()
        observed.clear()
        with patch.object(_OrderedExpression, "_parts", ordered_parts):
            artifact = language.generate(table)
        assert len(table) in observed
        assert_saved_rows(
            language, artifact, table, (0, 1, len(table) // 2, len(table) - 1)
        )

    cases = [
        (5, table) for table in ("1" + "0" * 31, "0" * 31 + "1", "1" * 32, "01" * 16)
    ]
    cases.append((6, "01" * 32))
    for n, table in cases:
        program = _lookup(table, n, list(range(n)))
        assert LANGUAGE.backend.wrap is not None
        for source in (
            program,
            _balance(program),
            LANGUAGE.backend.wrap(program, 1),
        ):
            for row, expected in enumerate(table):
                io = ScriptedIO(f"{row:0{n}b}7")
                run(source, io)
                assert io.getvalue() == expected
                assert io.reads == n
                assert io.past_end == 0
                assert io.input_char() == ord("7")
    for source, expected in (
        ("' .", "32"),
        ("'\n.", "10"),
        ("123456789.", "123456789"),
    ):
        for width in (1, 2, 7):
            io = ScriptedIO("")
            run(LANGUAGE.backend.wrap(source, width), io)
            assert io.getvalue() == expected
    table = "".join(str(int(row.bit_count() >= 3)) for row in range(128))
    program = _expression(table, 7, list(range(7)))
    assert ";!" in program
    assert ";!" not in _OrderedExpression(dict(enumerate("abcdefg"))).text(
        table, tuple(range(7)), budget=0
    )
    uncached = _OrderedExpression(dict(enumerate("abcdefghijklmnopqrstuvwxyz"))).text(
        table, tuple(range(7))
    )
    assert ";!" not in uncached
    uncached = "".join(f"^1&{letter}:" for letter in "abcdefg") + uncached + "."
    for source in (program, uncached):
        for row, expected in enumerate(table):
            io = ScriptedIO(f"{row:07b}")
            run(source, io)
            assert io.getvalue() == expected
            assert io.reads == 7


@pytest.mark.medium
@pytest.mark.parametrize("n", list(range(5, 16)))
def test_packed_size_witness_runs(n: int) -> None:
    table = packed_size_witness(n)
    # At n = 5 a weighted sum's answers are 5 shorter and a walk 10; to n = 6 a
    # list of rows is 14 or more.
    with (
        patch.object(boolean, "_listed", return_value=[]),
        patch.object(boolean, "signed_sums", return_value=[]),
        patch.object(boolean, "machine", return_value=None),
    ):
        program = esolangs.generate("FALSE", table)
    picked = min(n - 5, 4)
    branches = (1 << (n - 5 - picked)) - 1
    size = 5 * n + 48 + 11 * (1 << (n - 5)) + (5 * picked - 2) * (n > 5) + 5 * branches
    assert len(program.source) == size
    # At most four of the bits are picked; equal sizes may branch more.
    assert program.source.count("O") == (n > 5)
    assert branches <= program.source.count("]?") < 1 << (n - 5)
    for row in (0, 1, 1 << (n - 1), (1 << n) - 1):
        assert (
            execute("FALSE", program.source, stdin=f"{row:0{n}b}").unwrap().output
            == table[row]
        )


def test_two_numbers_are_tested_in_step() -> None:
    """Whether a and b share no bit, then the parity of a & b, inputs 0 and 7 idle."""
    rules = (
        (lambda a, b: a & b == 0, 187),
        (lambda a, b: (a & b).bit_count() & 1, 194),
    )
    for rule, size in rules:
        table = "".join(
            "01"[bool(rule(row >> 7 & 63, row & 63))] for row in range(1 << 14)
        )
        # A walk is shorter still.
        with patch.object(boolean, "_stepped", return_value=None):
            artifact = esolangs.generate("FALSE", table)
        assert len(artifact.source) == size
        # 1,021 is odd, so the rows meet both values of every input.
        for row in range(0, 1 << 14, 1021):
            bits = [row >> (13 - i) & 1 for i in range(14)]
            assert artifact.evaluate(bits).answer == table[row]


def test_few_states_are_walked_to_the_end_of_input() -> None:
    """The loop's one size fits any number of inputs, and it reads each once."""
    from esolangs.generation.machine import machine

    for word, size in (("11", 30), ("101", 38)):
        for n in (4, 7):
            rows = [f"{row:0{n}b}" for row in range(1 << n)]
            table = "".join(str(int(word in row)) for row in rows)
            found = machine(table)
            assert found is not None
            program = boolean._walk(found)
            assert len(program) == size
            for row, answer in zip(rows, table, strict=True):
                io = ScriptedIO(row)
                run(program, io)
                assert io.getvalue() == answer
                assert io.reads == n
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert len(false(adjacent)) == 30


def _stepped(table: str, n: int) -> list[str]:
    program = boolean._stepped(table, n, essential_inputs(table, n))
    return [] if program is None else [program]


@pytest.mark.medium
def test_two_numbers_are_walked_in_step() -> None:
    """The second number has to come last: the loop reads to the end of input."""
    check_walks("FALSE", _stepped, 1, arity=4)
    check_walks("FALSE", _stepped, 0, arity=7)
    # Inputs 0 and 2 are one number, 4 and 5 the other; 1 and 3 are ignored.
    rows = [row_bits(row, 6) for row in range(64)]
    table = "".join(str(int(bits[0] & bits[4] | bits[2] & bits[5])) for bits in rows)
    (program,) = _stepped(table, 6)
    for bits, answer in zip(rows, table, strict=True):
        io = ScriptedIO("".join(map(str, bits)))
        run(program, io)
        assert (io.getvalue(), io.reads) == (answer, 6)


def _holding(rows: set[int], n: int) -> str:
    return "".join("01"[row in rows] for row in range(1 << n))


@pytest.mark.medium
def test_few_rows_or_few_changes_are_listed() -> None:
    """Sixteen random ones, all but them, and four runs of ones, at n=10."""
    ones = set(random.Random(1).sample(range(1 << 10), 16))
    runs = {row for start in (99, 350, 520, 830) for row in range(start, start + 64)}
    for rows, size, other in ((ones, 93, 94), (runs, 86, 85)):
        table = _holding(rows, 10)
        for shown, length in (
            (table, size),
            (table.translate({48: "1", 49: "0"}), other),
        ):
            artifact = esolangs.generate("FALSE", shown)
            assert len(artifact.source) == length
            for row in range(0, 1 << 10, 7):
                assert artifact.evaluate(row_bits(row, 10)).answer == shown[row]


def test_a_listed_product_never_wraps_to_zero() -> None:
    """The index of row 48 of twelve inputs is 3 * 2**16, and so is its gap."""
    table = _holding({48, 1072}, 12)
    for program in boolean._listed(table, 12, list(range(12)), 99):
        for row in (0, 47, 48, 49, 1072, 4095):
            io = ScriptedIO(f"{row:012b}")
            run(program, io)
            assert io.getvalue() == table[row], (program, row)


def test_a_pushed_list_keeps_its_numbers_apart() -> None:
    """A quoted apostrophe is no opening quote, nor a quoted digit a number."""
    for entries in ([19, 1, 39, 1], [7, 49, 7, 48], [126, 127, 33, 32], [1, 1, 10]):
        io = ScriptedIO("")
        run(boolean._pushes(entries) + ".10," * len(entries), io)
        assert [int(line) for line in io.getvalue().split()] == entries


def test_a_list_is_never_wider_than_asked() -> None:
    table = _holding({3, 77, 200}, 8)
    for width in range(1, 9):
        program = false(table, width)
        assert max(map(len, program.splitlines())) <= max(width, 2)
        for row in (0, 3, 77, 200, 255):
            io = ScriptedIO(f"{row:08b}")
            run(program, io)
            assert io.getvalue() == table[row]


@pytest.mark.medium
def test_lists_reach_the_first_and_the_last_row() -> None:
    """The index stops at 0, which is also where row 0 starts."""
    for n in (1, 2, 5, 8):
        last = (1 << n) - 1
        rows = {0, 1, last - 1, last}
        for ones in ({0}, {last}, {0, last}, {0, 1}, set(range(last))):
            table = _holding(ones, n)
            if len(ones) > last:
                continue
            for program in boolean._listed(table, n, list(range(n)), 1 << n + 1):
                for row in rows:
                    io = ScriptedIO(f"{row:0{n}b}")
                    run(program, io)
                    assert io.getvalue() == table[row], (program, row)
        # A constant table has nothing to list.
        for table in ("0" * (last + 1), "1" * (last + 1)):
            assert (
                esolangs.generate("FALSE", table).evaluate([0] * n).answer == table[0]
            )
