"""Run the wide layout with dense source and with indexed 63-input banks."""

from bisect import bisect_right
from functools import partial

import pytest

from esolangs.languages.flipscript import _sweep, generator
from esolangs.languages.flipscript.interpreter import _Machine
from esolangs.languages.flipscript.proof_formulas import sweep_steps, workspace_terms
from esolangs.languages.flipscript.tests.formulas import sweep_size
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


def test_public_sweep_and_sparse_direct_lookup(monkeypatch):
    n = 13
    prefix = 10
    monkeypatch.setattr(generator, "_MAX_HIGH_BITS", 1)
    monkeypatch.setattr(generator, "_EXACT_LINES", 100)
    monkeypatch.setattr(
        _sweep, "swept_lookup", partial(_sweep.swept_lookup, prefix=prefix)
    )

    # Free bits vary all input positions; the reserved word endings attain
    # the same literal prices as the full-scale banks.
    def bit(row):
        pos = (row >> (n - prefix)) % 512
        if pos % 16 >= 13:
            return str(int(pos % 16 != 15 or pos // 48 % 2 or pos >= 480))
        return str((row ^ (row // 9)).bit_count() % 2)

    table = "".join(map(bit, range(1 << n)))
    code = generator.flipscript(table)
    assert "down num Q=input" in code
    assert len(code) == sweep_size(n, prefix)
    terms = workspace_terms(n, code)
    workspace = terms["V"] + terms["R"].bit_length() + (2 * n).bit_length()
    for row in (0, 47, 511, 1024, 8189):
        assert _run(code.splitlines(), n, row) == (
            table[row],
            sweep_steps(n, prefix),
            workspace,
        )
    sparse = table[:512] * 16
    code = generator.flipscript(sparse)
    assert "num W=" in code
    assert "down num Q=input" not in code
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
                # Widest banks have a 198-character word and a return jump.
                self.characters += 206 * self.banks + len("jump H+1*2\n\n\n")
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
            assert len(line) == 198
        return line


@pytest.mark.parametrize("prefix", [10, 60])
def test_indexed_native_sweep(monkeypatch, prefix):
    height = 3
    n = prefix + height

    def bit(row):
        # Place a scaled prefix at the low end of the physical 60-bit address.
        return wide_bit(63, row)

    if prefix == 10:
        table = "".join(map(bit, range(1 << n)))
        dense = _sweep.swept_lookup(table, n, prefix).splitlines()
    monkeypatch.setattr(_sweep, "_banks", lambda rank, *_: [f"group {rank}"])
    source = _sweep.swept_lookup(_Ranks(), n, prefix)
    image = _BankImage(source, prefix - 9, height, bit)
    if prefix == 10:
        assert list(image) == dense
    assert image.characters == sweep_size(n, prefix)
    # A one-hot tag makes a wrong suffix order select zero.
    probes = [((1 << i) << 7) + i for i in range(min(8, n - 7))]
    assert all(bit(row) == "1" for row in probes)
    for row in (0, 47, 65, 1024, (1 << n) - 1, *probes):
        assert _run(image, n, row) == (
            bit(row),
            sweep_steps(n, prefix),
            4220 if prefix == 60 else 2798,
        )
    if prefix == 60:
        # The old diagram rounded its jump on this table and printed 1 at row 1024.
        def old_bit(row):
            a, index = divmod(row, 128)
            return str((((1 << 62) | a) >> (127 - index)) & 1)

        image = _BankImage(source, prefix - 9, height, old_bit, widest=False)
        for row in (65, 1024, 1089):
            assert _run(image, n, row)[0] == old_bit(row)
