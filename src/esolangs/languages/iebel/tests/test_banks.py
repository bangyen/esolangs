"""Certificates for the finite address-width cuts and the public word-bank race."""

from random import Random

import pytest

from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.iebel._banks import (
    Banks,
    bank_layout,
    selector_lines,
    suffix_bits,
)
from esolangs.languages.iebel.generator import iebel
from esolangs.languages.iebel.interpreter import _Machine, _parse
from esolangs.languages.iebel.tests.bank_formulas import (
    bank_price,
    execution_terms,
    workspace_terms,
)
from esolangs.languages.iebel.tests.formulas import _claims, layout_counts
from esolangs.languages.iebel.tests.resource_witnesses import (
    jump_table,
    resource_tables,
)
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState


def _digit_sum(last: int) -> int:
    width = len(str(last))
    return (last + 1) * width - (10**width - 1) // 9


def _chain_witness_lower(n: int) -> int:
    height = saturated_residual_levels(n)
    children = 1 << (1 << height)
    parents = 1 << (n - height - 1)
    claimed = _claims(parents, children)
    unmatched = parents - claimed
    counts = layout_counts(n, "")
    cost = 34 + 7 * counts["B"] + 5 * counts["J"] + _digit_sum(parents - 1)
    cost += (2 * parents - claimed) * len(str(parents))
    # Short addresses on the two sides of the row-ordered unmatched pairs.
    cost -= (8 * unmatched + 2 * (unmatched // (claimed - 1)) + 2) // 3
    for level in range(height):
        alphabet = 1 << (1 << level)
        cost += 2 * (alphabet - 1) * _digit_sum(alphabet)
    return cost


def _bank_upper(layout: Banks) -> int:
    cost = sum(len(line) + 1 for line in selector_lines(layout.selectors)) + 28
    groups = 1 << layout.height
    cost += (groups - 1) * (12 + len(str(layout.full_lines)))
    registers = 1 + sum(len(str(4 + i)) for i in range(layout.selectors - 1))
    cost += groups * (registers + layout.selectors * (4 + layout.word_digits))
    for level in range(layout.suffix):
        children = 1 << (1 << level)
        words = children**2
        cost += 7 * words + (2 * words - children) * (5 + layout.word_digits)
    return cost - 1


@pytest.mark.medium
def test_joint_witness_wins_through_the_analytic_cutoff() -> None:
    for n in range(8, 1025):
        layout = bank_layout(n, suffix_bits(n))
        assert _chain_witness_lower(n) >= _bank_upper(layout), n


@pytest.mark.parametrize("n", [7, 8, 10, 12, 14, 16])
def test_full_alphabet_attains_size_and_workspace(n: int) -> None:
    table = jump_table(n)
    source = iebel(table)
    layout = bank_layout(n, suffix_bits(n))
    assert len(source) == bank_price(layout)
    ops = _parse(source)
    assert len(ops) == layout.full_lines
    rows = range(1 << n) if n <= 8 else (0, (1 << n) // 3, (1 << n) - 1)
    for row in rows:
        stream = ScriptedIO(f"{row:0{n}b}")
        machine = _Machine(ops, stream)
        written = (
            WrittenState(machine.workspace_snapshot()) if row == (1 << n) - 1 else None
        )
        while not machine.halted:
            machine.step()
            if written is not None:
                written.sample(machine.workspace_snapshot())
        assert stream.getvalue() == table[row]
        assert stream.progress() == n
        if written is not None:
            assert written.bits == workspace_terms(n, "")["V"]


@pytest.mark.parametrize(
    ("n", "witness", "row"),
    [
        (7, 2, 77),
        (8, 1, 131),
        (9, 0, 127),
        (10, 1, 771),
        (11, 1, 1551),
        (12, 1, 3103),
        (13, 0, 2047),
    ],
)
def test_longest_public_run(n: int, witness: int, row: int) -> None:
    table = resource_tables(n)[witness]
    stream = ScriptedIO(f"{row:0{n}b}")
    machine = _Machine(iebel(table), stream)
    steps = 0
    while not machine.halted:
        machine.step()
        steps += 1
    assert steps == execution_terms(n, "")["E"]
    assert stream.getvalue() == table[row]


def test_pruned_decoder_relocates_later_bank_targets() -> None:
    rng = Random(1847)
    table = "".join(f"{rng.randrange(15):04b}" for _ in range(256))
    source = iebel(table)
    assert "4 4 0" in source
    ops = _parse(source)
    assert len(ops) == bank_layout(10, 2).full_lines - 2
    for row, bit in enumerate(table):
        stream = ScriptedIO(f"{row:010b}")
        machine = _Machine(ops, stream)
        while not machine.halted:
            machine.step()
        assert stream.getvalue() == bit
