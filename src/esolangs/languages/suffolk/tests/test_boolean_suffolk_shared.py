"""Native NOR circuits and repeated cofactors."""

import random

import pytest

from esolangs import generate, run
from esolangs.generation.lookup import constant_output
from esolangs.languages.suffolk import generator as boolean
from esolangs.languages.suffolk._quarters import TOP, move_cost
from esolangs.languages.suffolk.interpreter import _Machine
from esolangs.languages.suffolk.tests.lookup_support import _suffolk_lookup
from esolangs.runtime.io import ScriptedIO


def test_nor_cancels_the_targets_old_value(subtests: pytest.Subtests) -> None:
    for left, right in [(0, 0), (0, 1), (1, 0), (1, 1)]:
        for target in [0, 1, 48]:
            with subtests.test(left=left, right=right, target=target):
                code = boolean._nor(2, 0, 1)
                machine = _Machine(code, ScriptedIO(""))
                machine.state = (0, 0, 0, (left, right, target))
                for _ in code:
                    machine.step()
                assert machine.tape[2] == int(not (left or right))


def _execute(table, program, rows):
    n = len(table).bit_length() - 1
    for row in rows:
        machine = _Machine(program, ScriptedIO(f"{row:0{n}b}"))
        while not machine.halted:
            machine.step()
        assert machine.io.getvalue() == table[row]
        assert machine.io.progress() == n


def _witness_rows(n):
    """Rows 0, all-ones, single-bit and low-run rows plus complements, 32 seeded."""
    top = (1 << n) - 1
    rows = {0, top}
    for k in range(n):
        rows |= {1 << k, top ^ (1 << k), (1 << k) - 1, top ^ ((1 << k) - 1)}
    return sorted(rows | set(random.Random(n).sample(range(1 << n), 32)))


@pytest.mark.medium
@pytest.mark.parametrize("n", [9, 10])
def test_changed_scaling_controls_execute_witness_rows(n, monkeypatch) -> None:
    # The table is parity of all but the last input; these are its rivals.
    monkeypatch.setattr(boolean, "counted_lookup", lambda _: None)
    monkeypatch.setattr(boolean, "signed_lookups", lambda _: [])
    monkeypatch.setattr(boolean, "chained_lookups", lambda *_: [])
    monkeypatch.setattr(boolean, "walk", lambda *_: None)
    table = "".join(str((i * 73 + i.bit_count()) & 1) for i in range(1 << n))
    sweep, shared = _suffolk_lookup(table), boolean.shared_dag(table, n)
    assert shared is not None
    used, reduced = boolean._project(table, n)
    quarter = boolean.quarter_sweep(reduced, n, used)
    assert boolean.suffolk(table) == min(sweep, quarter, shared, key=len)
    for program in (sweep, quarter, shared):
        _execute(table, program, _witness_rows(n))


@pytest.mark.medium
@pytest.mark.parametrize("start", range(0, 256, 32))
def test_shared_parity_executes_both_ignored_input_fills(start) -> None:
    core = "".join(str(row.bit_count() & 1) for row in range(256))
    table = core * 256
    program = boolean.shared_dag(table, 16)
    assert program is not None
    assert len(program) == 3072
    # The sweep over the eight essential inputs is shorter and ships.
    assert len(boolean.suffolk(table)) < len(program)
    rows = [fill << 8 | row for fill in (0, 255) for row in range(start, start + 32)]
    _execute(table, program, rows)


def test_workspace_refusal_preserves_lookup(monkeypatch) -> None:
    monkeypatch.setattr(boolean, "counted_lookup", lambda _: None)
    monkeypatch.setattr(boolean, "signed_lookups", lambda _: [])
    monkeypatch.setattr(boolean, "chained_lookups", lambda *_: [])
    monkeypatch.setattr(boolean, "walk", lambda *_: None)
    table = "".join(str(row.bit_count() & 1) for row in range(256))
    assert boolean.shared_dag(table, 8) is None
    quarter = boolean.quarter_sweep(table, 8, list(range(8)))
    assert boolean.suffolk(table) == min(_suffolk_lookup(table), quarter, key=len)


@pytest.mark.parametrize("table", ["00", "11"])
def test_constants_keep_the_stream_drain(table, monkeypatch) -> None:
    assert boolean.shared_dag(table, 1) is None
    assert boolean.suffolk(table) == _suffolk_lookup(table)
    assert boolean.constant_output is constant_output
    monkeypatch.setattr(boolean, "constant_output", lambda _: str(1 - int(table[0])))
    assert (
        run("Suffolk", generate("Suffolk", table), stdin="0").unwrap().output
        != table[0]
    )


def test_repeated_passes_overwrite_every_shared_value() -> None:
    table = "01101001" * 4
    program = boolean.shared_dag(table, 5)
    assert program is not None
    machine = _Machine(program, ScriptedIO("00000" + "11111" + "01001"))
    while not machine.halted:
        machine.step()
    assert machine.io.getvalue() == table[0] + table[31] + table[9]


@pytest.mark.medium
def test_dag_at_the_pointer_bit_boundary_stays_shared(monkeypatch) -> None:
    """10 essential inputs and 17 muxes sit exactly on the tape cap."""
    monkeypatch.setattr(boolean, "counted_lookup", lambda _: None)
    monkeypatch.setattr(boolean, "signed_lookups", lambda _: [])
    monkeypatch.setattr(boolean, "chained_lookups", lambda *_: [])
    monkeypatch.setattr(boolean, "walk", lambda *_: None)
    table = "".join(
        str(int((row >> 2).bit_count() % 2 == 1 and row & 3 == 3))
        for row in range(1 << 10)
    )
    program = boolean.suffolk(table)
    assert len(program) == 3731
    _execute(table, program, _witness_rows(10)[:8])


def test_level_paths_stay_under_their_price() -> None:
    """The cheapest path over k rows costs at most (35k + 9) / 2, for every k.

    A path's future depends only on its levels' costs less the least of them.
    Finitely many such vectors occur, so relaxing the excess over 35k to a
    fixed point covers every row count.
    """
    levels = [range(level, TOP + 1, 4) for level in range(4)]
    targets = [[(x, y) for x in a for y in b] for a in levels for b in levels]
    excess = {(((0, 0), 0),): 0}
    edges: dict = {}
    changed = set(excess)
    while changed:
        pending, changed = changed, set()
        for vector in pending:
            if vector not in edges:
                edges[vector] = []
                for target in targets:
                    costs = [
                        min(c + move_cost(x - a, y - b) for (a, b), c in vector)
                        for x, y in target
                    ]
                    low = min(costs)
                    key = tuple(zip(target, (c - low for c in costs), strict=True))
                    edges[vector].append((key, 2 * low - 35))
            for key, gain in edges[vector]:
                value = excess[vector] + gain
                if value > excess.get(key, value - 1):
                    excess[key] = value
                    changed.add(key)
    assert max(excess.values()) == 9


def test_expensive_table_ships_the_shorter_route(monkeypatch) -> None:
    monkeypatch.setattr(boolean, "signed_lookups", lambda _: [])
    monkeypatch.setattr(boolean, "chained_lookups", lambda *_: [])
    monkeypatch.setattr(boolean, "walk", lambda *_: None)
    table = "".join(column * 16 for column in ("0011", "1001", "0101", "0101"))
    program = boolean.quarter_sweep(table, 8, list(range(8)))
    assert boolean.suffolk(table) == min(_suffolk_lookup(table), program, key=len)
    _execute(table, program, _witness_rows(8)[:6])


def test_quarter_sweep_answers_with_ignored_inputs() -> None:
    for ignored in [(), (0,), (1,), (8,), (2, 7)]:
        used = [i for i in range(9) if i not in ignored]
        inner = f"{random.Random(5).getrandbits(1 << len(used)):0{1 << len(used)}b}"
        program = boolean.quarter_sweep(inner, 9, used)
        for row in range(0, 512, 23):
            bits = f"{row:09b}"
            machine = _Machine(program, ScriptedIO(bits * 2))
            while not machine.halted:
                machine.step()
            answer = inner[int("".join(bits[i] for i in used), 2)]
            assert machine.io.getvalue() == answer * 2
