"""Unit tests for the Taglate interpreter."""

import importlib
import subprocess
import sys
from collections import deque
from pathlib import Path
from typing import ClassVar

import pytest

from esolangs import ExecutionLimits, ExecutionResult, Language
from esolangs import run as execute_program
from esolangs.exceptions import HaltError
from esolangs.languages.taglate.interpreter import run
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import run_until_halt_or_cycle
from tests.interpreters.contract import CycleContract, SnapshotContract
from tests.interpreters.runner import run_lines
from tests.support.raises import raises_message
from tests.support.vm_support import assert_rejected_output_retry

run_and_capture = run_lines(run)


def test_consecutive_rotations_compose() -> None:
    seed = "ABC"
    for count in (0, 1, 2, 3, 4, 17, 257):
        offset = count % len(seed)
        rotated = run_and_capture([seed, "e" * count + "iii"])
        assert rotated == seed[offset:] + seed[:offset], count


@pytest.mark.parametrize(
    ("seed", "commands", "stdin"),
    [
        ("ABC", "eeqeeiii", ""),
        (chr(3), "gy" + "e" * 31 + "jgzi", ""),
        ("", "h" + "e" * 17 + "i", "A"),
        ("", "ee", ""),
        ("A", "iee", ""),
        ("A", "e" * 17 + "gz", ""),
        ("\x00A", "gy" + "e" * 17, ""),
        ("ABC", "ffi", ""),
        ("ABC", "fffhiii", "A"),
        ("ABC", "f" * 17 + "i", ""),
        ("", "ff", ""),
    ],
)
def test_batched_run_matches_single_steps(seed, commands, stdin, monkeypatch) -> None:
    from esolangs.languages.taglate import interpreter as taglate
    from esolangs.runtime._drive import drive
    from esolangs.runtime._lifecycle import Completion

    original = taglate._Machine
    machines = []

    def create(code, port):
        machine = original(code, port)
        machines.append(machine)
        return machine

    monkeypatch.setattr(taglate, "_Machine", create)
    ports = [ScriptedIO(stdin), ScriptedIO(stdin)]
    reference = original([seed, commands], ports[0])
    errors = []
    for execute in (
        lambda: drive(reference, policy=Completion.HALTED),
        lambda: taglate.run([seed, commands], ports[1]),
    ):
        try:
            execute()
        except (HaltError, EOFError, ValueError) as error:
            errors.append((type(error), error.args))
        else:
            errors.append(None)
    assert errors[0] == errors[1]
    assert ports[0].getvalue() == ports[1].getvalue()
    assert reference.snapshot() == machines[0].snapshot()


@pytest.mark.parametrize("seed", ["", "A"])
@pytest.mark.parametrize("command", ["a", "b", "c", "d"])
def test_binary_underflow_retains_consumed_pops(seed, command) -> None:
    from esolangs.languages.taglate.interpreter import _Machine

    machine = _Machine([seed, command], ScriptedIO(""))
    with pytest.raises(HaltError, match="queue is empty"):
        machine.step()
    assert machine.queue == ()
    assert machine.ind == 0
    saved = machine.snapshot()
    with pytest.raises(HaltError, match="queue is empty"):
        machine.step()
    assert machine.snapshot() == saved


def test_repeated_programs_share_immutable_parser_state() -> None:
    from esolangs.languages.taglate.interpreter import _Machine

    code = ["ABC", "gyeigz"]
    first = _Machine(code, ScriptedIO(""))
    second = _Machine(code, ScriptedIO(""))
    with pytest.raises(TypeError):
        first.tokens[0] = "i"
    with pytest.raises(TypeError):
        first.match[0] = 0
    assert second.tokens == ("gy", "e", "i", "gz")
    assert second.match == {0: 3, 3: 0}
    third = _Machine(code, ScriptedIO(""))
    assert third.tokens is second.tokens
    assert third.match is second.match
    code[1] = "i"
    changed = _Machine(code, ScriptedIO(""))
    assert changed.tokens == ("i",)
    assert changed.match == {}


class TestTaglate:
    @pytest.mark.parametrize(
        ("seed", "commands", "expected"),
        [
            pytest.param("Hi", "ii", "Hi", id="output_hello"),
            pytest.param("12", "ai", "c", id="add"),
            pytest.param("12", "ei", "2", id="rotate"),
            pytest.param("11\x00", "gyigz", "11", id="loop_outputs_until_a_zero"),
            pytest.param("\x001", "gyigz", "", id="loop_skipped_when_front_zero"),
            pytest.param("1", "ji", "0", id="j_decrements_nonzero"),
            # Any other character after a ``g`` leaves the ``g`` alone.
            pytest.param("1", "gXi", "1", id="only_y_and_z_pair_with_a_g"),
            # Passing over a non-command moves on, rather than restarting.
            pytest.param("1", "ix", "1", id="a_skipped_character_advances_the_cursor"),
        ],
    )
    def test_output(self, seed: str, commands: str, expected: str) -> None:
        assert run_and_capture([seed, commands]) == expected

    def test_subtract_wraps(self) -> None:
        # ord('1') - ord('2') = -1, wrapping to 65535
        assert run_and_capture(["12", "bi"]) == chr(65535)

    def test_multiply_wraps(self) -> None:
        assert run_and_capture([chr(65535) + chr(2), "ci"]) == chr(65534)

    def test_an_empty_queue_counts_as_not_zero(self) -> None:
        """The page's Cat (empty seed, ``gyhigz``) copies its input to EOF."""
        io = ScriptedIO("ab")
        with pytest.raises(EOFError):
            run(["", "gyhigz"], io)
        assert io.getvalue() == "ab"
        # ``gz`` on an empty queue jumps back, so ``i`` pops it and halts.
        with pytest.raises(HaltError, match="queue is empty"):
            run_and_capture(["1", "gyigz"])

    def test_divide_by_zero_halts(self) -> None:
        """Division by zero is invalid, so the interpreter halts on it."""
        import pytest

        with pytest.raises(HaltError):
            run_and_capture(["1\x00", "di"])

    def test_j_zero_becomes_one(self) -> None:
        assert run_and_capture(["11", "bji"]) == chr(1)

    def test_empty_program(self) -> None:
        assert run_and_capture([]) == ""
        assert run_and_capture([""]) == ""

    def test_a_literal_line_is_printed_by_one_i_per_character(
        self, monkeypatch
    ) -> None:
        """``i`` advances one character of the line above it."""
        program = "Hello, World!\niiiiiiiiiiiii"
        assert execute_program("Taglate", program).unwrap().output == "Hello, World!"
        assert_rejected_output_retry(
            "Taglate",
            "AB\nii",
            "A",
            "AB",
            prefix=0,
            monkeypatch=monkeypatch,
            unchanged_if_unwritten=True,
            following_writes=("B",),
        )

    def test_google_translate_url(self) -> None:
        expected = "https://translate.google.com/?sl=en&tl=es&text=Hi&op=translate"
        assert run_and_capture(["Hi", "t" + "i" * len(expected)]) == expected

    def test_google_translate_url_encodes_unsafe_chars(self) -> None:
        expected = "https://translate.google.com/?sl=en&tl=es&text=a%20b&op=translate"
        assert run_and_capture(["a b", "t" + "i" * len(expected)]) == expected

    def test_the_command_lines_are_joined_without_a_separator(self) -> None:
        """``gy`` split across two lines is still one token."""
        assert run_and_capture(["11\x00", "g", "yigz"]) == "11"

    def test_unmatched_loop_markers_rejected(self) -> None:
        """An unmatched gy/gz is a malformed program."""
        with raises_message(ValueError, "unmatched 'gy' at position 0"):
            run_and_capture(["\x001", "gy"])

        with raises_message(ValueError, "unmatched 'gz' at position 0"):
            run_and_capture(["1", "gz"])

    def test_arithmetic_wraps_at_the_queue_ceiling(self) -> None:
        """Sums and products come back mod 65536, the top of the range."""
        assert run_and_capture([chr(65535) + chr(1), "ai"]) == "\x00"
        assert run_and_capture([chr(65535) + chr(65535), "ci"]) == "\x01"

    def test_a_loop_runs_until_its_head_reaches_zero(self) -> None:
        """``gz`` goes back while the front is nonzero, not while it is
        anything but one.
        """
        assert run_and_capture([chr(3), "gyjgzi"]) == "\x00"

    @pytest.mark.medium
    def test_empty_queue_pop_halts(self, tmp_path: Path) -> None:
        """Popping an empty queue in arithmetic is an invalid operation."""
        import pytest

        with pytest.raises(HaltError):
            run_and_capture(["", "a"])
        with pytest.raises(HaltError):
            run_and_capture(["", "i"])

        path = tmp_path / "queue"
        for source, status in ((b"a\ni\n", 0), (b"a\nii\n", 1)):
            path.write_bytes(source)
            for args in (["esolangs", "run", "Taglate"], [run.__module__]):
                result = subprocess.run(
                    [sys.executable, "-m", *args, str(path)],
                    input=b"",
                    capture_output=True,
                    check=False,
                    timeout=5,
                )
                assert result.returncode == status
                assert result.stdout == b"a"
                if status:
                    assert b"the queue is empty" in result.stderr
                else:
                    assert result.stderr == b""


class TestStepMachine:
    def test_step_tracks_queue_and_cursor(self) -> None:
        from esolangs.languages.taglate.interpreter import _Machine

        machine = _Machine(["abc", "i"], ScriptedIO())
        assert (machine.ind, list(machine.queue)) == (0, [97, 98, 99])
        machine.step()  # i pops the front and prints it
        assert machine.io.getvalue() == "a"
        assert machine.halted
        machine.step()  # stepping a halted machine is a no-op
        assert machine.ind == 1


def _machine(code: object) -> object:
    from esolangs.languages.taglate.interpreter import _Machine

    return _Machine(code, ScriptedIO())


class TestContract(SnapshotContract, CycleContract):
    """The shared shapes, with this language's own programs."""

    machine = staticmethod(_machine)
    stepping_program: ClassVar[list[str]] = ["abc", "i"]
    halting_program: ClassVar[list[str]] = ["abc", "i"]
    looping_program: ClassVar[list[str]] = ["1", "gy", "gz"]


class TestTheTwoQueueLanguagesDifferOnPurpose:
    """Both silently accepted nonsense; only one of them meant to."""

    @pytest.mark.medium
    def test_taglate_still_skips_a_non_command(self) -> None:
        """Deliberately unchanged, and the docstring now says why."""
        assert (
            execute_program(
                "Taglate",
                "1\nix",
                stdin="",
                limits=ExecutionLimits(execution_timeout=5),
            )
            .unwrap()
            .output
            == "1"
        )
        assert (
            execute_program(
                "Taglate",
                "1\ngi",
                stdin="",
                limits=ExecutionLimits(execution_timeout=5),
            )
            .unwrap()
            .output
            == "1"
        )

    def test_taglate_says_it_skips(self) -> None:
        """A surprising choice is only defensible while it is documented."""
        module = importlib.import_module("esolangs.languages.taglate.interpreter")
        doc = module.__doc__ or ""
        assert "is **skipped**" in doc
        assert "word-command queue language" in doc


def test_a_trailing_g_is_skipped() -> None:
    from .oracle_checks import check_raw_taglate

    check_raw_taglate()
    assert run_and_capture(["A", "ig"]) == "A"


def test_the_seed_keeps_characters_above_the_queue_ceiling_modulo_65536() -> None:
    assert run_and_capture(["\U00010000\U00010001", "ii"]) == "\x00\x01"


@pytest.mark.medium
def test_a_halting_division_leaves_the_rest_of_the_queue() -> None:
    from esolangs.languages.taglate.interpreter import _Machine

    machine = _Machine(["1\x00A", "d"], ScriptedIO(""))
    with pytest.raises(HaltError, match="zero"):
        machine.step()
    assert machine.queue == (ord("A"),)

    api = Language("Taglate")
    plan = api.prepare("ZA\0BC\nidi")
    limits = ExecutionLimits(max_steps=3)
    expected = ExecutionResult("Z", 0, 0, 0, steps=1)
    for isolated in (False, True):
        outcome = plan.run(limits=limits, isolated=isolated)
        assert type(outcome.error) is HaltError
        assert outcome.observation == expected

    debug = plan.make_debugger()
    with pytest.raises(HaltError, match="queued 0") as initial:
        debug.run(limits=limits)
    assert initial.value.observation == expected
    assert debug.memory == [ord("B"), ord("C")]
    saved = debug.snapshot()
    for invoke in (
        debug.step,
        lambda: debug.run(limits=limits),
        lambda: run_until_halt_or_cycle(debug, limit=3),
    ):
        with pytest.raises(HaltError, match="queued 0") as retry:
            invoke()
        assert retry.value is not initial.value
        assert retry.value.args == initial.value.args
        assert retry.value.observation == initial.value.observation == expected
        assert debug.ip == 1
        assert debug.snapshot() == saved

    healthy = "ZA\x02BC\nidi"
    finished = api.run(healthy, limits=limits).unwrap()
    assert (finished.output, finished.steps) == ("ZB", 3)
    assert api.run(healthy, limits=limits, isolated=True).unwrap() == finished


def test_output_drain_does_not_slice_the_queue() -> None:
    from esolangs.languages.taglate import interpreter

    class Seed(tuple):
        def __getitem__(self, index):
            assert not isinstance(index, slice), "output sliced the unread queue"
            return super().__getitem__(index)

    text = "AB" * 1000
    image = interpreter._prepare_source([text, "i" * len(text)])
    io = ScriptedIO()
    interpreter._execute(image._replace(queue=Seed(image.queue)), io)
    assert io.getvalue() == text


def test_a_long_run_drops_the_popped_front() -> None:
    """Rotating five times round a 600-cell queue keeps its order and size."""
    from esolangs.languages.taglate.interpreter import _Machine

    expected = deque(range(600))
    for token in "eeej" * 751:
        value = expected.popleft()
        expected.append(value if token == "e" else value - 1 if value else 1)
    for bulk in (False, True):
        machine = _Machine(["".join(map(chr, range(600))), "eeej" * 751], ScriptedIO())
        while not machine.halted:
            if not (bulk and machine.bulk()):
                machine.step()
        assert machine.queue == tuple(expected)
        assert len(machine._cells) < 2000


def test_a_non_command_is_data_in_the_seed_and_skipped_in_the_commands() -> None:
    """Page: the first line "can contain anything except newlines", the queue's
    start; the next lines hold commands.  So ``§`` is a value in line 1 and is
    skipped, taking no step, in a command line."""
    limits = ExecutionLimits(max_steps=100)

    def observed(source: str) -> tuple[str, int | None]:
        result = execute_program("Taglate", source, limits=limits).unwrap()
        return result.output, result.steps

    assert observed("AB\nii") == ("AB", 2)
    assert observed("A\u00a7B\nii") == ("A\u00a7", 2)  # a queue value
    assert observed("AB\ni\u00a7i") == ("AB", 2)  # skipped, no step
