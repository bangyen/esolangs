"""IEBEL register banks answer every row."""

from random import Random

import pytest

from esolangs.languages.iebel import generator
from esolangs.languages.iebel._registers import bank_bits, register_lookup
from esolangs.languages.iebel.generator import iebel
from esolangs.languages.iebel.interpreter import _Machine, _parse
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState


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
