"""forbin generator tests."""

import inspect
import itertools
import random
import re
import sys
from collections.abc import Callable
from unittest.mock import patch

import pytest

import esolangs
from esolangs.exceptions import HaltError
from esolangs.generation.helpers import constant_span_test, subtree_ids
from esolangs.generation.machine import machine
from esolangs.generation.wrap import balance_score
from esolangs.languages.forbin import generator as boolean
from esolangs.languages.forbin.generator import _BLOCK_WIDTHS, _Names
from esolangs.languages.forbin.tests.forbin_support import _build
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.generators.boolean_runners import _runner
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_saved_rows,
    constant_programs,
    evaluate_generated,
    three_input_corpus_size,
)
from tests.support.witness_tables import witnesses

run_forbin_boolean = _runner("forbin")


class TestForbinBoolean:
    @pytest.mark.parametrize("width", [1, 4, 7, 13, 40, 80])
    def test_narrow_small_tables(self, width: int) -> None:
        """The witness tables execute with a four-column grammar floor."""
        for n in range(1, 4):
            for table in witnesses(n):
                program = esolangs.generate("Forbin", table, width=width).source
                assert isinstance(program, str)
                assert max(map(len, program.splitlines())) <= max(width, 4)
                for row in range(2**n):
                    bits = list(format(row, f"0{n}b"))
                    assert run_forbin_boolean(program, bits) == table[row]

    @pytest.mark.medium
    @pytest.mark.parametrize("width", [1, 4, 13, 80])
    def test_narrow_block_guards(self, width: int) -> None:
        """Both block guards and constant spans emit exactly one answer."""
        rng = random.Random(20260930)
        for n in (8, 9):
            tables = [
                "0" * (2 ** (n - 1)) + "1" * (2 ** (n - 1)),
                "".join(str(row.bit_count() & 1) for row in range(2**n)),
                "".join(rng.choice("01") for _ in range(2**n)),
            ]
            for table in tables:
                program = esolangs.generate("Forbin", table, width=width).source
                assert isinstance(program, str)
                assert max(map(len, program.splitlines())) <= max(width, 4)
                for row in [0, 2**n - 1, *rng.sample(range(2**n), 16)]:
                    bits = list(format(row, f"0{n}b"))
                    assert run_forbin_boolean(program, bits) == table[row]

    def test_a_fitting_program_keeps_its_source(self) -> None:
        program = boolean.forbin("01101001")
        width = max(map(len, program.splitlines()))
        assert boolean.forbin("01101001", width) == program

    def test_uses_the_lsb_of_each_input(self) -> None:
        """Each input is read as 8 bits and only the LSB is kept."""
        assert_analysis_complement("Forbin", "input_weights")
        program = boolean.forbin("01")
        assert "a,a,a,a,a,a,a,b=(in 0);" in program

    def test_small_program_uses_one_character_variables(self) -> None:
        """The first 52 variables do not carry widening decimal suffixes."""
        with patch.object(boolean, "machine", return_value=None):
            program = boolean.forbin("01001011")
        targets = [
            line.split("=", 1)[0]
            for line in program.splitlines()
            if line.endswith("=(in 0);")
        ]
        assert targets
        assert all(len(name) == 1 for group in targets for name in group.split(","))

    def test_the_block_is_painted_as_a_literal_argument_list(self) -> None:
        """A table inside one block is emitted verbatim, two characters an entry."""
        # A symmetric table or a weighted sum passes its answers by count.
        with patch.object(boolean, "signed_sums", return_value=[]):
            program = boolean.forbin("01001011")
        assert "0,1,0,0,1,0,1,1)" in program

    def test_compact_variables_skip_keywords_without_duplicates(self) -> None:
        """Filtering a reserved word does not reuse its successor's name."""
        from esolangs.languages.forbin.generator import _FORBIN_RESERVED, _forbin_names

        names = list(itertools.islice(_forbin_names(), 600))
        assert len(set(names)) == len(names)
        assert not set(names) & _FORBIN_RESERVED

    def test_constant_spans_fold_above_the_block(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A constant span of blocks calls a printer instead of painting."""
        assert boolean.constant_span_test is constant_span_test
        block_bits = max(_BLOCK_WIDTHS)
        arity = block_bits + 2
        wide = 2**arity
        register = _Names(arity, 1 << block_bits).table + " "
        whole = boolean.forbin("1" * wide)
        assert whole.count("return(") == 1
        # The constant table paints no block, so defines no shift register.
        assert register not in whole
        # Two constant spans call printers beside the one painted quarter.
        parity = "".join(str(i.bit_count() & 1) for i in range(wide // 4))
        mixed = _build("0" * (wide // 2) + "1" * (wide // 4) + parity, None, block_bits)
        assert mixed.count("return(") == 3
        monkeypatch.setattr(
            boolean, "constant_span_test", lambda _table: lambda _left, _right: True
        )
        monkeypatch.setattr(boolean, "signed_sums", lambda _lookup: [])
        monkeypatch.setattr(boolean, "machine", lambda _table: None)
        assert evaluate_generated("Forbin", "0010") == "0000"

    def test_block_width_is_raced_and_never_grows(self) -> None:
        """A walk beats all five literal widths on an eight-input table.

        Parity of the high six inputs, XOR the AND of the low two: parity
        itself is symmetric and counts.
        """
        parity = "".join(
            str((i >> 2).bit_count() & 1 ^ (i >> 1) & i & 1) for i in range(256)
        )
        program = boolean.forbin(parity)
        sizes = {b: len(_build(parity, None, b)) for b in _BLOCK_WIDTHS}
        assert len(program) == 434 < min(sizes.values()) < sizes[max(_BLOCK_WIDTHS)]
        for row in (0, 1, 100, 255):
            assert run_forbin_boolean(program, list(format(row, "08b"))) == parity[row]

    def test_full_tree_growth_is_linear(self) -> None:
        """Names and indentation add only a geometric cost to the tree."""
        sizes = []
        for n in range(11, 15):
            parity = "".join(str(i.bit_count() & 1) for i in range(2**n))
            sizes.append(len(boolean.forbin(parity)))
        assert all(later < 2 * earlier for earlier, later in itertools.pairwise(sizes))

    @pytest.mark.medium
    def test_a_repeated_block_is_painted_once(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Blocks a b b a share one function per distinct block."""
        assert boolean.subtree_ids is subtree_ids
        block_bits = max(_BLOCK_WIDTHS)
        rng = random.Random(7)
        a, b = (
            ",".join(rng.choice("01") for _ in range(2**block_bits)) for _ in range(2)
        )
        table = "".join(block.replace(",", "") for block in (a, b, b, a))
        program = _build(table, None, block_bits)
        assert program.count(a) == program.count(b) == 1
        for row in (0, 127, 128, 300, 400, 511):
            bits = list(format(row, "09b"))
            assert run_forbin_boolean(program, bits) == table[row]

        def merged_ids(table: str) -> list[list[int]]:
            return [[min(key, 2) for key in level] for level in subtree_ids(table)]

        monkeypatch.setattr(boolean, "subtree_ids", merged_ids)
        assert evaluate_generated("Forbin", table) != table

    @pytest.mark.parametrize(
        ("layout", "size"), [("XXXYXYXY", 1928), ("XXXYXXYX", 1974)]
    )
    def test_nested_repeats_share_once(self, layout: str, size: int) -> None:
        """A repeated subtree costs one function; its insides are not repeats."""
        block_bits = max(_BLOCK_WIDTHS)
        rng = random.Random(3)
        blocks = {
            c: "".join(rng.choice("01") for _ in range(2**block_bits)) for c in "XY"
        }
        table = "".join(blocks[c] for c in layout)
        program = _build(table, None, block_bits)
        assert len(program) == size
        for row in (0, 127, 128, 300, 511, 512, 700, 1023):
            bits = list(format(row, "010b"))
            assert run_forbin_boolean(program, bits) == table[row]


def test_forbin_skips_keywords_at_length_boundaries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import importlib

    from esolangs.languages.forbin.generator import _forbin_names

    module = importlib.import_module("esolangs.languages.forbin.generator")
    monkeypatch.setattr(module, "_FORBIN_ALPHABET", "ab")
    monkeypatch.setattr(module, "_FORBIN_RESERVED", {"a", "ab", "bbb"})
    names = list(itertools.islice(_forbin_names(), 12))
    assert names == [
        "b",
        "aa",
        "ba",
        "bb",
        "aaa",
        "aab",
        "aba",
        "abb",
        "baa",
        "bab",
        "bba",
        "aaaa",
    ]


def _frames_needed(attempt: Callable[[], object], answer: object) -> int:
    """Fewest stack frames above this call that ``attempt`` completes in."""
    depth = len(inspect.stack(0))

    def fits(extra: int) -> bool:
        old = sys.getrecursionlimit()
        sys.setrecursionlimit(depth + extra)
        try:
            return attempt() == answer
        except (RecursionError, HaltError):
            return False
        finally:
            sys.setrecursionlimit(old)

    low, high = 1, 400
    assert fits(high)
    while low < high:
        mid = (low + high) // 2
        low, high = (low, mid) if fits(mid) else (mid + 1, high)
    return low


@pytest.mark.medium
def test_host_recursion_fits_the_claimed_scaling_range() -> None:
    """Frames for the all-ones row grow per input; n = 134 stays under the limit.

    Measured at n = 9 and 13 (slope 2.5 interpreter, 2 generator frames per
    input), projected linearly: the 2^134-bit table itself cannot be built.
    """
    claimed = 134
    limit = sys.getrecursionlimit() - len(inspect.stack(0)) - 100  # harness slack
    for kind in ("run", "generate"):
        frames = {}
        for n in (9, 13):
            table = "".join(format(j + 1, "0128b") for j in range(1 << (n - 7)))
            if kind == "generate":
                frames[n] = _frames_needed(
                    lambda t=table: esolangs.generate("Forbin", t).source and 1, 1
                )
            else:
                program = esolangs.generate("Forbin", table).source
                bits = ["1"] * n
                frames[n] = _frames_needed(
                    lambda p=program, b=bits: run_forbin_boolean(p, b), table[-1]
                )
        slope = -(-(frames[13] - frames[9]) // 4)
        projected = frames[13] + slope * (claimed - 13)
        assert 0 < slope <= 6, (kind, frames)
        assert projected < limit, (kind, frames, projected, limit)


@pytest.mark.medium
@pytest.mark.parametrize(("n", "side"), [(7, 38), (8, 48)])
def test_balanced_spaces_only_separate_word_tokens(n: int, side: int) -> None:
    """A space survives only between two word characters (seed n)."""
    table = format(random.Random(n).getrandbits(1 << n), f"0{1 << n}b")
    balanced = str(esolangs.generate("forbin", table, balance=True).source)
    assert balance_score(balanced)[0] == side
    assert not re.search(r"[^\w\n] | [^\w\n]", balanced)
    assert _evaluate("forbin", balanced, inputs=n) == table


@pytest.mark.medium
def test_constants_read_whole_bytes_then_print_inline() -> None:
    from esolangs.languages.forbin.interpreter import _Machine

    language = esolangs.Language("Forbin")
    for witness in construction_boundaries(language.name)[
        "constant_byte_reader_helper_cutoff"
    ]:
        table = witness.table()
        artifact = language.generate(table)
        assert artifact.source.startswith("main{r{") == (witness.arity == 2)
        assert_saved_rows(language, artifact, table, range(len(table)))

    for n, bit, options, program in constant_programs("Forbin", range(1, 13)):
        if not options:
            assert len(program) == (16 * n + 40 if n == 1 else 2 * n + 64)
        rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
        for row in rows:
            io = ReadFirstIO(format(row, f"0{n}b") + "Q", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = 0
            while not machine.halted and steps < 4:
                machine.step()
                written.sample(machine.workspace_snapshot())
                steps += 1
            assert machine.halted
            assert machine.state.reads == 8 * n
            assert io.getvalue() == bit
            assert steps == (3 if options else 2)
            assert io.input_char() == ord("Q")
    assert three_input_corpus_size("Forbin") == 41890

    from esolangs.languages.forbin.tests.forbin_support import (
        check_constructor_error_observations,
    )

    check_constructor_error_observations()

    from esolangs.languages.forbin.tests.accounting_checks import (
        check_accounting_forbin,
    )

    check_accounting_forbin()


def test_two_numbers_are_tested_in_step() -> None:
    """Whether a and b share no bit, then the parity of a & b, inputs 0 and 7 idle."""
    rules = (
        (lambda a, b: a & b == 0, 497),
        (lambda a, b: (a & b).bit_count() & 1, 623),
    )
    for rule, size in rules:
        table = "".join(
            "01"[bool(rule(row >> 7 & 63, row & 63))] for row in range(1 << 14)
        )
        artifact = esolangs.generate("Forbin", table)
        assert len(artifact.source) == size
        # 1,021 is odd, so the rows meet both values of every input.
        for row in range(0, 1 << 14, 1021):
            bits = [row >> (13 - i) & 1 for i in range(14)]
            assert artifact.evaluate(bits).answer == table[row]


def test_looped_programs_answer_every_row() -> None:
    """The routes that read in a loop, natural and wrapped, at every small arity."""
    rng = random.Random(20261224)
    for n in range(1, 7):
        table = f"{rng.getrandbits(1 << n):0{1 << n}b}"
        found = machine(table)
        assert found is not None
        counts = f"{rng.getrandbits(n + 1):0{n + 1}b}"
        counted = "".join(counts[row.bit_count()] for row in range(1 << n))
        paired = [*boolean._paired_walks(table, n)]
        assert len(paired) == 2 * (n in (4, 6))
        for answers, program in (
            (counted, boolean._looped_count(counts, n)),
            *((table, walk) for walk in (boolean._walk(found, n), *paired)),
        ):
            for text in (program, boolean._wrapped(program, 6)):
                assert _evaluate("Forbin", text, inputs=n) == answers


def test_palindromes_pair_the_first_input_with_the_last() -> None:
    table = "".join(str(int(f"{x:012b}" == f"{x:012b}"[::-1])) for x in range(4096))
    artifact = esolangs.generate("Forbin", table)
    assert len(artifact.source) == 430
    for row in (0, 1, 1365, 2048, 2049, 3315, 4095):
        bits = [row >> 11 - i & 1 for i in range(12)]
        assert artifact.evaluate(bits).answer == table[row], row
