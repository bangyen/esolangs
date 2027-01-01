"""Cyclic tag execution and source conventions."""

import pytest

from esolangs import run as run_program
from esolangs import vm
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.cyclic_tag.generator import _modular_blocks, cyclic_tag
from esolangs.languages.cyclic_tag.interpreter import (
    _execute,
    _Machine,
    run,
    steps_to_halt,
)
from esolangs.results import CompletionReport
from esolangs.runtime._lifecycle import Completion
from esolangs.runtime.io import ScriptedIO
from tests.support.raises import assert_rejected_with_hint
from tests.support.witness_tables import witnesses


def _answers(template: str, n: int, row: int) -> int:
    """Return 0 if the filled program halts, 1 if it repeats a state."""
    bits = [int(c) for c in f"{row:0{n}b}"]
    code = fill_runs(template, TEMPLATE_CHAR, (("0", "1"),) * n, bits)
    halted = vm.run_until_halt_or_cycle(vm.make_vm("Cyclic tag", code), limit=10**6)
    return 0 if halted else 1


def test_all_three_input_tables() -> None:
    for n in range(1, 4):
        for table in witnesses(n):
            template = cyclic_tag(table)
            # At most 3 * 2**m + 3n + 3: the rows' productions total one lap.
            # Constants use n + 2 or n + 3; an ignored input's rule is empty.
            m = len(essential_inputs(table, n))
            size = n + 3 if len(set(table)) == 1 else 3 * 2**m + 3 * n + 3
            assert len(template) <= size, table
            for row in range(1 << n):
                assert _answers(template, n, row) == int(table[row]), (table, row)


def test_a_planted_wrong_row_is_caught() -> None:
    """Positive control: a program for a table with one row flipped."""
    table = format(0x9A3C_51E7, "032b")
    for row in (0, 7, 31):
        flipped = table[:row] + "10"[int(table[row])] + table[row + 1 :]
        assert _answers(cyclic_tag(flipped), 5, row) != int(table[row])


@pytest.mark.parametrize("code", ["", "1", "1,,0", "x,1", "1,0;1"])
def test_invalid_source(code: str) -> None:
    with pytest.raises(ValueError, match="Cyclic tag"):
        run(code, ScriptedIO())


def test_empty_rule_and_queue() -> None:
    for code in (" , 1 ", "1;0,"):
        io = ScriptedIO()
        run(code, io)
        assert io.getvalue() == ""


@pytest.mark.medium
def test_queue_transition_and_cyclic_schedule() -> None:
    from esolangs.languages.cyclic_tag.tests.oracle_checks import check_raw_cyclic_tag

    check_raw_cyclic_tag()
    machine = _Machine("11;0,10", ScriptedIO())
    machine.step()
    assert machine.live == "011"
    assert machine.head == 1
    machine.step()
    assert machine.live == "11"
    assert machine.head == 0


def test_source_offsets_and_cycle_snapshot() -> None:
    machine = _Machine(" 1; 1,1", ScriptedIO())
    assert machine.ip == 1
    machine.step()
    assert machine.ip == 4
    before = machine.snapshot()
    machine.step()
    machine.step()
    assert machine.snapshot() == before
    assert not machine.halted


def test_the_wiki_evolution() -> None:
    """Productions (011, 10, 101) on data 1, as tabulated at oldid 156412."""
    machine = _Machine("011;10;101,1", ScriptedIO())
    trace = []
    for _ in range(7):
        trace.append(machine.live)
        machine.step()
    assert trace == ["1", "011", "11", "1101", "101011", "0101110", "101110"]


@pytest.mark.medium
def test_malformed_source_carries_a_repair_hint() -> None:
    assert_rejected_with_hint("Cyclic tag", "0,1;", "semicolons only before")


def test_native_completion_halts_silently(monkeypatch) -> None:
    io = ScriptedIO()
    report = _execute(",1", io)
    assert report.kind is Completion.HALTED
    assert report.cycle is None
    assert io.getvalue() == ""
    assert run(",1", ScriptedIO()) is None
    native = run_program("Cyclic tag", ";,10", stdin="unused").unwrap()
    isolated = run_program("Cyclic tag", ";,10", stdin="unused", isolated=True)
    assert native == isolated.unwrap()
    assert native.output == ""
    assert native.completion == CompletionReport(Completion.HALTED)
    from esolangs.languages.cyclic_tag import interpreter
    from tests.support.prepared_support import check_image_reuse

    check_image_reuse(
        "Cyclic tag",
        "0 ; , 1",
        interpreter,
        "_parse",
        monkeypatch,
        cases=(("", ""),) * 3,
    )


def test_one_bit_cycle_retains_only_its_live_queue() -> None:
    machine = _Machine("1,1", ScriptedIO())
    machine.step()
    boundary = machine.snapshot()
    for _ in range(1000):
        machine.step()
    assert machine.snapshot() == boundary
    assert len(machine.data) == 1


@pytest.mark.medium
def test_block_rows_answer_on_dense_and_sparse_tables() -> None:
    """Every row of random, sparse and dense-of-1s tables at n=5 and 6, and
    128 sampled rows at n=9 and 11, the blocks route forced too.

    These pick trimmed and empty payloads, the rows below the lag that meet
    blocks' productions, and fires' lanes.
    """
    from random import Random

    rng = Random(27)
    for n, count in ((5, 4), (6, 4), (9, 1), (11, 1)):
        for density in (0.5, 0.1, 0.9, 1 / 64):
            for _ in range(count):
                table = "".join("01"[rng.random() < density] for _ in range(1 << n))
                if len(set(table)) == 1:
                    continue
                used = essential_inputs(table, n)
                blocks = _modular_blocks(n, used, read_at(table, used, n))
                templates = [cyclic_tag(table)]
                templates += [] if blocks is None else [blocks.source]
                rows = range(1 << n) if n < 9 else rng.sample(range(1 << n), 128)
                for template in templates:
                    for row in rows:
                        assert _answers(template, n, row) == int(table[row]), (
                            table,
                            row,
                        )


def test_steps_to_halt_counts_every_step_of_every_row() -> None:
    """The count equals stepping on halting rows; ``None`` only on a repeat."""
    for n in range(1, 4):
        for table in witnesses(n):
            template = cyclic_tag(table)
            for row in range(1 << n):
                bits = [int(c) for c in f"{row:0{n}b}"]
                code = fill_runs(template, TEMPLATE_CHAR, (("0", "1"),) * n, bits)
                machine = vm.make_vm("Cyclic tag", code)
                if vm.run_until_halt_or_cycle(machine, limit=10**6):
                    machine, steps = vm.make_vm("Cyclic tag", code), 0
                    while not machine.halted:
                        machine.step()
                        steps += 1
                    assert steps_to_halt(code) == steps, (table, row)
                else:
                    assert steps_to_halt(code) is None, (table, row)
