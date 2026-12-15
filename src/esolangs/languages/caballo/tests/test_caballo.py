"""Tests for the Caballo interpreter."""

import pytest

from esolangs import ExecutionLimits, ExecutionResult, Language
from esolangs.exceptions import HaltError
from esolangs.languages.caballo import interpreter
from esolangs.languages.caballo.interpreter import _Machine, prepare_machine, run
from esolangs.runtime.io import IO, ScriptedIO
from esolangs.runtime.randomness import Seeded
from esolangs.vm import run_until_halt_or_all_branches_cycle
from tests.interpreters.contract import CycleContract, EmptyProgramContract
from tests.support.factories import reject_rng_options, rng_factory

#: The wiki's pairing function, as printed and with its last ``p`` dropped.
PAIRING = "q2[d2ii2](1+di-)pi q3[d32[d2ii2](1+di-)3](1+di-)pp"
PAIRING_REPAIRED = PAIRING[:-1]


def _run(code: str, stdin: str = "", seed: int | None = None) -> str:
    io = ScriptedIO(stdin)
    run(code, io, None if seed is None else Seeded(seed))
    return io.getvalue()


def _machine(code: str) -> _Machine:
    return _Machine(code, ScriptedIO(""))


@pytest.mark.parametrize(("stdin", "out"), [("0", "[]"), ("5", "")])
def test_the_wiki_zero_test_keeps_only_a_zero_top(stdin: str, out: str) -> None:
    """On 0 the ``d`` fails; otherwise the two branches cancel."""
    assert _run("(1+di-)", stdin) == out


@pytest.mark.parametrize(("stdin", "out"), [("0", "[2]"), ("1", "[1,1]")])
def test_the_wiki_conditional_runs_one_branch(stdin: str, out: str) -> None:
    assert _run("(diqi+(1+di-)qii)", stdin) == out


def test_the_wiki_addition_adds_the_top_two() -> None:
    assert _run("[d2i2] (1+di-)p", "2 1") == "[3]"


def test_the_wiki_lookup_table_separates_entries_with_bars() -> None:
    assert _run("((1+di-)qi|d(1+di-)iqii)", "1") == "[2,1]"


def test_the_wiki_pairing_pops_its_result_with_pp() -> None:
    """``(x, y) -> (2x+1)·2**y`` needs one ``p``; the printed ``pp`` empties it."""
    assert _run(PAIRING, "1 2") == "[]"
    assert _run(PAIRING_REPAIRED, "1 2") == "[12]"


def test_the_wiki_register_machine_instructions() -> None:
    """The instruction number is on top; the second element is the register."""
    jump = "2(d2pqiiiii+(1+di-)2i)"
    assert _run(jump, "0 3") == "[5,2]"
    assert _run(jump, "0 0") == "[1]"
    assert _run("2i2", "0 3") == "[0,4]"


def test_decrement_drops_a_zero_top_above_other_elements() -> None:
    assert _run("d", "0 4") == ""


def test_bottom_zeros_vanish_and_swaps_reach_them() -> None:
    assert _run("q", "") == "[]"
    assert _run("3", "7") == "[0,0,7]"


@pytest.mark.medium
def test_equal_results_add_their_weights() -> None:
    from .oracle_checks import check_raw_caballo

    check_raw_caballo()
    machine = _machine("(1+1)")
    while not machine.halted:
        machine.step()
    assert machine.memory == [((), 2)]


def test_negative_weights_are_discarded_at_the_end() -> None:
    assert _run("-", "3") == ""


def test_zero_empties_the_mapping() -> None:
    assert _run("0i", "3") == ""


def test_the_output_is_drawn_by_weight(monkeypatch) -> None:
    # Weights 1 and 2: a seeded draw is reproducible, and both stacks occur.
    draws = {_run("(1+qi+qi)", "", seed) for seed in range(20)}
    assert draws == {"[]", "[1]"}
    assert _run("(1+qi+qi)", "", 3) == _run("(1+qi+qi)", "", 3)

    rng, before, options, factory = rng_factory(prepare_machine, "(1+qi+qi)")
    options.clear()
    assert rng._random.getstate() == before
    first_io, second_io = ScriptedIO("3"), ScriptedIO("5")
    first, second = factory(first_io), factory(second_io)
    assert first is not second
    assert first._rng is second._rng is rng
    assert rng._random.getstate() == before
    assert first_io.position() == second_io.position() == 1
    assert first.memory != second.memory
    initial = second.snapshot()
    while not first.halted:
        assert rng._random.getstate() == before
        first.step()
    assert rng._random.getstate() != before
    assert second.snapshot() == initial
    assert second_io.getvalue() == ""
    assert second.stack == ["seq"]
    reject_rng_options(prepare_machine, [], "text source", "")

    from esolangs.languages.caballo import interpreter
    from tests.support.prepared_support import check_random_plan_reuse

    check_random_plan_reuse("Caballo", "(1+qi+qi)", interpreter, "parse", monkeypatch)

    api = Language("Caballo")
    limits = ExecutionLimits(max_steps=10)
    source = "(1+qi+qi)"
    expected = api.run(source, seed=3, limits=limits).unwrap()
    assert (expected.output, expected.steps) == ("[]", 10)
    write = ScriptedIO.print_str
    attempts = []

    def reject_once(io, text):
        attempts.append(text)
        if len(attempts) == 1:
            raise HaltError("temporary output refusal")
        write(io, text)

    monkeypatch.setattr(ScriptedIO, "print_str", reject_once)
    debugger = api.make_debugger(source, seed=3)
    with pytest.raises(HaltError, match="temporary output refusal") as caught:
        debugger.run(limits=limits)
    assert (
        caught.value.observation
        == debugger.observation
        == ExecutionResult("", 0, 1, 0, steps=9)
    )
    assert not debugger.halted
    assert debugger.snapshot()[-1] == ((), 0)
    assert run_until_halt_or_all_branches_cycle(debugger, limit=2)
    assert attempts == ["[]"]
    assert debugger.run(limits=ExecutionLimits(max_steps=1)) == "halted"
    debugger.step()
    assert debugger.observation == expected
    # Seed 3's next draw selects [1], so two identical attempts prove replay.
    assert attempts == ["[]", "[]"]

    bare = IO()
    with monkeypatch.context() as port:
        port.setattr(bare, "input_all", lambda: "")
        port.setattr(bare, "print_str", lambda text: reject_once(bare, text))
        attempts.clear()
        machine = _Machine(source, bare, Seeded(3))
        for _ in range(9):
            machine.step()
        with pytest.raises(HaltError, match="temporary output refusal"):
            machine.step()
        assert machine.halted
        machine.step()
        assert attempts == ["[]"]


class _Fixed:
    """A draw source that always answers ``value``."""

    def __init__(self, value: int) -> None:
        self.value = value

    def randbelow(self, upper: int) -> int:
        assert self.value < upper
        return self.value


def test_a_ticket_equal_to_the_first_weight_picks_the_second_stack() -> None:
    """Weights 1 and 2 cover tickets 0 | 1, 2; ticket 1 belongs to ``[1]``."""
    outputs = []
    for ticket in range(3):
        io = ScriptedIO("")
        run("(1+qi+qi)", io, _Fixed(ticket))
        outputs.append(io.getvalue())
    assert outputs == ["[]", "[1]", "[1]"]


def test_the_branching_halt_flag_is_the_done_flag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With no input read, ``done`` is True while the progress count is 0."""
    machine = _machine("1")
    assert not machine.branching_halted(machine.snapshot())
    while not machine.halted:
        machine.step()
    assert machine.branching_halted(machine.snapshot())

    machine = _machine("")
    initial = machine.branching_snapshot()
    with monkeypatch.context() as blocked:
        blocked.setattr(
            interpreter,
            "_advance",
            lambda *_: pytest.fail("zero outcome budget must not advance"),
        )
        assert machine.branching_successors(initial, 0) is None
    successor = machine.branching_successors(initial, 1)
    assert machine.branching_snapshot() == initial
    assert machine.io.getvalue() == ""
    machine.step()
    final = machine.branching_snapshot()
    assert successor == (final,)
    assert machine.io.getvalue() == "[]"
    assert machine.branching_successors(final, 0) is None
    assert machine.branching_successors(final, 1) == (final,)


@pytest.mark.medium
def test_input_must_be_naturals_of_any_width() -> None:
    from tests.support.execution import assert_digit_cap_independent

    with pytest.raises(HaltError, match="not a natural number"):
        _run("1", "-1")

    assert_digit_cap_independent("Caballo", "1", "9" * 641, "[" + "9" * 641 + "]")
    assert_digit_cap_independent("Caballo", "i", "9" * 640, "[1" + "0" * 640 + "]")


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("(1+di", "'\\(' is never closed"),
        ("[d", "'\\[' is never closed"),
        ("1)", "has no opening bracket"),
        ("x", "'x' is not a Caballo command"),
    ],
)
def test_malformed_programs_are_refused(code: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _run(code)


class TestContract(EmptyProgramContract, CycleContract):
    """The shared shapes, with this language's own programs."""

    run = _run
    machine = _machine
    # The empty program is the identity: it prints the empty input stack.
    empty_output = "[]"
    halting_program = "p"
    # ``-`` alternates the mapping's sign, so ``[-]`` never empties it and
    # its sum flips between the input and nothing: the state repeats.
    looping_program = "[-]"


def test_deep_single_branch_sums() -> None:
    assert _run("(" * 2000 + "i" + ")" * 2000) == "[1]"
