"""Executed deterministic chunk expansion for narrow Thue sources."""

import itertools
import random
from collections.abc import Iterable
from dataclasses import replace
from math import isqrt
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.grid import grid_width
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.thue import generator as boolean
from esolangs.languages.thue.generator import thue
from esolangs.languages.thue.interpreter import _Machine, _matches
from esolangs.languages.thue.interpreter import run as run_thue
from esolangs.runtime.io import ScriptedIO
from esolangs.runtime.randomness import Seeded
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.generators.reader_support import _TABLES
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_saved_rows,
    assert_two_halves,
    constant_programs,
)
from tests.support.witness_tables import asymmetric, dense, parity, witnesses
from tests.support.witness_tables import row_bits as _bits


def test_short_tree_interns_constant_residuals() -> None:
    _check_constants()
    program = boolean._thue_short_tree("0" * 8)
    assert len(program.splitlines()) == 13
    _execute_rows("0" * 8, 1, range(8))


def _execute_rows(table: str, width: int | None, rows: Iterable[int]) -> None:
    n = len(table).bit_length() - 1
    program = esolangs.generate("Thue", table, width=width).source
    for row in rows:
        io = ScriptedIO("\n".join(f"{row:0{n}b}"))
        machine = _Machine(program, io, Seeded(row))
        rules = [(rule, frozenset(rule[0])) for rule in machine.rules]
        for _ in range(5 * len(table) + 4 * n + 10):
            if machine.halted:
                break
            # A rule needs all its characters present: 8 of 70 at n=13, where
            # searching for every rule was over half the row's 9 s.
            present = set(machine.state)
            live = tuple(rule for rule, needs in rules if needs <= present)
            assert len(_matches(machine.state, live)) == 1
            machine.step()
        assert machine.halted
        assert io.getvalue() == table[row]
        assert io.reads == n


@pytest.mark.medium
@pytest.mark.parametrize("width", [1, 9, 10, 13])
def test_narrow_sources_execute_every_three_input_table(width: int) -> None:
    if width == 1:
        language = esolangs.Language("Thue")
        cases = construction_boundaries(language.name)[
            "narrow_constant_layout_arity_cutoff"
        ]
        for witness in cases:
            table = witness.table()
            with patch.object(boolean, "_tables", wraps=boolean._tables) as layouts:
                artifact = language.generate(table, width=1)
            assert layouts.call_count == int(witness.arity == 3)
            assert_saved_rows(language, artifact, table, range(len(table)))

        for witness in construction_boundaries(language.name)[
            "narrow_constant_chunk_cutoff"
        ]:
            table = witness.table()
            with patch.object(
                boolean, "_chunk_marker", wraps=boolean._chunk_marker
            ) as marker:
                artifact = language.generate(table, width=8)
            assert marker.called == (witness.arity == 7)
            assert max(map(len, artifact.source.splitlines())) == 8
            assert_saved_rows(language, artifact, table, (0, len(table) - 1))

    for table in witnesses(3):
        floor = max(map(len, thue(table, 1).splitlines()))
        assert max(map(len, thue(table, width).splitlines())) <= max(width, floor)
        _execute_rows(table, width, range(8))


def test_layout_never_widens_the_natural_source() -> None:
    for n in range(1, 9):
        table = "".join(str(row.bit_count() & 1) for row in range(1 << n))
        natural = max(map(len, thue(table).splitlines()))
        for width in range(1, natural + 2):
            assert max(map(len, thue(table, width).splitlines())) <= natural
    for table in ("01", "0110", "01101001"):
        plain = thue(table)
        natural = max(map(len, plain.splitlines()))
        for width in (natural, natural + 1):
            assert thue(table, width) == plain
        for width in range(1, natural):
            assert max(map(len, thue(table, width).splitlines())) <= max(width, 9)
            _execute_rows(table, width, range(len(table)))


@pytest.mark.medium
def test_expansion_crosses_name_widths_without_rewrite_collisions() -> None:
    for n in (4, 6, 8):
        table = "".join(str(row.bit_count() & 1) for row in range(1 << n))
        for width in (1, 13, 40, 80):
            program = thue(table, width)
            if width < len(table) + 3:
                assert max(map(len, program.splitlines())) < len(table) + 3
            _execute_rows(table, width, (0, 1, len(table) // 2, len(table) - 1))


@pytest.mark.medium
def test_chunk_bounds_stay_narrower_across_marker_digit_boundaries() -> None:
    """Expansion needs T>=8; its bound max(width,9,3d+3) is below T+3."""
    for n, floor in ((3, 7), (6, 9), (13, 12)):
        table = parity(n) if n < 6 else dense(n)
        natural = max(map(len, thue(table).splitlines()))
        assert max(map(len, thue(table, 1).splitlines())) == floor
        for width in (1, natural - 1):
            assert max(map(len, thue(table, width).splitlines())) < natural
        if n < 13:
            _execute_rows(table, 1, (0, len(table) - 1))


@pytest.mark.medium
@pytest.mark.parametrize("row", [0, (1 << 13) - 1])
def test_a_chunked_row_executes_at_thirteen_inputs(row: int) -> None:
    """A test each: a row takes 4 s of CPU."""
    _execute_rows(dense(13), 80, (row,))


@pytest.mark.medium
def test_short_tree_executes_one_and_two_input_tables() -> None:
    """Every rewrite is unique, including constant tables, and reads in order."""
    for n in (1, 2):
        for value in range(1 << (1 << n)):
            table = format(value, f"0{1 << n}b")
            assert max(map(len, thue(table, 1).splitlines())) == 7
            _execute_rows(table, 1, range(1 << n))
    assert len(thue("0110", 1)) == 90


def test_thue_counts_the_emitted_rules() -> None:
    """The plain layout emits 19 rules, 23 with pairs."""
    for table, count in (("0010" * 4, 19), (dense(7), 23)):
        with (
            patch.object(boolean, "signed_lookups", return_value=[]),
            patch.object(boolean, "walked", return_value=None),
        ):
            lines = boolean.thue(table).splitlines()
        assert len(lines[: lines.index("::=")]) == count, table


def test_thue_spells_the_table_once_and_its_rules_are_fixed() -> None:
    """From four inputs, the table plus a constant: ``T + 187`` characters."""
    # Row 1 flipped leaves two classes; without their count, the lookup.
    with (
        patch.object(boolean, "counted_lookup", return_value=None),
        patch.object(boolean, "signed_lookups", return_value=[]),
        patch.object(boolean, "walked", return_value=None),
    ):
        sizes = [len(boolean.thue(asymmetric(n)[0])) for n in (4, 5, 6)]
    assert sizes == [2**n + 187 for n in (4, 5, 6)]


def test_one_rule_a_row_through_three_inputs() -> None:
    """Asymmetric tables take ``(n + 7)T + 18n - 4`` characters; counts are no longer.

    A table symmetric on its essential inputs counts them; through two inputs
    the count loses and the row rules tie.
    """
    for n in (1, 2, 3):
        width = 1 << n
        rows, counted = set(), set()
        for value in range(1, (1 << width) - 1):
            table = f"{value:0{width}b}"
            used = essential_inputs(table, n)
            # Every one-input table is symmetric, but counting loses there.
            plain = (
                n == 1 or counted_outputs(read_at(table, used, n), len(used)) is None
            )
            with (
                patch.object(boolean, "counted_lookup", return_value=None),
                patch.object(boolean, "signed_lookups", return_value=[]),
                patch.object(boolean, "walked", return_value=None),
            ):
                (rows if plain else counted).add(len(boolean.thue(table)))
        assert rows == {(n + 7) * width + 18 * n - 4}
        assert all(size <= (n + 7) * width + 18 * n - 4 for size in counted)
    total = sum(len(boolean.thue(f"{value:08b}")) for value in range(256))
    assert total == 25632


def test_thue_answers_the_same_under_every_draw(subtests: pytest.Subtests) -> None:
    """Three seeds and the unseeded ``secrets`` draw agree, row by row."""
    for table in _TABLES:
        with subtests.test(table=table):
            n = len(table).bit_length() - 1
            program = boolean.thue(table)
            _execute_rows(table, None, range(1 << n))
            for row in range(1 << n):
                stdin = "".join(f"{bit}\n" for bit in _bits(row, n))
                answers = set()
                for rng in (Seeded(0), Seeded(1), Seeded(9), None):
                    io = ScriptedIO(stdin)
                    run_thue(program, io, rng)
                    answers.add(io.getvalue())
                assert answers == {table[row]}, (table, row, answers)


@pytest.mark.medium
def test_an_ignored_input_reads_without_halving() -> None:
    """Its round is an ``S`` in the queue: read, delete, nothing to draw."""
    inner = "".join(str((row * 73 + row // 3) & 1) for row in range(64))
    # Seven inputs, the third ignored: 64 entries, not 128.
    table = "".join(inner[row >> 5 << 4 | row & 15] for row in range(128))
    with (
        patch.object(boolean, "counted_lookup", return_value=None),
        patch.object(boolean, "signed_lookups", return_value=[]),
        patch.object(boolean, "walked", return_value=None),
    ):
        program = boolean.thue(table)
        assert "SR::=MR" in program
        assert len(program) < len(boolean.thue(inner)) + 50
    for row in range(0, 128, 5):
        io = ScriptedIO("".join(f"{bit}\n" for bit in _bits(row, 7)))
        machine = _Machine(program, io, Seeded(row))
        while not machine.halted:
            assert len(_matches(machine.state, machine.rules)) == 1
            machine.step()
        assert io.getvalue() == table[row]
        assert io.reads == 7


@pytest.mark.medium
def test_thue_contracted_heads_keep_a_unique_rewrite() -> None:
    """Ready and waiting symbols leave exactly one rewrite before each read."""
    assert max(map(len, boolean.thue("0110", 1).splitlines())) == 7
    for n in range(1, 4):
        for value in range(1 << (1 << n)):
            table = format(value, f"0{1 << n}b")
            program = boolean.thue(table, 1)
            for row, expected in enumerate(table):
                stdin = "".join(f"{bit}\n" for bit in _bits(row, n))
                io = ScriptedIO(stdin)
                machine = _Machine(program, io, Seeded(row))
                while not machine.halted:
                    assert len(_matches(machine.state, machine.rules)) == 1
                    machine.step()
                assert io.getvalue() == expected


@pytest.mark.medium
def test_thue_fixed_width_chunk_names_expand_before_reading() -> None:
    """The marker alphabet excludes every table and control symbol."""
    for n in range(4, 7):
        table = "".join(
            str((row * 17 + row // 3).bit_count() % 2) for row in range(1 << n)
        )
        with patch.object(boolean, "walked", return_value=None):
            program = boolean.thue(table, 1)
        assert max(map(len, program.splitlines())) == 9
        for row, expected in enumerate(table):
            stdin = "".join(f"{bit}\n" for bit in _bits(row, n))
            io = ScriptedIO(stdin)
            machine = _Machine(program, io, Seeded(row))
            while not machine.halted:
                assert len(_matches(machine.state, machine.rules)) == 1
                machine.step()
            assert io.getvalue() == expected


def test_narrow_layouts_drop_ignored_inputs() -> None:
    """Chunked sources drop ignored inputs and stay deterministic."""
    small = "0110"
    table = "".join(small[r >> 1 & 2 | r & 1] for r in range(32))
    full = "0110100110010110" + "0110100110010111"
    for width in (1, 8):
        assert len(thue(table, width)) < 0.8 * len(thue(full, width))
        _execute_rows(table, width, (0, 5, 18, 31))


def test_a_constant_half_is_stored_once_and_stays_deterministic() -> None:
    """The fold's one-entry collapse still reads every line, one rule a step."""
    half = "01101001"
    tables = (half + "0" * 8, "1" * 8 + half, half[:4] * 2 + "1" * 8)
    for table, width in itertools.product(tables, (None, 8)):
        fold = boolean._fold(table)
        assert fold is not None
        program = boolean._thue_layout(*fold, 0, width)
        n = len(table).bit_length() - 1
        for row in range(len(table)):
            io = ScriptedIO("\n".join(f"{row:0{n}b}"))
            machine = _Machine(program, io, Seeded(row))
            while not machine.halted:
                assert len(_matches(machine.state, machine.rules)) == 1
                machine.step()
            assert (io.getvalue(), io.reads) == (table[row], n)
    rng = random.Random(0)
    half = "".join(rng.choice("01") for _ in range(512))
    dense = half + "".join(rng.choice("01") for _ in range(512))
    # Not balanced: the fold's queued rules leave its best side at 76 (596
    # chars), so balance keeps the unfolded side-64 layout (775 chars).
    folded = esolangs.generate("Thue", half + "1" * 512).source
    assert len(folded) < 0.85 * len(esolangs.generate("Thue", dense).source)


def test_the_emissions_grow_by_a_line() -> None:
    """A dense table keeps a full positional lookup at each packing level."""
    sizes = [len(thue(dense(n))) for n in (10, 12, 14)]
    assert (sizes[2] - sizes[1]) / (sizes[1] - sizes[0]) == 4.0


def _swept_balance(table: str, default: str) -> str:
    """The retired balance: every payload within CELL_ASPECT of each layout's root."""
    plain = min(
        (boolean._thue_layout(*layout, None) for layout in boolean._tables(table)),
        key=len,
    )
    candidates = [default, plain, thue(table, 1)]
    cap = max(grid_width(default), grid_width(plain))
    for tab, rounds, extra, depth in boolean._tables(table):
        size = len(tab)
        digits = boolean._marker_digits(
            size, len(boolean._alphabet(rounds, extra, depth))
        )
        base = boolean._RULES if rounds is None else boolean._QUEUED_RULES
        rules = len(base.splitlines()) + len(extra)
        offset = CELL_ASPECT * rules - 2 * digits
        root = (offset + isqrt(offset * offset + 4 * CELL_ASPECT * size)) // 2
        overhead = digits + max(digits, 2) + 3
        maximum = max(digits, cap - 1 - overhead)
        candidates.extend(
            boolean._thue_layout(
                tab, rounds, extra, depth, min(maximum, max(digits, payload)) + overhead
            )
            for payload in range(root - CELL_ASPECT, root + 2 * CELL_ASPECT + 1)
        )
    return min(candidates, key=balance_score)


def test_balance_root_payload_matches_the_swept_side() -> None:
    """Over 3..6 inputs the root payload loses under 1% side to the sweep."""
    rng = random.Random(6)
    new = old = 0
    for n in (3, 4, 5, 6):
        for _ in range(8):
            table = format(rng.getrandbits(1 << n), f"0{1 << n}b")
            new += balance_score(esolangs.generate("Thue", table, balance=True).source)[
                0
            ]
            old += balance_score(
                _swept_balance(table, esolangs.generate("Thue", table).source)
            )[0]
    assert old <= new < 1.01 * old


@pytest.mark.parametrize(("n", "score"), [(8, (58, 495, 53)), (11, (84, 1371, 79))])
def test_balanced_fold_tables_keep_their_square(
    n: int, score: tuple[int, int, int]
) -> None:
    """A table with a constant half balances at a pinned side, length and width."""
    half = format(random.Random(1).getrandbits(1 << (n - 1)), f"0{1 << (n - 1)}b")
    program = esolangs.generate(
        "Thue", half + "1" * (1 << (n - 1)), balance=True
    ).source
    assert balance_score(program) == score


@pytest.mark.parametrize(
    ("table", "width", "size"),
    [("00", 11, 36), ("00", 9, 36), ("00111011", 10, 119)],
)
def test_width_requests_keep_their_exact_size(
    table: str, width: int, size: int
) -> None:
    """The nearest layout to the width, then the shortest, fixes the source size."""
    assert len(esolangs.generate("Thue", table, width=width).source) == size


@pytest.mark.medium
def test_an_exactly_repeated_block_builds_below_the_block_alone() -> None:
    """Four copies of a 2^10-row block at n=12 build near the block's own lookup."""
    _check_shared_lookup_execution_budget()

    rng = random.Random(7)
    block = "".join(rng.choice("01") for _ in range(1 << 10))
    table = block * 4
    program = thue(table)
    assert len(program) < 1.1 * len(thue(block))
    for row in rng.sample(range(1 << 12), 16):
        io = ScriptedIO("".join(f"{bit}\n" for bit in _bits(row, 12)))
        run_thue(program, io, Seeded(0))
        assert io.getvalue() == table[row], row


def _check_shared_lookup_execution_budget() -> None:
    language = esolangs.Language("Thue")
    records = construction_boundaries(language.name)
    for witness in records["shared_lookup_execution_budget"]:
        parity = witness.table()
        assert boolean._shared_layout(parity, None, (), 0, witness.arity) is None
        table = parity * 2  # One ignored leading input funds the expansion sweep.
        rounds = "K" * witness.arity + "S"
        shared = boolean._shared_layout(parity, rounds, (), 0, witness.arity + 1)
        assert shared is not None
        rejected = language.generate(parity)
        assert_saved_rows(language, rejected, parity, (0, 1, len(parity) - 1))
        admitted = language.generate(table)
        rows = (0, 1, len(parity), len(table) - 1)
        assert_saved_rows(language, admitted, table, rows)
        assert_saved_rows(language, replace(admitted, source=shared), table, rows)


@pytest.mark.medium
def test_packed_layouts_expand_before_reading_and_stay_deterministic() -> None:
    """Plain, queued, folded and shared layouts pack pairs yet draw nothing."""

    rng = random.Random(4)
    plain = "".join(rng.choice("01") for _ in range(128))
    x, y, z = ("".join(rng.choice("01") for _ in range(128)) for _ in range(3))
    tables = (
        plain,
        "".join(c * 2 for c in plain[:64]),
        plain[:64] + "0" * 64,
        (x + y + x + z) * 2 + "0" * 1024,
    )
    kinds = set()
    for table in tables:
        n = len(table).bit_length() - 1
        programs = []
        for layout in boolean._tables(table):
            if layout[3]:
                kinds.add("fold" if layout[2] else layout[1] is not None)
                kinds.add(f"depth {min(layout[3], 2)}")
                programs.append(boolean._thue_layout(*layout, None))
                if (shared := boolean._shared_layout(*layout, n)) is not None:
                    kinds.add("shared")
                    programs.append(shared)
        for program in programs:
            for row in rng.sample(range(len(table)), 6):
                io = ScriptedIO("\n".join(f"{row:0{n}b}"))
                machine = _Machine(program, io, Seeded(row))
                while not machine.halted:
                    assert len(_matches(machine.state, machine.rules)) == 1
                    machine.step()
                assert (io.getvalue(), io.reads) == (table[row], n)
    assert kinds == {False, True, "fold", "shared", "depth 1", "depth 2"}


def _check_constants() -> None:
    for n, bit, options, program in constant_programs("Thue", range(1, 13)):
        if not options:
            assert len(program) == n + 35
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("Thue", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "7\n", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = 0
            while not machine.halted:
                assert len(_matches(machine.state, machine.rules)) == 1
                machine.step()
                written.sample(machine.workspace_snapshot())
                steps += 1
                assert steps < 1000
            assert io.getvalue() == bit
            assert io.past_end == 0
            assert io.input_str() == "7"
            if not options:
                assert steps == 2 * n + 1
                assert written.bits == 8 * (n + 2) + (2 * n).bit_length()

    # Two-character expansion names must not overlap a queue/control marker.
    n = 50
    program = boolean._constant(n, "0", 1)
    assert max(map(len, program.splitlines())) == 8
    io = ScriptedIO("1\n" * n + "7\n")
    machine = _Machine(program, io)
    steps = 0
    while not machine.halted:
        assert len(_matches(machine.state, machine.rules)) == 1
        machine.step()
        steps += 1
        assert steps < 200
    assert io.getvalue() == "0"
    assert io.reads == n
    assert io.input_str() == "7"


def test_single_entry_chunks_sweep_before_reading() -> None:
    for n, width, bit in (
        (n, w, b) for n, w in ((1, 1), (3, 7), (12, 13)) for b in "01"
    ):
        for limit in (None, width):
            program = boolean._thue_layout(bit, "S" * n, (), 0, limit)
            for input_bit in "01":
                io = ScriptedIO(f"{input_bit}\n" * n + "7\n")
                machine = _Machine(program, io, Seeded(0))
                steps = 0
                while not machine.halted:
                    assert len(_matches(machine.state, machine.rules)) == 1
                    machine.step()
                    steps += 1
                    assert steps < 1000
                assert (io.getvalue(), io.reads, io.input_str()) == (bit, n, "7")


def test_constant_analysis_reaches_native_answers() -> None:
    from esolangs.generation.lookup import constant_output

    assert boolean.constant_output is constant_output
    for table, row, folded in (
        ("0000", 2, False),
        ("01101001" + "0" * 8, 10, True),
        ("1" * 8 + "01101001", 2, True),
    ):

        def broken(table: str) -> str | None:
            bit = constant_output(table)
            return None if bit is None else str(1 - int(bit))

        with patch.object(boolean, "constant_output", side_effect=broken) as fault:
            fold = boolean._fold(table)
            assert not folded or fold is not None
            program = (
                boolean._thue_layout(*fold, 0, None)
                if fold is not None and folded
                else thue(table)
            )
        assert fault.called
        n = len(table).bit_length() - 1
        io = ScriptedIO("\n".join(f"{row:0{n}b}"))
        run_thue(program, io, Seeded(row))
        assert (io.getvalue(), io.reads) == (str(1 - int(table[row])), n)


def test_two_halves_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 665 chars as one lookup."""
    assert_two_halves("Thue", 429)
    _check_walks()


def _check_walks() -> None:
    """Walks answer every row, ignored inputs among them."""
    from esolangs.languages.thue.walk import walked

    for rule, size in (
        (lambda row: row & row >> 1 > 0, 103),
        (lambda row: row & 5 == 5, None),
        (lambda row: (row & 0b110110).bit_count() % 3 == 1, None),
    ):
        table = "".join(str(int(rule(row))) for row in range(1 << 12))
        if size is not None:
            assert len(esolangs.generate("Thue", table).source) == size
        for n in (1, 3, 6):
            code = walked(table[: 1 << n], n, essential_inputs(table[: 1 << n], n))
            assert code is not None
            for row in range(1 << n):
                stdin = esolangs.encode_inputs("Thue", _bits(row, n))
                output = esolangs.run("Thue", code, stdin=stdin).unwrap().output
                assert esolangs.read_answer("Thue", output) == table[row], (n, row)
