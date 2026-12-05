"""Worst-case witnesses for the public tree and bank comparison."""

from decimal import Decimal

import pytest

from esolangs import Language
from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.bitdeque.generator import bitdeque
from esolangs.languages.bitdeque.interpreter import _Machine
from esolangs.languages.bitdeque.proof_formulas import (
    bank_price,
    full_layout,
    workspace_terms,
)
from esolangs.languages.bitdeque.tests.resource_witnesses import cycle_table
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.proofs._witnesses import _bitdeque_worst


def _digits(n: int) -> int:
    return Decimal(n).adjusted() + 1


def _numbered(first: int, stride: int, count: int) -> int:
    digits = count
    cut = 10
    while cut <= first + stride * (count - 1):
        shorter = max(0, (cut - first + stride - 1) // stride)
        digits += count - min(count, shorter)
        cut *= 10
    return digits


def _tree_lower(n: int) -> int:
    height = saturated_residual_levels(n)
    alphabet = 1 << (1 << height)
    halves = 1 << (1 << (height - 1))
    pairs = 1 << (n - height - 1)
    start = 2 * n + 6
    cost = 12 * n + 12 * (2 * pairs - 1) + _numbered(start, 2, pairs - 1)
    if 2 * pairs == alphabet:
        cost += _numbered(start, 4, pairs - 2)
    else:
        cost += 13 * (pairs - 1) + (2 * pairs // alphabet) * _numbered(
            start, 4, alphabet - 2
        )
    return cost + 25 * (alphabet - 2) + 2 * halves * _numbered(start, 2, halves - 2)


def _bank_upper(n: int) -> int:
    layout = full_layout(n)
    q, groups = layout.choices, 1 << layout.height
    pc = _digits(layout.end)
    cost = 150 + 6 * pc + 12 * n + (q + groups - 2) * (12 + pc)
    cost += q * (18 + pc) + 7 * q // 2 + 5 * q * (q - 1) // 2 + 14 * (q - 1)
    cost += q * groups * (10 + _digits(layout.load - 1))
    last = 10
    for level in range(2, layout.suffix + 1):
        halves = 1 << (1 << (level - 1))
        digits = _digits(last)
        cost += halves * (21 + digits) + (halves**2 - halves) * (25 + 2 * digits)
        last += 4 * halves**2
    return cost


@pytest.mark.medium
def test_cycle_wins_the_finite_comparison() -> None:
    for n in range(9, 1025):
        assert _tree_lower(n) > _bank_upper(n), n


@pytest.mark.parametrize("n", [6, 7, 8, 9, 12, 13, 16])
def test_cycle_attains_public_price_and_workspace(n: int) -> None:
    table = cycle_table(n)
    language = Language("Bitdeque")
    template = language.generate(table)
    assert len(template.source) == bank_price(n)
    mask = sum(1 << j for j in range(n - 2, -1, -2))
    last = (len(table) - 1) ^ mask
    for row in range(len(table)) if n <= 8 else (0, len(table) // 3, last):
        source = language.instantiate(template, list(map(int, f"{row:0{n}b}"))).source
        stream = ScriptedIO()
        machine = _Machine(source, stream)
        assert machine.size == full_layout(n).end
        written = WrittenState(machine.workspace_snapshot()) if row == last else None
        while not machine.halted:
            machine.step()
            if written:
                written.sample(machine.workspace_snapshot())
        machine.step()
        assert stream.getvalue() == table[row]
        if written:
            written.sample(machine.workspace_snapshot())
            assert written.bits == workspace_terms(n, "")["V"]


def test_longest_tree_path_still_wins_at_small_arities() -> None:
    for n in range(6, 14):
        table = _bitdeque_worst(n)
        assert bitdeque(table).startswith("GOTO 4 ")
        mask = sum(1 << j for j in range(n - 2, -1, -2))
        row = mask ^ (1 << (n - 1))
        language = Language("Bitdeque")
        source = language.instantiate(
            language.generate(table), list(map(int, f"{row:0{n}b}"))
        ).source
        stream = ScriptedIO()
        machine = _Machine(source, stream)
        steps = 0
        while not machine.halted:
            machine.step()
            steps += 1
        machine.step()
        assert stream.getvalue() == table[row]
        assert steps == 7 * n + 10


def test_projected_bank_restores_setter_register() -> None:
    inner = cycle_table(6)
    table = "".join(
        inner[int(bits[1:4] + bits[5:8], 2)]
        for bits in (f"{i:09b}" for i in range(512))
    )
    language = Language("Bitdeque")
    template = language.generate(table, width=16)
    assert len(template.source) < bank_price(9)
    assert len(template.spans) == 9
    for row, bit in enumerate(table):
        source = language.instantiate(template, list(map(int, f"{row:09b}"))).source
        stream = ScriptedIO()
        machine = _Machine(source, stream)
        while not machine.halted:
            machine.step()
        machine.step()
        assert stream.getvalue() == bit
