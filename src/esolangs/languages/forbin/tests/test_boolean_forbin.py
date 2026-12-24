"""forbin generator tests."""

import inspect
import itertools
import random
import re
import sys
from collections.abc import Callable

import pytest

import esolangs
from esolangs.exceptions import HaltError
from esolangs.generation.helpers import constant_span_test, subtree_ids
from esolangs.generation.machine import machine
from esolangs.generation.projection import input_weights
from esolangs.generation.wrap import balance_score
from esolangs.languages.forbin import generator as boolean
from esolangs.languages.forbin.interpreter import _Machine
from esolangs.languages.forbin.tests.accounting_checks import check_accounting_forbin
from esolangs.languages.forbin.tests.forbin_support import (
    check_constructor_error_observations,
)
from tests.generators.boolean_runners import _runner
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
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
    def test_narrow_guards(self, width: int) -> None:
        """Both guards and constant spans emit exactly one answer."""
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

    def test_compact_variables_skip_keywords_without_duplicates(self) -> None:
        """Filtering a reserved word does not reuse its successor's name."""
        from esolangs.languages.forbin.generator import _FORBIN_RESERVED, _forbin_names

        names = list(itertools.islice(_forbin_names(), 600))
        assert len(set(names)) == len(names)
        assert not set(names) & _FORBIN_RESERVED

    def test_constant_spans_fold(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A constant span is one leaf of the tree."""
        assert boolean.constant_span_test is constant_span_test
        weights, table = input_weights("00000110", 3)
        assert boolean._tree(weights, table).count("for") == 8
        monkeypatch.setattr(
            boolean, "constant_span_test", lambda _table: lambda _left, _right: True
        )
        monkeypatch.setattr(boolean, "mask_inputs", lambda _n: 3)
        monkeypatch.setattr(boolean, "machine", lambda _table: None)
        assert evaluate_generated("Forbin", "0010") == "0000"

    def test_a_repeated_subtree_is_one_function(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Parity repeats each half; merging unequal subtrees breaks a program."""
        table = "0110100110010110"
        program = boolean._tree(*input_weights(table, 4))
        assert program.count("for") == 2 * (1 + 2 + 2 + 2)
        assert _evaluate("Forbin", program, inputs=4) == table

        def merged_ids(table: str) -> list[list[int]]:
            return [[min(key, 2) for key in level] for level in subtree_ids(table)]

        assert boolean.subtree_ids is subtree_ids
        monkeypatch.setattr(boolean, "subtree_ids", merged_ids)
        merged = boolean._tree(*input_weights(table, 4))
        assert _evaluate("Forbin", merged, inputs=4) != table

    def test_full_tree_growth_is_linear(self) -> None:
        """Names and indentation add only a geometric cost to the tree."""
        sizes = []
        for n in range(11, 15):
            table = "".join(str(i.bit_count() & 1) for i in range(2**n))
            sizes.append(len(boolean._tree(*input_weights(table, n))))
        assert all(later < 2 * earlier for earlier, later in itertools.pairwise(sizes))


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
@pytest.mark.parametrize(("n", "side"), [(7, 32), (8, 38)])
def test_balanced_spaces_only_separate_word_tokens(n: int, side: int) -> None:
    """A space survives only between two word characters (seed n)."""
    table = format(random.Random(n).getrandbits(1 << n), f"0{1 << n}b")
    balanced = str(esolangs.generate("forbin", table, balance=True).source)
    assert balance_score(balanced)[0] == side
    assert not re.search(r"[^\w\n] | [^\w\n]", balanced)
    assert _evaluate("forbin", balanced, inputs=n) == table


@pytest.mark.medium
def test_constants_read_every_input() -> None:
    for n, bit, _, program in constant_programs("Forbin", range(1, 13)):
        for row in {0, 1, (1 << n) - 1}:
            io = ReadFirstIO(format(row, f"0{n}b") + "Q", expected=n)
            machine = _Machine(program, io)
            while not machine.halted:
                machine.step()
            assert machine.state.reads == 8 * n
            assert io.getvalue() == bit
            assert io.input_char() == ord("Q")
    assert three_input_corpus_size("Forbin") == 38448


def test_the_interpreter_accounts_for_its_workspace() -> None:
    check_constructor_error_observations()
    check_accounting_forbin()


def test_walks_answer_every_row() -> None:
    """A walk, natural and wrapped, at every small arity."""
    rng = random.Random(20261224)
    for n in range(1, 7):
        table = f"{rng.getrandbits(1 << n):0{1 << n}b}"
        found = machine(table)
        assert found is not None
        program = boolean._walk(found, n)
        for text in (program, boolean._wrapped(program, 6)):
            assert _evaluate("Forbin", text, inputs=n) == table
