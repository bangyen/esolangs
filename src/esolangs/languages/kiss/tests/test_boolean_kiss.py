"""Tests for the Kiss Boolean generator."""

import pytest

import esolangs
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import assert_every_row, constant_programs
from tests.support.witness_tables import SMALL_TABLES as TABLES


@pytest.mark.medium
def test_every_row_prints_its_answer(monkeypatch) -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
            _check_shared_terms()
            _check_shared_at_n16()
        assert_every_row("Kiss", table)
    from esolangs.languages.kiss import generator

    canonical = generator.subtree_ids

    def wrong_children(table):
        ids = [list(row) for row in canonical(table)]
        ids[1][1] = ids[1][0]
        return ids

    with monkeypatch.context() as patch:
        patch.setattr(generator, "subtree_ids", wrong_children)
        with pytest.raises(AssertionError):
            assert_every_row("Kiss", "0011")


def _check_constants() -> None:
    from esolangs.languages.kiss.interpreter import _Machine

    for n, bit, options, program in constant_programs("Kiss", range(1, 13)):
        if not options:
            assert len(program) == 9 * n
        peak_steps = 0
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("Kiss", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "7", expected=n)
            machine = _Machine(program, io)
            steps = count_steps(machine, 999)
            assert io.getvalue().strip() == bit
            assert io.past_end == 0
            assert io.input_char() == ord("7")
            if not options:
                assert steps <= 4 * n - 1
                peak_steps = max(peak_steps, steps)
        if not options:
            assert peak_steps == 4 * n - 1


def _shared_runs(source: str, n: int, rows):
    """Yield each row's answer, rewrites and written bits."""
    from esolangs.languages.kiss.interpreter import _Machine
    from esolangs.runtime.io import ScriptedIO
    from tests.support.generator_support import measure_run

    for row in rows:
        machine = _Machine(source, ScriptedIO(f"{row:0{n}b}\n"))
        steps, written = measure_run(machine)
        yield machine.io.getvalue(), steps, written.bits


def _check_shared_terms() -> None:
    """W and K are each shared program's worst over every row, exactly.

    Equality is the positive control: a term one short fails.  The tables
    are narrow, random, and a five-state automaton (widths 1 to 5).
    """
    import random

    from esolangs.languages.kiss.generator import _shared
    from esolangs.languages.kiss.proof_formulas import execution_terms, workspace_terms
    from tests.support.witness_tables import mod3_narrow

    rng = random.Random(5)
    step = [[rng.randrange(5) for _ in range(10)] for _ in range(5)]
    states = []
    for row in range(32):
        state = 0
        for depth in range(5):
            state = step[depth][2 * state + (row >> (4 - depth) & 1)]
        states.append("01"[state % 2])
    noise = "".join(rng.choice("01") for _ in range(16))
    for n, table in ((5, mod3_narrow(5)), (4, noise), (5, "".join(states))):
        source = _shared(table, n, 1 << 30)
        assert source is not None
        runs = list(_shared_runs(source, n, range(1 << n)))
        assert [answer for answer, _, _ in runs] == list(table)
        assert max(steps for _, steps, _ in runs) == execution_terms(n, source)["K"]
        assert max(bits for _, _, bits in runs) == workspace_terms(n, source)["W"]
    # Any other route has no shared terms.
    plain = esolangs.generate("Kiss", "0110").source
    assert execution_terms(2, plain) == {"K": 0}
    assert workspace_terms(2, plain)["W"] == 0


def _check_shared_at_n16() -> None:
    """The shared levels ship on a narrow table, far under the tree."""
    from esolangs.languages.kiss.generator import _unshared
    from esolangs.languages.kiss.proof_formulas import execution_terms, workspace_terms
    from tests.support.witness_tables import mod3_narrow

    n = 16
    table = mod3_narrow(n)
    source = esolangs.generate("Kiss", table).source
    assert len(source) == 2202
    assert len(_unshared(table, n)) == 458_747
    k = execution_terms(n, source)["K"]
    w = workspace_terms(n, source)["W"]
    assert k <= 28 * n + 9 < w
    for row, (answer, steps, bits) in zip(
        (0, 21_845, 43_690, 65_535),
        _shared_runs(source, n, (0, 21_845, 43_690, 65_535)),
        strict=True,
    ):
        assert answer == table[row]
        assert steps <= k
        assert bits <= w
