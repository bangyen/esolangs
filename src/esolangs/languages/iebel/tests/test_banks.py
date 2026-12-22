"""Certificates for the finite address-width cuts and the public word-bank race."""

from random import Random

import pytest

from esolangs.languages.iebel._banks import (
    Banks,
    bank_layout,
    bank_lookup,
    selector_lines,
    suffix_bits,
)
from esolangs.languages.iebel._registers import bank_bits, register_lookup
from esolangs.languages.iebel.generator import _chains, iebel
from esolangs.languages.iebel.interpreter import _Machine, _parse
from esolangs.languages.iebel.tests.bank_formulas import (
    bank_price,
    other_bits,
    other_steps,
    register_bits,
    register_steps,
)
from esolangs.languages.iebel.tests.formulas import _claims, layout_counts
from esolangs.languages.iebel.tests.resource_witnesses import (
    jump_table,
    resource_tables,
)
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.witness_tables import saturated_residual_levels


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
    layout = bank_layout(n, suffix_bits(n))
    source = bank_lookup(table, layout)
    assert (
        len(iebel(table)) < len(source) == bank_price(layout) < len(_chains(table, n))
    )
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
            assert written.bits == other_bits(n)


@pytest.mark.parametrize(
    ("n", "witness", "row"),
    [
        (7, 2, 77),
        (8, 1, 131),
        (9, 0, 127),
        (10, 1, 771),
        (11, 1, 1551),
        (12, 1, 3595),
        (13, 1, 7175),
    ],
)
def test_longest_run_without_registers(n: int, witness: int, row: int) -> None:
    table = resource_tables(n)[witness]
    stream = ScriptedIO(f"{row:0{n}b}")
    source = min(
        _chains(table, n), bank_lookup(table, bank_layout(n, suffix_bits(n))), key=len
    )
    machine = _Machine(source, stream)
    steps = 0
    while not machine.halted:
        machine.step()
        steps += 1
    assert steps == other_steps(n)
    assert stream.getvalue() == table[row]


def test_pruned_decoder_relocates_later_bank_targets() -> None:
    rng = Random(1847)
    table = "".join(f"{rng.randrange(15):04b}" for _ in range(256))
    source = bank_lookup(table, bank_layout(10, 2))
    assert "4 4 0" in source
    ops = _parse(source)
    assert len(ops) == bank_layout(10, 2).full_lines - 2
    for row, bit in enumerate(table):
        stream = ScriptedIO(f"{row:010b}")
        machine = _Machine(ops, stream)
        while not machine.halted:
            machine.step()
        assert stream.getvalue() == bit


@pytest.mark.parametrize("n", [6, 7, 9, 11])
def test_register_banks_take_every_byte(n: int) -> None:
    """Bytes that name full registers step back from a free literal."""
    rng = Random(n)
    size = 1 << bank_bits(n)
    for pool in (range(256), range(size + 2), range(size + 2 * n), (0, 1, 255)):
        words = [rng.choice(pool) for _ in range(1 << (n - 3))]
        table = "".join(f"{word:08b}"[::-1] for word in words)
        source = register_lookup(table, n)
        ops = _parse(source)
        for row in range(1 << n) if n == 6 else rng.sample(range(1 << n), 24):
            stream = ScriptedIO(f"{row:0{n}b}")
            machine = _Machine(ops, stream)
            written = (
                WrittenState(machine.workspace_snapshot()) if row % 8 == 0 else None
            )
            steps = 0
            while not machine.halted:
                machine.step()
                steps += 1
                if written is not None:
                    written.sample(machine.workspace_snapshot())
            assert stream.getvalue() == table[row], (n, row)
            assert stream.progress() == n
            assert steps <= register_steps(n)
            assert written is None or written.bits <= register_bits(n)


def test_register_banks_read_ignored_inputs() -> None:
    """One more read each, wherever it falls."""
    rng = Random(6)
    core = f"{rng.getrandbits(64):064b}"
    plain = register_lookup(core, 6)
    for _ in range(12):
        n = rng.randrange(7, 10)
        inputs = sorted(rng.sample(range(n), 6))
        table = "".join(
            core[int("".join(f"{row:0{n}b}"[i] for i in inputs), 2)]
            for row in range(1 << n)
        )
        source = iebel(table)
        assert source.count("\n") == plain.count("\n") + n - 6
        ops = _parse(source)
        for row in rng.sample(range(1 << n), 24):
            stream = ScriptedIO(f"{row:0{n}b}")
            machine = _Machine(ops, stream)
            steps = 0
            while not machine.halted:
                machine.step()
                steps += 1
            assert stream.getvalue() == table[row], (inputs, row)
            assert stream.progress() == n
            assert steps <= register_steps(n)


@pytest.mark.parametrize(("n", "size"), [(6, 430), (8, 735), (12, 5210)])
def test_register_banks_win_random_tables(n: int, size: int) -> None:
    table = f"{Random(1847).getrandbits(1 << n):0{1 << n}b}"
    assert iebel(table) == register_lookup(table, n)
    assert len(iebel(table)) <= size
