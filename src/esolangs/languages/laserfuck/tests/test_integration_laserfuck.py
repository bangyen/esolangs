"""LaserFuck through the shared API, CLI and machinery."""

import inspect
from functools import partial
from pathlib import Path

import pytest

import esolangs
import esolangs.debugger as debugger_api
from esolangs import run
from esolangs.cli.help import help_text
from esolangs.results import Completion, CompletionReport
from esolangs.runtime._execution import interpreter_module
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import complete_vm, make_vm, run_until_halt_or_all_branches_cycle
from tests.support.cli_support import call_both, call_main
from tests.support.execution import run_observed
from tests.support.generator_support import evaluate_generated, overruns
from tests.support.prepared_support import check_random_plan_reuse
from tests.support.reference import REFERENCE
from tests.support.vm_support import (
    _run_all,
    assert_random_steps_reproduce,
    assert_starts_downward,
    assert_vm_finalization_is_shared,
)


def test_bound_execution_passes_the_seed(monkeypatch: pytest.MonkeyPatch) -> None:
    language = esolangs.Language("LaserFuck")
    assert [language.run("o+++.\n", seed=0).unwrap().output for _ in range(6)] == [
        "3"
    ] * 6
    check_random_plan_reuse(
        "LaserFuck",
        "o\n+\n+\n+\n.",
        interpreter_module("LaserFuck"),
        "_prepare_grid",
        monkeypatch,
    )


def test_seeded_run_accepts_an_opaque_runner(monkeypatch):
    module = interpreter_module("LaserFuck")
    original = module.run

    def opaque(*args, **kwargs):
        return original(*args, **kwargs)

    monkeypatch.setattr(module, "run", opaque)
    assert run("LaserFuck", "o+++.\n", seed=0).unwrap().output == "3"


def test_reproducible_vm_accepts_an_opaque_factory(monkeypatch):
    module = interpreter_module("LaserFuck")
    original = module._Machine

    def opaque(*args, **kwargs):
        return original(*args, **kwargs)

    monkeypatch.setattr(module, "_Machine", opaque)
    vm = esolangs.vm.make_vm("LaserFuck", "\u00ff   x\n    +\n    o")
    assert vm.ip == (2, 4, 0)
    vm.step()
    assert vm.ip == (1, 4, 0)
    assert vm.memory == [1]


@pytest.mark.medium
def test_isolation_preserves_integer_seeds_beyond_the_decimal_rendering_limit() -> None:
    seeds = [*range(8), 10**5000, -(10**5000)]  # strings are refused now
    direct = [
        run_observed("LaserFuck", "o+++.\n", seed=seed, timeout=5).output
        for seed in seeds
    ]
    isolated = [
        run(
            "LaserFuck",
            "o+++.\n",
            seed=seed,
            limits=esolangs.ExecutionLimits(execution_timeout=5),
            isolated=True,
        )
        .unwrap()
        .output
        for seed in seeds
    ]
    assert set(direct) == {"", "3"}
    assert isolated == direct


class TestLaserFuck:
    def test_ip_is_position_and_heading(self) -> None:
        # the adapter's generator is seeded so its first draw is 0 (up), so
        # the laser at (2,4) moves up
        vm = debugger_api.make_vm("LaserFuck", "\u00ff   x\n    +\n    o")
        assert vm.ip == (2, 4, 0)  # the laser's start position and heading
        vm.step()
        assert vm.ip == (1, 4, 0)  # moved up onto the '+'
        assert vm.memory == [1]
        vm.step()
        assert vm.ip == (0, 4, 0)  # moved up onto the 'x', died
        assert vm.halted
        assert vm.output == ""  # the tape is not dumped until the next step
        assert vm.stack == []
        vm.step()  # the post-halt step dumps it, as run's own last step does
        assert vm.output == "\x01"
        vm.step()  # and the dump happens once, not once per step past the halt
        assert vm.output == "\x01"

    def test_dump_output_matches_interpreter(self) -> None:
        from esolangs.languages.laserfuck.interpreter import run as lf_run
        from esolangs.registry import LANGUAGES
        from esolangs.runtime.randomness import Seeded

        program = "\u00ff   x\n    +\n    o"
        io_obj = ScriptedIO()
        # The VM builds its machine with ``Seeded(reproducible_seed)``, so
        # handing ``run`` the same source is what makes the two sides
        # comparable -- the heading is drawn, not passed, on both.
        lf_run(
            program.splitlines(),
            io_obj,
            rng=Seeded(LANGUAGES["LaserFuck"].runtime.reproducible_seed),
        )
        vm = debugger_api.make_vm("LaserFuck", program)
        _run_all(vm)
        vm.step()  # the dump, which run performs as its own last step
        assert vm.output == io_obj.getvalue()


@pytest.mark.parametrize("debugger", [False, True])
def test_a_failed_dump_does_not_repeat_its_output(
    monkeypatch, *, debugger: bool
) -> None:
    language = esolangs.Language("LaserFuck")
    source = "ÿ}o+>,+x"
    limits = esolangs.ExecutionLimits(max_steps=5)
    if debugger:
        debug = language.make_debugger(source, stdin="\U0010ffff", seed=0)
        vm = debug.vm
        drive = partial(debug.run, limits=limits)
    else:
        vm = language.make_vm(source, stdin="\U0010ffff", seed=0)
        drive = partial(complete_vm, vm, max_steps=5)
    saved = []
    for completed in (5, 0):
        with pytest.raises(esolangs.ProgramError, match=r"chr\(\) arg") as stopped:
            drive()
        assert vm.halted
        assert stopped.value.partial_output == vm.output == "\x01"
        assert stopped.value.observation == esolangs.ExecutionResult(
            "\x01", 1, 1, 0, steps=5 if debugger else completed
        )
        saved.append((vm.snapshot(), _capture_workspace(vm)))
    assert saved[0] == saved[1]
    snapshot, workspace = saved[0]
    assert snapshot[-1] == workspace.parts[-1] == (1,)
    _check_refused_write(monkeypatch, debugger=debugger)


def _check_refused_write(monkeypatch: pytest.MonkeyPatch, *, debugger: bool) -> None:
    language = esolangs.Language("LaserFuck")
    write = ScriptedIO._write
    for source, stdin, writes, failed, accepted in (
        (" }o,>,+x", "AA", (65, "\n", 66), 0, 1),
        (" }o,>,+x", "AA", (65, "\n", 66), 1, 1),
        (" }o,>,+x", "AA", (65, "\n", 66), 2, 0),
        ("ÿ}o+>,+x", "A", ("\x01", "B"), 0, 1),
    ):
        vm = language.make_vm(source, stdin=stdin, seed=0)
        debug = debugger_api.Debugger(vm)
        drive = (
            partial(debug.run, limits=esolangs.ExecutionLimits(max_steps=5))
            if debugger
            else partial(complete_vm, vm, max_steps=5)
        )
        attempts = []
        payload = str(writes[failed])

        def refuse(
            io, value, *, prefix=payload[:accepted], position=failed, log=attempts
        ):
            log.append(value)
            if len(log) == position + 1:
                write(io, prefix)
                raise esolangs.HaltError("temporary writer refusal")
            write(io, value)

        expected = "".join(map(str, writes))
        assert language.run(source, stdin=stdin, seed=0).unwrap().output == expected
        with monkeypatch.context() as port:
            port.setattr(ScriptedIO, "_write", refuse)
            with pytest.raises(
                esolangs.HaltError, match="temporary writer refusal"
            ) as fault:
                drive()
            partial_output = "".join(map(str, writes[:failed])) + payload[:accepted]
            assert vm.halted
            assert fault.value.partial_output == vm.output == partial_output
            assert fault.value.observation == esolangs.ExecutionResult(
                partial_output, len(stdin), len(stdin), 0, steps=5
            )
            pending = (failed, accepted) if accepted else (failed,)
            assert vm.snapshot()[-1] == _capture_workspace(vm).parts[-1] == pending
            drive()
            drive()
            assert vm.output == expected
            assert fault.value.partial_output == partial_output

        retry = (
            ((payload[accepted:] if accepted else writes[failed]),)
            if accepted < len(payload)
            else ()
        )
        assert tuple(attempts) == writes[: failed + 1] + retry + writes[failed + 1 :]


def test_byte_dump_succeeds_at_the_character_boundary_and_step_cap() -> None:
    language = esolangs.Language("LaserFuck")
    debugger = language.make_debugger("ÿ}o+>,+x", stdin="\U0010fffe", seed=0)
    assert debugger.run(limits=esolangs.ExecutionLimits(max_steps=5)) == "halted"
    result = debugger.observation
    assert result == esolangs.ExecutionResult(
        "\x01\U0010ffff",
        1,
        1,
        0,
        steps=5,
        completion=CompletionReport(Completion.POST_HALT),
    )
    assert debugger.run(limits=esolangs.ExecutionLimits(max_steps=0)) == "halted"
    assert debugger.observation == result


@pytest.mark.parametrize("finalize", ["step", "complete_vm"])
def test_debuggers_share_a_finalized_empty_dump(finalize) -> None:
    assert_vm_finalization_is_shared("LaserFuck", "ox", 1, "", finalize, seed=0)


class TestASeedMakesARunRepeat:
    """LaserFuck's docstring named a remedy no public function offered."""

    PROGRAM = "o+++.\n"

    def test_a_seeded_run_repeats(self) -> None:
        """Six runs, one answer."""
        answers = {
            run_observed("LaserFuck", self.PROGRAM, stdin="", timeout=5, seed=0).output
            for _ in range(6)
        }
        assert len(answers) == 1

    def test_the_seed_selects_rather_than_fixes_one_outcome(self) -> None:
        """A seed that always gave the same answer would prove nothing."""
        by_seed = {
            seed: run_observed(
                "LaserFuck", self.PROGRAM, stdin="", timeout=5, seed=seed
            ).output
            for seed in range(8)
        }
        assert len(set(by_seed.values())) == 2
        assert by_seed[0] == "3"

    @pytest.mark.medium
    def test_no_seed_is_the_language_as_specified(self) -> None:
        """The default has to stay the system's randomness, not a fixed draw."""
        assert run(
            "LaserFuck",
            self.PROGRAM,
            stdin="",
            limits=esolangs.ExecutionLimits(execution_timeout=5),
        ).unwrap().output in {
            "",
            "3",
        }

    def test_a_seed_for_a_language_that_draws_nothing_is_refused(self) -> None:
        """Ignoring it would be right by accident and hide the likelier fault."""
        with pytest.raises(esolangs.ArgumentError, match="draws no random values"):
            run(
                REFERENCE,
                "+++.",
                stdin="",
                limits=esolangs.ExecutionLimits(execution_timeout=5),
                seed=1,
            ).unwrap()

    @pytest.mark.parametrize("seed", ["x", "\ud800", 1.5, True, object()])
    def test_a_seed_that_is_not_an_integer_is_an_argument_error(
        self, seed: object
    ) -> None:
        """``random.Random`` took ``"x"`` and ``1.5`` and ran; others leaked."""
        with pytest.raises(esolangs.ArgumentError, match="seed must be an integer"):
            run(
                "LaserFuck",
                self.PROGRAM,
                limits=esolangs.ExecutionLimits(execution_timeout=5),
                seed=seed,
            ).unwrap()

    def test_the_languages_that_draw_are_the_ones_named(self) -> None:
        """The message lists them and ``random`` marks them, so both must be right."""
        drawing = [
            name
            for name in esolangs.list_languages()
            if "rng" in inspect.signature(interpreter_module(name).run).parameters
        ]
        assert drawing
        with pytest.raises(esolangs.ArgumentError) as caught:
            run(
                REFERENCE,
                "+++.",
                stdin="",
                limits=esolangs.ExecutionLimits(execution_timeout=5),
                seed=1,
            ).unwrap()
        seed_help = " ".join(help_text("run").split("\n  --seed N", 1)[1].split())
        for name in drawing:
            assert name in str(caught.value)
            assert esolangs.describe(name).random, name
        # The help points at ``describe``'s fact rather than copying the list.
        assert "describe --json" in seed_help
        assert "`random`" in seed_help
        assert "languages that draw" in str(run.__doc__)

    def test_the_languages_that_terminate_are_the_ones_named(self) -> None:
        """``read-answer`` names every language whose answer is halting.

        Not ``run``: it takes any program, and the halt/diverge contract is a
        generated program's.
        """
        halting = [
            name
            for name in esolangs.list_languages()
            if esolangs.describe(name).answer_mode == "termination"
        ]
        assert halting
        text = " ".join(help_text("read-answer").split())
        for name in halting:
            assert name in text, f"read-answer --help omits {name}"
        assert not any(name in help_text("run") for name in halting)

    @pytest.mark.medium
    def test_the_cli_takes_one(
        self, capsys: pytest.CaptureFixture[str], tmp_path: Path
    ) -> None:
        """And repeats, which is the whole point of the flag."""
        path = tmp_path / "lf.txt"
        path.write_text(self.PROGRAM)
        args = [
            "run",
            "--execution-timeout",
            "5",
            "--seed",
            "0",
            "LaserFuck",
            str(path),
        ]
        assert call_both(args, capsys)[0] == call_both(args, capsys)[0] == "3"

    def test_the_cli_refuses_a_seed_that_is_not_a_number(
        self, capsys: pytest.CaptureFixture[str], tmp_path: Path
    ) -> None:
        """Named as a flag problem rather than a ValueError from further in."""
        path = tmp_path / "lf.txt"
        path.write_text(self.PROGRAM)
        with pytest.raises(SystemExit):
            call_main(
                [
                    "run",
                    "--execution-timeout",
                    "5",
                    "--seed",
                    "abc",
                    "LaserFuck",
                    str(path),
                ],
                capsys,
            )
        assert "--seed must be a whole number" in capsys.readouterr().err

    def test_the_help_mentions_it(self) -> None:
        """A flag nobody can find is a flag nobody has."""
        assert "--seed" in help_text("run")


def test_width_floor_matches_its_source_and_overrun_count() -> None:
    """Warnings follow actual rendered widths, including narrower constructions."""
    assert esolangs.describe("LaserFuck").width_effect == "layout"
    source = esolangs.generate("LaserFuck", "10010110", width=1)
    assert max(map(len, source.source.splitlines())) == 8
    assert overruns("LaserFuck", "10010110") == (2, 7)
    assert evaluate_generated("LaserFuck", "10010110", width=1) == "10010110"


def test_the_branching_detector_takes_a_vm() -> None:
    """The adapter's seeded ``rng`` must not narrow the search."""
    looping = make_vm("LaserFuck", " v \n}o{\n ^ ")
    assert run_until_halt_or_all_branches_cycle(looping) is False
    assert run_until_halt_or_all_branches_cycle(make_vm("LaserFuck", "}o{")) is True


@pytest.mark.medium
def test_run_still_takes_one_because_it_takes_any_program() -> None:
    """The distinction: ``run`` executes what a caller wrote."""
    assert {
        run(
            "LaserFuck",
            "o+++.\n",
            stdin="",
            limits=esolangs.ExecutionLimits(execution_timeout=5),
            seed=0,
        )
        .unwrap()
        .output
        for _ in range(4)
    } == {
        run(
            "LaserFuck",
            "o+++.\n",
            stdin="",
            limits=esolangs.ExecutionLimits(execution_timeout=5),
            seed=0,
        )
        .unwrap()
        .output
    }


def test_stepping_through_the_random_instruction_is_reproducible() -> None:
    """Its random instruction steps the same way twice under one seed."""
    assert_random_steps_reproduce("LaserFuck", "*\no")


def test_the_first_move_is_down_the_rows() -> None:
    """It begins vertically, so ``VM.ip``'s first component moves first."""
    assert_starts_downward("LaserFuck")
