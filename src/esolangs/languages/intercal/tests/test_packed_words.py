"""Execute both word layouts and check the large-witness counting certificates."""

from math import isqrt

import pytest

from esolangs.languages.intercal import generator
from esolangs.languages.intercal._words import packed_words
from esolangs.languages.intercal.descriptor import PAIR, TEMPLATE_CHAR
from esolangs.languages.intercal.interpreter import _Machine, run
from esolangs.languages.intercal.proof_formulas import workspace_terms
from esolangs.languages.intercal.tests.formulas import packed_size
from esolangs.languages.intercal.tests.resource_witnesses import (
    _matching_member,
    _word_rank,
    packed_witness,
)
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.generator_support import run_filled


@pytest.mark.medium
@pytest.mark.parametrize(("n", "limit"), [(4, 8), (6, 2), (6, 1), (7, 1), (8, 1)])
def test_packed_words_and_stashes(n, limit):
    table = packed_witness(n)
    program = packed_words(table, n, limit)
    assert len(program.source) == packed_size(n, limit)
    terms = workspace_terms(n, program.source)
    bound = terms["B"] + terms["S"].bit_length()
    peak = 0
    for row, expected in enumerate(table):
        assert run_filled(run, program.source, [PAIR] * n, row, n, TEMPLATE_CHAR) == (
            "I\n" if expected == "1" else "_\n\n"
        )
        if row in (0, len(table) - 1, ((1 << min(limit, n - 4)) - 1) << 4):
            stream = ScriptedIO()
            parts = program.source.split("@@")
            filled = parts[0] + "".join(
                PAIR[int(bit)] + tail
                for bit, tail in zip(f"{row:0{n}b}", parts[1:], strict=True)
            )
            machine = _Machine(filled, stream)
            state = WrittenState(machine.workspace_snapshot())
            steps = 0
            while not machine.halted:
                machine.step()
                state.sample(machine.workspace_snapshot())
                steps += 1
            assert steps == terms["S"]
            peak = max(peak, state.bits)
    assert peak == bound


@pytest.mark.medium
@pytest.mark.parametrize("limit", [1, 65535])
def test_projected_slots_preserve_order_and_workspace(limit):
    kept = (1, 2, 3, 5, 6, 7)
    n = 9
    inner = packed_witness(len(kept))
    table = "".join(
        inner[int("".join(row[i] for i in kept), 2)]
        for row in (f"{value:0{n}b}" for value in range(1 << n))
    )
    code = packed_words(inner, n, limit, kept).source
    terms = workspace_terms(n, code)
    bound = terms["B"] + terms["S"].bit_length()
    peak = 0
    parts = code.split("@@")
    for row, expected in enumerate(table):
        filled = parts[0] + "".join(
            PAIR[int(bit)] + tail
            for bit, tail in zip(f"{row:0{n}b}", parts[1:], strict=True)
        )
        stream = ScriptedIO()
        machine = _Machine(filled, stream)
        state = WrittenState(machine.workspace_snapshot())
        for _ in range(terms["S"]):
            machine.step()
            state.sample(machine.workspace_snapshot())
        assert machine.halted
        assert stream.getvalue() == ("I\n" if expected == "1" else "_\n\n")
        peak = max(peak, state.bits)
    assert peak == bound


@pytest.mark.medium
def test_oversize_diagram_uses_legal_packed_alternative(monkeypatch):
    n = 18
    table = packed_witness(n)
    monkeypatch.setattr(generator, "_VARIABLE_MAX", 19)
    assert generator._intercal_shared(table, tuple(range(n))) is None
    code = generator.intercal(table)
    assert len(code) == packed_size(n)
    for bit in "01":
        row = table.index(bit)
        assert run_filled(run, code, [PAIR] * n, row, n, TEMPLATE_CHAR) == (
            "I\n" if bit == "1" else "_\n\n"
        )


def test_pair_witness_surplus():
    for n in range(36, 41):
        r = 8 if n < 40 else 12
        d = 2 * ((1 << (n - 5)) // (2 * r))
        v = (d + 53999) // 54000
        u = 2 * v * (99 if r == 8 else 9)
        loss = 15 * 65535 + 22212 * (isqrt(d - 1) + 3)
        surplus = ((r + 1) * 17 - 20 * r + 28) * (d - u) - (r + 1) * loss
        surplus -= 2 * v * 11106 + 8 * (r - 1) * u + 40 * r
        assert surplus > 3 * d
        assert d < 54000 * 53999
        assert _word_rank(n, 0) != _word_rank(n, 1)
    assert (1 << 33) - 200000 * (1 << 14) > 65535 + 65535**2
    assert _word_rank(42, (1 << 37) - 1) is not None
    assert _word_rank(42, 1 << 37) is None
    pairs = [
        (_matching_member(i, 32), _matching_member(i + 1, 32)) for i in range(0, 384, 2)
    ]
    assert len(set(pairs)) == len(pairs)
    assert all(sum(i in pair for pair in pairs) == 12 for i in range(32))
