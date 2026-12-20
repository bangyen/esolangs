"""Tests for the Hot Boolean generator."""

import pytest

import esolangs
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import assert_every_row, three_input_corpus_size
from tests.support.witness_tables import SMALL_TABLES as TABLES


@pytest.mark.medium
def test_every_row_prints_its_answer(monkeypatch) -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        assert_every_row("Hot", table)
    _check_selectors()
    _check_shared_terms()
    from esolangs.languages.hot import generator

    canonical = generator.subtree_ids

    def wrong_children(table):
        ids = [list(row) for row in canonical(table)]
        ids[1][1] = ids[1][0]
        return ids

    with monkeypatch.context() as patch:
        patch.setattr(generator, "subtree_ids", wrong_children)
        with pytest.raises(AssertionError):
            assert_every_row("Hot", "0011")


def test_the_bits_are_one_unseparated_string(monkeypatch) -> None:
    assert esolangs.encode_inputs("Hot", [1, 0]) == "10"

    from esolangs.languages.hot import interpreter
    from tests.support.prepared_support import check_image_reuse

    check_image_reuse(
        "Hot",
        esolangs.generate("Hot", "01").source,
        interpreter,
        "_prepare_source",
        monkeypatch,
        cases=(("1", "1"), ("0", "0"), ("1", "1")),
    )


def test_an_ignored_input_folds_its_subtree() -> None:
    """Ignored inputs read once and keep a single copy of their subtree."""
    folded = len(esolangs.generate("Hot", "0110" * 4).source)
    assert folded < len(esolangs.generate("Hot", "0110100110010110").source)


@pytest.mark.parametrize("n", [1, 3, 4, 6, 7, 8, 12])
def test_constants_read_first_and_leave_the_next_record(n) -> None:
    from esolangs.languages.hot.interpreter import _Machine

    rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
    for bit in "01":
        for options in ({}, {"width": 1}, {"balance": True}):
            program = esolangs.generate("Hot", bit * (1 << n), **options).source
            if not options:
                assert len(program) == 4 * n + 3
            for row in rows:
                io = ReadFirstIO(format(row, f"0{n}b") + "Q", expected=n)
                machine = _Machine(program, io)
                steps = 0
                while not machine.halted and steps <= 4 * n + 3:
                    machine.step()
                    steps += 1
                assert machine.halted
                assert steps == 4 * n + 3
                assert machine.pending is None
                assert io.getvalue() == bit
                assert io.reads == n
                assert io.input_char() == ord("Q")


def test_three_input_corpus_size(monkeypatch) -> None:
    _check_profile_race()
    assert three_input_corpus_size("Hot") == 13016
    from esolangs.languages.hot import generator

    table = "0110100110010110"
    admitted = generator._unshared(table, 4)
    with monkeypatch.context() as patch:
        patch.setattr(generator, "counted_outputs", lambda _table, _n: None)
        generic = generator._unshared(table, 4)
        assert len(generic) > len(admitted)
        assert_every_row("Hot", table, program=generic)


def _check_profile_race() -> None:
    from esolangs.languages.hot import generator
    from esolangs.languages.hot.interpreter import _Machine

    language = esolangs.Language("Hot")
    for witness in construction_boundaries(language.name)["profile_list_race"]:
        n, table = witness.arity, witness.table()
        artifact = language.generate(table)
        # The race is tree against list; four-input AND then ships shared.
        unshared = generator._unshared(table, n)
        assert (unshared == generator._tree(table)) == (witness.rule == "and")
        restored = language.from_json(language.to_json(artifact))
        prepared = language.prepare(restored)
        for row, expected in enumerate(table):
            bits = [int(bit) for bit in f"{row:0{n}b}"]
            result = prepared.evaluate(bits)
            assert result.answer == expected
            assert result.observation.input_position == len(
                language.encode_inputs(bits)
            )

    for n, size in ((2, 27), (3, 61), (7, 204), (8, 228)):
        table = "".join(str(int(2 * row.bit_count() > n)) for row in range(1 << n))
        for options in ({}, {"width": 1}, {"balance": True}):
            program = esolangs.generate("Hot", table, **options).source
            if not options:
                assert len(program) == size
            for row in (0, (1 << n) // 3, (1 << n) - 1):
                io = ScriptedIO(f"{row:0{n}b}" + "Q")
                machine = _Machine(program, io)
                while not machine.halted:
                    machine.step()
                assert io.getvalue() == table[row]
                assert io.reads == n
                assert io.past_end == 0
                assert machine.pending is None
                assert io.input_char() == ord("Q")


@pytest.mark.medium
def test_finite_list_peaks() -> None:
    """The lists' peaks; parity itself now ships the shorter shared route."""
    from esolangs.languages.hot.generator import _unshared
    from esolangs.languages.hot.interpreter import _Machine
    from scripts.benchmark import WrittenState
    from tests.support.witness_tables import parity

    for n, maximum in enumerate((2494, 3382, 4406, 5566, 6863), start=4):
        bits = parity(n)
        for table in (bits, bits.translate(str.maketrans("01", "10"))):
            program = _unshared(table, n)
            assert len(program) == 24 * n + 36
            peak = 0
            rows = (
                range(len(table))
                if n <= 6
                else (0, 1, 2, len(table) // 2, len(table) - 2, len(table) - 1)
            )
            for row in rows:
                expected = table[row]
                stream = ScriptedIO(f"{row:0{n}b}")
                machine = _Machine(program, stream)
                meter = WrittenState(machine.workspace_snapshot())
                steps = 0
                while not machine.halted:
                    machine.step()
                    meter.sample(machine.workspace_snapshot())
                    steps += 1
                j = row.bit_count()
                assert steps == 8 * (n + j) + 10 + int(expected) - 4 * (j == n)
                assert stream.progress() == n
                assert stream.getvalue() == expected
                peak = max(peak, meter.bits)
            assert peak == maximum


def _check_selectors() -> None:
    """Each selector keeps a_j and passes a later argument on to it."""
    from esolangs.languages.hot.generator import _select
    from esolangs.languages.hot.interpreter import _advance, _prepare_source

    marks = ["K"]
    for _ in range(9):
        marks.append(f"(K{marks[-1]})")
    for width in range(1, 10):
        for j in range(width):
            items = "".join(f"(C{mark})" for mark in marks[:width])
            state = _prepare_source(f"({_select(width, j)}){items}(DK)")
            while state[0] != "C":
                state = _advance(state, None)[0]
            assert state == _prepare_source(f"C{marks[j]}(DK)"), (width, j)


def _check_shared_terms() -> None:
    """K and W equal the measured worst; the route wins on a narrow table.

    Equality is the positive control: a term one off fails.
    """
    from esolangs.languages.hot import generator
    from esolangs.languages.hot.interpreter import _Machine
    from esolangs.languages.hot.proof_formulas import execution_terms, workspace_terms
    from tests.support.generator_support import measured_worst
    from tests.support.witness_tables import mod3_narrow, narrow_automaton

    for table, rows in (
        (mod3_narrow(5), None),
        (narrow_automaton(7, 4, 1), None),
        (mod3_narrow(16), (0, 21_845, 43_690, 65_535)),
    ):
        n = len(table).bit_length() - 1
        source = generator.hot(table)
        assert source == generator._shared(table, 1 << 30)
        k = execution_terms(n, source)["K"]
        w = workspace_terms(n, source)["W"]
        steps, bits = measured_worst(_Machine, "Hot", source, table, rows)
        if rows is None:
            assert (steps, bits) == (k, w)
        else:
            assert (len(source), k, w) == (681, 144, 2960)
            assert len(generator._unshared(table, n)) == 589_815
            assert steps <= k <= 16 * n + 7 < w
            assert bits <= w
    tree = generator._tree("0110")
    assert execution_terms(2, tree) == {"K": 0}
    assert workspace_terms(2, tree) == {"W": 0}


@pytest.mark.medium
def test_the_lookup_reads_every_entry_code() -> None:
    """Each code under each reader, with ignored inputs in every position."""
    from esolangs.languages.hot.generator import _listed
    from tests.support.evaluation import _evaluate

    table = "0001101111001001"
    assert _evaluate("Hot", _listed(table, [0, 1, 2, 3], 4), inputs=4) == table
    for kept in ([0], [2], [0, 2], [1, 3], [0, 1], [2, 3], [0, 3]):
        small = table[: 1 << len(kept)] if len(kept) > 1 else "10"
        wide = "".join(
            small[int("".join(f"{row:04b}"[i] for i in kept), 2)] for row in range(16)
        )
        program = _listed(wide, kept, 4)
        assert _evaluate("Hot", program, inputs=4) == wide, kept
