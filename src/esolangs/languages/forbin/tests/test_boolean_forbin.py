"""forbin generator tests."""

import inspect
import itertools
import sys
from collections.abc import Callable

import pytest

import esolangs
from esolangs.exceptions import HaltError
from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import input_weights
from esolangs.languages.forbin import generator as boolean
from esolangs.languages.forbin.interpreter import _Machine
from esolangs.languages.forbin.tests.accounting_checks import check_accounting_forbin
from esolangs.languages.forbin.tests.forbin_support import (
    check_constructor_error_observations,
)
from tests.generators.boolean_runners import _runner
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    constant_programs,
    three_input_corpus_size,
)

run_forbin_boolean = _runner("forbin")


class TestForbinBoolean:
    def test_compact_variables_skip_keywords_without_duplicates(self) -> None:
        """Filtering a reserved word does not reuse its successor's name."""
        from esolangs.languages.forbin.generator import _FORBIN_RESERVED, _forbin_names

        names = list(itertools.islice(_forbin_names(), 600))
        assert len(set(names)) == len(names)
        assert not set(names) & _FORBIN_RESERVED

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
    assert three_input_corpus_size("Forbin") == 32950


@pytest.mark.medium
def test_the_interpreter_accounts_for_its_workspace() -> None:
    check_constructor_error_observations()
    check_accounting_forbin()
