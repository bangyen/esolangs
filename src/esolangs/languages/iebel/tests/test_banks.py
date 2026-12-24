"""IEBEL word banks and register banks answer every row."""

from random import Random

import pytest

from esolangs.languages.iebel import generator
from esolangs.languages.iebel._banks import (
    bank_layout,
    bank_lookup,
    suffix_bits,
)
from esolangs.languages.iebel._registers import bank_bits, register_lookup
from esolangs.languages.iebel.generator import _chains, iebel
from esolangs.languages.iebel.interpreter import _Machine, _parse
from esolangs.languages.iebel.tests.resource_witnesses import (
    jump_table,
    resource_tables,
)
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState


@pytest.mark.parametrize("n", [7, 8, 10, 12, 14, 16])
def test_full_alphabet_attains_size_and_workspace(n: int) -> None:
    table = jump_table(n)
    layout = bank_layout(n, suffix_bits(n))
    source = bank_lookup(table, layout)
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


def test_register_banks_read_ignored_inputs(monkeypatch: pytest.MonkeyPatch) -> None:
    """One more read each, wherever it falls."""
    # A diagram over held inputs is shorter on this table, 300 chars to 402.
    monkeypatch.setattr(generator, "named_orders", lambda _: ())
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


@pytest.mark.parametrize(("n", "size"), [(8, 735), (12, 5210)])
def test_register_banks_win_random_tables(n: int, size: int) -> None:
    table = f"{Random(1847).getrandbits(1 << n):0{1 << n}b}"
    assert iebel(table) == register_lookup(table, n)
    assert len(iebel(table)) <= size
