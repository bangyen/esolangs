"""Run the wide layout with dense source and with indexed 60- and 63-input banks."""

from bisect import bisect_right

import pytest

from esolangs.languages.flipscript import generator
from esolangs.languages.flipscript.interpreter import _Machine
from esolangs.languages.flipscript.tests import _sweep
from esolangs.languages.flipscript.tests.resource_witnesses import wide_bit
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState


def _run(image, n, row):
    stream = ScriptedIO("".join(bit + "\n" for bit in f"{row:0{n}b}"))
    machine = _Machine((image, (1, 0)), stream)
    state = WrittenState(machine.workspace_snapshot())
    steps = 0
    while not machine.halted:
        machine.step()
        state.sample(machine.workspace_snapshot())
        steps += 1
    assert stream.progress() == 2 * n
    return stream.getvalue(), steps, state.bits


@pytest.mark.medium
def test_public_gray_scan_and_sparse_direct_lookup(monkeypatch):
    n = 11
    monkeypatch.setattr(generator, "_MAX_HIGH_BITS", 1)
    monkeypatch.setattr(generator, "_EXACT_LINES", 100)
    monkeypatch.setattr(generator, "machine", lambda *_: None)
    monkeypatch.setattr(generator, "_counted", lambda *_: None)
    monkeypatch.setattr(generator, "_arrayed", lambda *_, **__: None)
    # Long division wins the sparse table below.  With every route on the
    # packed lookup still ships, e.g. on the 12 tables' select at n=11, and the
    # Gray scan above 57 inputs (notes/size-round-27/flipscript/build/routes_alive.py).
    monkeypatch.setattr(generator, "_DIVIDED", False)

    table = "".join(str((row ^ (row // 9)).bit_count() % 2) for row in range(1 << n))
    code = generator.flipscript(table)
    assert "flip(TAILA==1)" in code
    for row in (0, 1, 47, 1024):
        answer, steps, _written = _run(code.splitlines(), n, row)
        assert answer == table[row]
        assert steps <= 6 * (1 << n) + 3 * n + 4
    # A short diagram ships without pricing the scan.
    parity = "".join(str(row.bit_count() % 2) for row in range(1 << n))
    code = generator.flipscript(parity)
    assert code == generator._diagram(parity, n)
    for row in (0, 1, 47, 1024):
        assert _run(code.splitlines(), n, row)[0] == parity[row]
    sparse = table[:512] * 4
    code = generator.flipscript(sparse)
    assert "num W=" in code
    assert _run(code.splitlines(), n, 1025)[0] == sparse[1025]


class _Ranks:
    def __getitem__(self, span):
        return span.start


class _BankImage:
    """Expand only the addressed word lines of a real sweep's leaf groups."""

    def __init__(self, source, high, height, bit, *, widest=True):
        self.parts = source.splitlines()
        self.banks = 1 << high
        self.height = height
        self.bit = bit
        self.widest = widest
        self.starts = []
        self.count = 0
        self.characters = -1
        for line in self.parts:
            self.starts.append(self.count)
            if line.startswith("group "):
                self.count += 2 * self.banks + 3
                # Widest banks have a 196-character word and a return jump.
                self.characters += 204 * self.banks + len("jump H+1*2\n\n\n")
            else:
                self.count += 1
                self.characters += len(line) + 1

    def __len__(self):
        return self.count

    def __getitem__(self, at):
        if not 0 <= at < self.count:
            raise IndexError(at)
        section = bisect_right(self.starts, at) - 1
        line = self.parts[section]
        if not line.startswith("group "):
            return line
        offset = at - self.starts[section]
        if offset == 0:
            return "jump H+1*2"
        if offset in (1, 2 * self.banks + 2):
            return ""
        bank, returning = divmod(offset - 2, 2)
        if returning:
            return "jump J"
        rank = int(line.split()[1])
        word = "".join(
            self.bit((i << self.height) + rank)
            for i in range(512 * bank, 512 * (bank + 1))
        )
        line = generator._word_line(word)
        if self.widest:
            assert len(line) == 196
        return line


@pytest.mark.medium
@pytest.mark.parametrize("prefix", [10, 57])
def test_indexed_native_sweep(monkeypatch, prefix):
    height = 3
    n = prefix + height

    def bit(row):
        # Place a scaled prefix at the low end of the physical 57-bit address.
        return wide_bit(60, row)

    if prefix == 10:
        table = "".join(map(bit, range(1 << n)))
        dense = _sweep.swept_lookup(table, n, prefix).splitlines()
    monkeypatch.setattr(_sweep, "_banks", lambda rank, *_: [f"group {rank}"])
    source = _sweep.swept_lookup(_Ranks(), n, prefix)
    image = _BankImage(source, prefix - 9, height, bit)
    if prefix == 10:
        assert list(image) == dense
    # A one-hot tag makes a wrong suffix order select zero.
    probes = [((1 << i) << 7) + i for i in range(min(8, n - 7))]
    assert all(bit(row) == "1" for row in probes)
    for row in (0, 47, 65, 1024, (1 << n) - 1, *probes):
        assert _run(image, n, row)[0] == bit(row)
    if prefix == 57:
        # The old diagram rounded its jump on this table and printed 1 at row 1024.
        def old_bit(row):
            a, index = divmod(row, 128)
            return str((((1 << 62) | a) >> (127 - index)) & 1)

        source = _sweep.swept_lookup(_Ranks(), 63, prefix)
        image = _BankImage(source, prefix - 9, 6, old_bit, widest=False)
        for row in (65, 1024, 1089):
            assert _run(image, 63, row)[0] == old_bit(row)
