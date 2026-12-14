"""Finite label comparisons and native witnesses for the public layout race."""

from random import Random

import pytest

from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.nandypants._banks import bank_shape
from esolangs.languages.nandypants.generator import nandypants
from esolangs.languages.nandypants.interpreter import _Machine, _parse
from esolangs.languages.nandypants.proof_formulas import (
    bank_price,
    execution_terms,
    label_digits,
    workspace_terms,
)
from esolangs.languages.nandypants.tests.resource_witnesses import resource_tables
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState


def _chain_lower(n: int) -> int:
    height = saturated_residual_levels(n)
    alphabet = 1 << (1 << height)
    pairs = 1 << (n - height - 1)
    # Upper tree, pair blocks and all nonconstant words. The root saves seven reads.
    fixed = 8 * (2 * pairs - 1 + alphabet - 2) - 7 + 5 + 24
    upper = 2 * label_digits(3, pairs - 1)
    if 2 * pairs == alphabet:
        mixed = 2 * label_digits(3, pairs - 2)
    else:
        prior_heads = pairs - alphabet // 2 - 1
        occurrences = 2 * pairs - 4 * pairs // alphabet - alphabet // 2 + alphabet - 2
        mixed = occurrences * len(str(2 * prior_heads + 1))
    return fixed + upper + mixed


@pytest.mark.medium
def test_race_below_analytic_cutoff() -> None:
    for n in range(7, 1025):
        assert _chain_lower(n) > bank_price(n)[0], n


@pytest.mark.medium
@pytest.mark.parametrize("n", [5, 6, 7, 8, 10, 14, 16])
def test_public_size_steps_and_workspace(n: int) -> None:
    selector, _, suffix = bank_shape(n)
    size, tokens = bank_price(n)
    last = (1 << n) - 1
    slow_row = (1 << n) - (1 << (n - selector)) + (1 << suffix) - 1
    for table, row, kind in zip(
        resource_tables(n), (0, slow_row, last), ("size", "steps", "space"), strict=True
    ):
        source = nandypants(table)
        assert len(source) == size
        assert len(_parse(source).tokens) == tokens
        stream = ScriptedIO(f"{row:0{n}b}")
        machine = _Machine(source, stream)
        written = WrittenState(machine.workspace_snapshot())
        steps = 0
        while not machine.halted:
            machine.step()
            written.sample(machine.workspace_snapshot())
            steps += 1
        assert stream.getvalue() == table[row]
        assert stream.progress() == n
        if kind == "steps":
            assert steps == execution_terms(n, "")["E"]
        if kind == "space":
            assert written.bits == workspace_terms(n, "")["V"]


def test_pruned_word_labels() -> None:
    rng = Random(1847)
    table = "".join(f"{rng.randrange(12):04b}" for _ in range(64))
    source = nandypants(table)
    assert "}" in source
    assert len(source) < bank_price(8)[0]
    image = (source, _parse(source))
    for row, bit in enumerate(table):
        stream = ScriptedIO(f"{row:08b}")
        machine = _Machine(image, stream)
        while not machine.halted:
            machine.step()
        assert stream.getvalue() == bit
        assert stream.progress() == 8


def test_projected_banks_consume_ignored_bytes_in_order() -> None:
    inner = resource_tables(5)[0]
    # Drop a leading, an interior and a trailing byte in one program.
    table = "".join(
        inner[int(bits[1:3] + bits[4:7], 2)]
        for bits in (f"{i:08b}" for i in range(256))
    )
    source = nandypants(table)
    assert len(source) == len(nandypants(inner)) + 24
    image = (source, _parse(source))
    for row, bit in enumerate(table):
        stream = ScriptedIO(f"{row:08b}" + "Q")
        machine = _Machine(image, stream)
        while not machine.halted:
            machine.step()
        assert stream.getvalue() == bit
        assert stream.input_char() == ord("Q")
