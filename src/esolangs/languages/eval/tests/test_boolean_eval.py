"""Covers :mod:`esolangs.languages.eval.generator`."""

import contextlib
from collections import deque
from collections.abc import Iterator
from math import factorial
from unittest.mock import patch

import pytest

import esolangs
from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.helpers import permute_truth_table
from esolangs.generation.projection import symmetric_lookup
from esolangs.languages.eval import generator as boolean
from esolangs.languages.eval.generator import PAIR
from esolangs.languages.eval.tests.eval_support import (
    _eval_ordered,
    _eval_stack_programs,
)
from esolangs.runtime.io import ScriptedIO
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import assert_halves_in_step, constant_artifacts
from tests.support.witness_tables import row_bits

#: One input's run, as the template spells it.
_X = TEMPLATE_CHAR * len(PAIR[0])


@contextlib.contextmanager
def _without_diagram() -> Iterator[None]:
    """Pin the lookup builds: neither the diagram nor the walk wins."""
    never = boolean.layout_fragments(("~" * 10**5,))
    with (
        patch.object(boolean, "_diagram", return_value=never),
        patch.object(boolean, "_walk", return_value=None),
        _without_counts(),
    ):
        yield


@contextlib.contextmanager
def _without_counts() -> Iterator[None]:
    """Withdraw the shared weights, which one row off parity still ships."""
    with (
        patch.object(boolean, "counted_lookup", side_effect=symmetric_lookup),
        patch.object(boolean, "signed_lookups", return_value=[]),
    ):
        yield


class TestEvalBoolean:
    """Input-by-substitution boolean generator for the no-input language Eval."""

    def run_eval(self, prog: str) -> str:
        from esolangs.languages.eval.interpreter import run

        io_ = ScriptedIO("")
        run(prog, io_)
        return io_.getvalue()

    def instantiate(self, tpl: esolangs.TemplateArtifact, bits: list[int]) -> str:
        """Fill the template the way the example harness does."""
        return esolangs.Language("Eval").instantiate(tpl, bits).source

    def test_ignored_inputs_shrink_the_lookup(self) -> None:
        """A constant table pushes one result; its staged inputs never drain."""
        from esolangs.languages.eval.tests.resource_witnesses import _parity_flipped

        assert not {"_EVAL_TREE_STACK", "_EVAL_READ_STACK"} & vars(boolean).keys()
        assert_analysis_complement("Eval", "read_at")
        # Parity itself counts; one flipped row keeps the lookup once the
        # diagram, which shares its two subtables a level, is off.
        with _without_diagram():
            assert_analysis_complement("Eval", "read_at", _parity_flipped(6))
        with _without_counts():
            assert_analysis_complement("Eval", "subtree_ids", _parity_flipped(7))
        _check_constants()
        full = boolean.eval("10010110")
        folded = boolean.eval("11111111")
        assert len(folded) < len(full)
        assert folded == TEMPLATE_CHAR * 6 + "`."

    def test_folding_keeps_both_bits_equal_width(self) -> None:
        """Folding shrinks the template, never one instantiation."""
        for table in ("11111111", "11110000", "11001100", "0001"):
            n = len(table).bit_length() - 1
            template = esolangs.generate("Eval", table)
            widths = {
                len(self.instantiate(template, row_bits(c, n))) for c in range(2**n)
            }
            assert len(widths) == 1, f"{table} leaks its inputs: {widths}"

    def test_template_is_input_independent(self) -> None:
        """The template has one run per input, not hardcoded bits."""
        template = boolean.eval("0110")
        assert "{X" not in template
        assert template.count(TEMPLATE_CHAR) == 2 * len(PAIR[0])

    def test_reordering_is_not_part_of_the_lookup(self) -> None:
        """The free staged order is always shortest for the linear lookup."""
        from esolangs.languages.eval.tests.ablations import ablate

        # Staging pushes X0 first, so the free arrangement's split order is
        # the reversal -- the no-ops build is not the identity permutation.
        free = tuple(reversed(range(3)))
        for value in range(256):
            table = format(value, "08b")
            assert boolean.eval(table) == ablate(table, "default")
            dispatched = len(boolean.eval(table))
            staged = len(_eval_ordered(permute_truth_table(table, free), ""))
            assert dispatched == staged, table

    @pytest.mark.medium
    def test_reorder_cost_selects_the_emitted_template(self) -> None:
        """The pricing model matches every candidate and picks the shortest."""
        for n in (1, 2, 3):
            for value in range(2 ** (2**n)):
                table = format(value, f"0{2**n}b")
                costs = []
                for arrangement, ops in _eval_stack_programs(n).items():
                    permuted = permute_truth_table(table, tuple(reversed(arrangement)))
                    costs.append(len(_eval_ordered(permuted, ops)))
                if len(set(table)) == 1:
                    costs.append(2 * n + 2)
                assert len(boolean.eval(table)) == min(costs)

    def test_reorder_ops_run_outside_the_placeholders(self) -> None:
        """The rearrangement is emitted code, not a change to the fills."""
        # A table whose cheapest order is not the free one.
        table = "00001101"
        template = esolangs.generate("Eval", table)
        assert template.source.startswith(_X * 3)  # runs unmoved
        widths = {
            len(self.instantiate(template, [(c >> (2 - i)) & 1 for i in range(3)]))
            for c in range(8)
        }
        assert len(widths) == 1  # every fill the same length

    @pytest.mark.medium
    def test_stack_ops_reach_every_arrangement(self) -> None:
        """Two stacks with a reverse and a cross-move permute the bits."""
        for n in (2, 3, 4):
            assert len(_eval_stack_programs(n)) == factorial(n)
        # The free arrangement is the one staging produces, and costs nothing.
        assert _eval_stack_programs(3)[(0, 1, 2)] == ""

    @pytest.mark.medium
    def test_reorder_words_are_the_capped_reachable_set(self) -> None:
        """Every built word replays, and the built set is exactly the cap's."""
        assert len(_eval_stack_programs(12)) == 735
        assert len(_eval_stack_programs(13)) == 735
        assert len(_eval_stack_programs(7)) == 620
        assert len(_eval_stack_programs(4)) == 24

    def test_reorder_catalog_matches_search(self) -> None:
        """The catalog fold reproduces the search it replaced, byte for byte."""
        from esolangs.languages.eval.tests.eval_support import (
            _EVAL_MAX_OPS,
            _eval_stack_programs,
        )

        def searched(n: int) -> dict[tuple[int, ...], str]:
            start: tuple[tuple[int, ...], tuple[int, ...], int] = (
                (),
                tuple(range(n)),
                0,
            )
            seen = {start: ""}
            frontier = deque([start])
            reached: dict[tuple[int, ...], str] = {}
            while frontier:
                state = frontier.popleft()
                tree, read, active = state
                ops = seen[state]
                if active == 0 and not tree and read not in reached:
                    reached[read] = ops
                if len(ops) >= _EVAL_MAX_OPS:
                    continue
                stacks = {0: tree, 1: read}
                moves = [((tree, read, 1 - active), "~")]
                flipped = tuple(reversed(stacks[active]))
                moves.append(
                    ((flipped, read, active), "*")
                    if active == 0
                    else ((tree, flipped, active), "*")
                )
                if stacks[active]:
                    moved, rest = stacks[active][-1], stacks[active][:-1]
                    other = (*stacks[1 - active], moved)
                    moves.append(
                        ((rest, other, active), "=")
                        if active == 0
                        else ((other, rest, active), "=")
                    )
                for next_state, op in moves:
                    if next_state not in seen:
                        seen[next_state] = ops + op
                        frontier.append(next_state)
            return reached

        for n in range(6):
            assert list(_eval_stack_programs(n).items()) == list(searched(n).items())

    def test_scales_to_more_inputs(self) -> None:
        """Size stays linear and a wider generated program executes."""
        from esolangs.languages.eval.tests.resource_witnesses import _parity_flipped

        # Parity itself counts; one flipped row keeps the literal table.
        sizes = []
        for width in range(6, 13):
            table = _parity_flipped(width)
            with _without_counts():
                sizes.append(len(boolean.eval(table)) / len(table))
        assert sizes == sorted(sizes, reverse=True)
        assert sizes[-1] < 2.1

        n = 6
        table = _parity_flipped(n)
        with _without_counts():
            template = esolangs.generate("Eval", table)
        # The template is the exact shape of every program it fills to; the
        # paired lookup ships here (the diagram is 147).
        assert len(template.source) == len(self.instantiate(template, [0] * n)) == 131
        for combo in range(2**n):
            bits = row_bits(combo, n)
            got = self.run_eval(self.instantiate(template, bits))
            assert got == str(int(table[combo])), f"inputs {bits}"

    @pytest.mark.medium
    def test_every_drop_plan_drops_its_rows(self) -> None:
        """Each size and nesting pops exactly ``rows``, and the price is its length."""
        for rows in [1, 2, 8, 24, 32, 128, 1024, 3 << 12]:
            shipped = boolean.drop_plan(rows)
            twos = (rows & -rows).bit_length() - 1
            for k in range(twos + 1):
                for j in range(max(k, 1)):
                    plan = boolean.DropPlan(rows >> k, 1 << k - j, 1 << j if k else 0)
                    merged = 2 * (plan.outer > 0)
                    assert len(plan.text) - merged == plan.length >= shipped.length
                    kept = self.run_eval("0+" + "0" * rows + plan.text + ".")
                    assert kept == "1", (rows, k, j)
                    assert self.run_eval("0+0" + "0" * rows + plan.text + ".") == "0"

    def test_lookup_computes_its_table(self) -> None:
        """The lookup answers on both sides of the first string drop, at n=6."""
        from esolangs.languages.eval.tests.resource_witnesses import _parity_flipped

        # Symmetric tables count, so these are one row off parity and AND.
        for table in (
            "0110100110010110",
            _parity_flipped(5),
            "0" * 30 + "10",
            _parity_flipped(6),
            "0" * 126 + "10",
        ):
            n = len(table).bit_length() - 1
            with _without_diagram():
                template = esolangs.generate("Eval", table)
            assert ('"' in template.source) == (n >= 6)
            for combo in range(2**n):
                program = self.instantiate(template, row_bits(combo, n))
                assert self.run_eval(program) == table[combo], (table, combo)


def _check_constants() -> None:
    from esolangs.languages.eval.interpreter import run

    for n, bit, _options, template in constant_artifacts("Eval", range(1, 13)):
        assert template.source.count("$") == 2 * n
        assert template.bindings.setters == (PAIR,) * n
        for bits in ([0] * n, [1] * n):
            program = esolangs.Language("Eval").instantiate(template, bits)
            io = ScriptedIO("7")
            run(program.source, io)
            assert io.getvalue() == bit
            assert io.reads == 0
            assert io.input_char() == ord("7")


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Eval", 177)
