"""Tests for the Bitwise Cyclic Tag interpreter."""

import pytest

from esolangs.languages.bitwise_cyclic_tag.interpreter import _Machine, run
from esolangs.runtime.io import IO, ScriptedIO
from tests.interpreters.contract import (
    CycleContract,
    SnapshotContract,
    StateViewContract,
    machine_factory,
)
from tests.interpreters.runner import run_program
from tests.support.generator_support import measure_run
from tests.support.vm_support import assert_rejected_output_retry

#: The wiki's example: program ``00111`` on data ``101``, read off the
#: published table as the data-string before each command.  The system never
#: halts, so the trace is a prefix and the test steps exactly as far as it goes.
_WIKI_DATA = "101 01 1 11 110 10 101 1010 010 010 010 10"
_WIKI_TRACE = _WIKI_DATA.split()


class TestTheWikiExample:
    def test_the_published_trace_and_cycle_are_reproduced(self) -> None:
        """Every data-string and operand head, in the published order."""
        machine = _Machine("00111,101", ScriptedIO())
        heads = []
        for data in _WIKI_TRACE:
            assert machine.live == data, data
            heads.append(machine.head)
            machine.step()
        assert heads == [0, 1, 2, 4, 1, 2, 4, 1, 2, 4, 1, 2]


class TestTheOtherWikiExamples:
    def test_the_cyclic_tag_emulation_passes_the_starred_strings(self) -> None:
        """``011;10;101;`` translated, on ``1``: the data after each deletion."""
        machine = _Machine("10 11 11 0 11 10 0 11 10 11 0,1", ScriptedIO())
        starred = []
        for _ in range(23):
            read = machine.read
            machine.step()
            if machine.read != read:
                starred.append(machine.live)
        assert starred == ["011", "11", "1101", "101011", "0101110", "101110"]

    def test_the_arithmetic_trace_halts_after_ten_steps(self) -> None:
        """Program ``110100`` on ``10``: deletion sequence ``10110``, then halt."""
        machine = _Machine("110100,10", ScriptedIO())
        deleted = ""
        for _ in range(10):
            read = machine.read
            bit = machine.live[0]
            machine.step()
            deleted += bit if machine.read != read else ""
        assert machine.halted
        assert deleted == "10110"
        assert run_program(run, "110100,10") == "0"

    def test_the_collatz_program_walks_3_5_8_4_2_1(self) -> None:
        """Data at each 24-command cycle start, from the published table."""
        program = "10 11 10 10 10 11 0 11 10 10 0 11 10 10 11 10 10 11 10 10 0 0 0 0"
        machine = _Machine(program + ",100100100", ScriptedIO())
        starts = []
        for _ in range(29):
            starts.append(machine.live)
            for _ in range(24):
                machine.step()
        terms = [s.count("1") for s in starts if s == "100" * s.count("1")]
        assert terms == [3, 5, 8, 4, 2, 1, 2, 1]
        assert starts[1:4] == ["100010001", "001010001", "001100100100"]
        assert starts[14] == "010001010001010001010001"


class TestBitwiseCyclicTag:
    @pytest.mark.medium
    def test_the_answer_is_the_last_deletion(self, monkeypatch) -> None:
        from esolangs.languages.bitwise_cyclic_tag import interpreter
        from esolangs.languages.bitwise_cyclic_tag.tests.oracle_checks import (
            check_raw_bitwise_cyclic_tag,
        )
        from tests.support.prepared_support import check_image_reuse

        check_image_reuse(
            "Bitwise Cyclic Tag",
            "1 0 0, 1",
            interpreter,
            "_parse",
            monkeypatch,
            cases=(("", "0"),) * 3,
        )
        check_raw_bitwise_cyclic_tag()
        assert run_program(run, "0,1") == "1"
        assert run_program(run, "0,0") == "0"
        # Two deletions, and the second one is what is reported.
        assert run_program(run, "00,10") == "0"
        assert run_program(run, "00,01") == "1"

    def test_a_one_appends_its_operand_only_on_a_one(self) -> None:
        """``10`` after a ``1`` extends the data, so a third bit is deleted."""
        assert run_program(run, "1000,11") == "0"  # the appended 0 is last out
        assert run_program(run, "1000,01") == "1"  # no append, so 1 is last out

    def test_an_empty_data_string_halts_with_no_answer(self) -> None:
        """The wiki's first sentence, and nothing was ever deleted."""
        assert run_program(run, "0011,") == ""
        assert run_program(run, "0011") == ""

    def test_bad_programs_are_refused(self) -> None:
        with pytest.raises(ValueError, match="one ',' at most"):
            run_program(run, "0,1,1")
        with pytest.raises(ValueError, match="not a Bitwise Cyclic Tag bit"):
            run_program(run, "0012,1")

    def test_the_answer_prints_once_however_far_it_is_stepped(
        self, monkeypatch
    ) -> None:
        """The post-halt step prints it, and only the first one does."""
        io_obj = ScriptedIO()
        machine = _Machine("0,1", io_obj)
        while not machine.halted:
            machine.step()
        assert io_obj.getvalue() == ""  # nothing until the step past the halt
        machine.step()
        assert io_obj.getvalue() == "1"
        for _ in range(3):
            machine.step()
        assert io_obj.getvalue() == "1"
        assert_rejected_output_retry(
            "Bitwise Cyclic Tag",
            "0,1",
            "1",
            "1",
            prefix=1,
            monkeypatch=monkeypatch,
            unchanged_if_unwritten=True,
            following_writes=(),
        )

    def test_a_deleted_prefix_is_not_part_of_the_state(self) -> None:
        """Two runs that differ only in what they have already deleted agree."""
        early = _Machine("11,0", ScriptedIO())
        late = _Machine("011,10", ScriptedIO())
        late.step()  # delete the leading 1, leaving the same live data
        assert early.live == late.live == "0"
        assert early.snapshot()[2] == late.snapshot()[2]


class TestContract(SnapshotContract, CycleContract, StateViewContract):
    """The shared shapes, with this language's own programs."""

    machine = staticmethod(machine_factory(_Machine, IO))
    stepping_program = "00,11"
    halting_program = "0,1"
    looping_program = "110,1"
    state_views = ("ip", "memory", "head", "read", "answer", "live")
    viewing_program = "00,11"


def test_workspace_drops_deleted_storage_but_keeps_the_answer():
    machines = []
    for prefix in ("", "000"):
        machine = _Machine("0," + prefix + "101", ScriptedIO())
        for _ in range(len(prefix) + 1):
            machine.step()
        machines.append(machine)
    early, late = machines
    assert early.state != late.state
    assert early.workspace_snapshot() == late.workspace_snapshot()
    assert early.snapshot() == late.snapshot()
    different = _Machine("0,001", ScriptedIO())
    different.step()
    assert early.workspace_snapshot() != different.workspace_snapshot()


def test_repeating_append_delete_discards_consumed_bits():
    machine = _Machine("110,1", ScriptedIO())
    for _ in range(2000):
        machine.step()
    assert machine.read == 1000
    assert machine.live == "1"
    assert len(machine.data) == 1


def test_raw_resource_witnesses_use_the_owned_projection(monkeypatch):
    machine = _Machine("0,101", ScriptedIO())
    steps, written = measure_run(machine)
    assert (steps, written.bits) == (3, 32)  # live queue: 24; answer: 8
    monkeypatch.setattr(_Machine, "workspace_snapshot", lambda _self: ())
    with pytest.raises(TypeError, match="WorkspaceSnapshot"):
        measure_run(_Machine("0,101", ScriptedIO()))
