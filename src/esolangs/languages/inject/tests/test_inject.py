"""Unit tests for the Inject interpreter."""

import re
from functools import partial
from itertools import product
from pathlib import Path
from typing import Any, ClassVar

import pytest

from esolangs import ExecutionLimits, ExecutionResult, Language
from esolangs.exceptions import HaltError
from esolangs.languages.inject.interpreter import _Machine, prepare_machine, run
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import run_until_halt_or_cycle
from tests.interpreters.contract import (
    CycleContract,
    SnapshotContract,
    StateViewContract,
)
from tests.interpreters.oracle_support import check_terminal
from tests.interpreters.runner import run_program
from tests.support.cli_support import run_cli
from tests.support.raises import raises_message

HELLO_WORLD = """send data
skip
data;
Hello, world!
data;"""

WIKI_TRUTH_MACHINE = """readto data
loop;
send data
skipq data 0
loop;
skip
data;
data;
0;
0
0;"""

# A corrected truth machine: the wiki's own is inverted (see the
# interpreter's module docstring).  Halts on "0" after printing it, loops
# forever on "1".  Defined here rather than imported from ``tests.support.samples``
# because that module pulls in the registry, which the mutation bundle does
# not inline -- a module-level import of it fails collection there before
# any mutant runs.  ``tests.support.samples`` imports this name instead.
INJECT_TRUTH_MACHINE = """readto data
skipq data 0
loop;
send data
skip
loop;
send data
skip
data;
data;
0;
0
0;"""

CAT = """loop;
readto data
send data
skipif data
loop;
data;
data;"""


_run = partial(run_program, run, suppress_eof=False)


def _machine(program: Any) -> _Machine:
    return _Machine(program, ScriptedIO("0\n"))


def _check_interrupted_send(monkeypatch) -> None:
    from esolangs import ExecutionLimits, Language

    program = HELLO_WORLD.replace("Hello, world!", "Hello\nworld!")
    api = Language("Inject")
    limits = ExecutionLimits(max_steps=32)
    expected = api.run(program, limits=limits).unwrap()
    assert expected.output == "Hello\nworld!"
    write = ScriptedIO._write
    attempts = []
    error = HaltError("second line interrupted")

    def interrupt(port, value):
        attempts.append(value)
        if len(attempts) == 2:
            write(port, value[:1])
            raise error
        write(port, value)

    monkeypatch.setattr(ScriptedIO, "_write", interrupt)
    debugger = api.make_debugger(program)
    boundary = debugger.snapshot()
    with pytest.raises(HaltError, match="second line interrupted") as caught:
        debugger.step()
    assert caught.value is error
    assert debugger.snapshot() == (*boundary, (1, 1))
    assert error.partial_output == "Hello\n"
    assert error.observation == debugger.observation
    assert debugger.observation.steps == 0
    assert debugger.run(limits=limits) == "halted"
    assert debugger.observation == expected
    assert attempts == ["Hello", "\nworld!", "world!"]


class TestWikiExamples:
    def test_hello_world(self, monkeypatch) -> None:
        """The block is sent, then skipped over rather than executed."""
        assert _run(HELLO_WORLD) == "Hello, world!"
        source = HELLO_WORLD.splitlines()
        factory = prepare_machine(source, {})
        source.clear()
        first_io, second_io = ScriptedIO(), ScriptedIO()
        first, second = factory(first_io), factory(second_io)
        untouched = second.snapshot()
        while not first.halted:
            first.step()
        assert first_io.getvalue() == "Hello, world!"
        assert second.snapshot() == untouched
        assert second_io.getvalue() == ""
        _check_interrupted_send(monkeypatch)

    def test_cat_preserves_line_content_and_order(self) -> None:
        from .oracle_checks import _check

        for first in ["", "a b", "loop;", "λ", "\tword", "ab"]:
            for last in ["", "0", "skip", "  ", "cd"]:
                data = f"{first}\n\n{last}\n"
                _check(_Machine, CAT, data)
                # Newlines separate the lines sent: the last one's is not sent.
                assert _run(CAT, data) == data[:-1]
                state = (
                    tuple(CAT.splitlines()),
                    {"loop": (0, 4), "data": (5, 6)},
                    7,
                    False,
                    4,
                )
                check_terminal(
                    _Machine,
                    CAT,
                    data,
                    lambda m: (*m._state, m._input_reads),
                    (state, True, data[:-1], len(data), len(data)),
                )

    def test_wiki_truth_machine_is_inverted(self) -> None:
        """The wiki's truth machine halts on 1 and loops on 0 -- backwards."""
        # On "1" it halts after a single print -- the 0 case's behaviour.
        assert _run(WIKI_TRUTH_MACHINE, "1\n") == "1"

        # On "0" it loops forever -- the 1 case's behaviour -- and the loop
        # revisits a state, so it is provable rather than merely slow.
        io = ScriptedIO("0\n")
        assert not run_until_halt_or_cycle(_Machine(WIKI_TRUTH_MACHINE, io))


class TestCorrectedTruthMachine:
    def test_one_prints_and_loops(self) -> None:
        """The 1 branch loops, and revisits a state so the loop is proven."""
        io = ScriptedIO("1\n")
        assert not run_until_halt_or_cycle(_Machine(INJECT_TRUTH_MACHINE, io))
        assert io.getvalue() == "1"


class TestCommands:
    @pytest.mark.medium
    def test_inject_substitutes_by_regex(self, tmp_path: Path) -> None:
        """``inject`` rewrites a block through a regular expression."""
        program = "\n".join(
            [
                "inject data=l+/L",
                "send data",
                "skip",
                "data;",
                "hello",
                "data;",
            ]
        )
        assert _run(program) == "heLo"
        assert _run("data;\nx\ry\ndata;\nsend data") == "x\ny"
        assert _run("data;\nx\x0cy\ndata;\nsend data") == "x\x0cy"

        language = Language("Inject")
        path = tmp_path / "source"
        limits = ExecutionLimits(max_steps=12)
        for terminator, replacement in (("\n", "  \t"), ("\r\n", " L/z \t")):
            source = f"  inject  data=o/{replacement}{terminator}"
            source += "send data \t\nskip \t\ndata;\nhello\ndata;\n"
            path.write_bytes(source.encode())
            expected = f"hell{replacement}"
            assert language.run(path).unwrap().output == expected
            bounded = language.run(path, limits=limits).unwrap()
            assert bounded.output == expected
            assert language.run(path, limits=limits, isolated=True).unwrap() == bounded
            cli = run_cli("run", language.name, str(path))
            assert (cli.returncode, cli.stdout, cli.stderr) == (0, expected, "")

        for separator in ("\n", "\r\n"):
            source = separator.join(
                ("data;", "x", "data;", "inject data=x$/y ", "send data", "")
            )
            path.write_bytes(source.encode())
            assert language.run(source).unwrap().output == "y "
            bounded = language.run(path, limits=limits).unwrap()
            assert bounded.output == "y "
            assert (
                language.prepare(path).run(limits=limits, isolated=True).unwrap()
                == bounded
            )
            cli = run_cli("run", language.name, str(path))
            assert (cli.returncode, cli.stdout, cli.stderr) == (0, "y ", "")

    def test_inject_backreference(self) -> None:
        """A group reference in the replacement is a real backreference."""
        program = "\n".join(
            [
                r"inject data=(a)(b)/\2\1",
                "send data",
                "skip",
                "data;",
                "ab",
                "data;",
            ]
        )
        assert _run(program) == "ba"

    @pytest.mark.medium
    def test_invalid_regex_is_a_halt_error(self) -> None:
        program = "\n".join(
            ["inject data=(/x", "send data", "skip", "data;", "a", "data;"]
        )
        with raises_message(HaltError, "invalid regex: ("):
            _run(program)
        program = "data;\nx\ndata;\nsend data\ninject data=(/x\n"
        api = Language("Inject")
        limits = ExecutionLimits(max_steps=12)
        for isolated in (False, True):
            with pytest.raises(HaltError, match="invalid regex") as caught:
                api.run(program, limits=limits, isolated=isolated).unwrap()
            cause = caught.value.__cause__
            assert isinstance(cause, re.error)
            assert (cause.pattern, cause.pos, cause.lineno, cause.colno) == (
                "(",
                0,
                1,
                1,
            )
            assert caught.value.__suppress_context__
            assert caught.value.observation == ExecutionResult("x", 0, 0, 0, steps=4)

    def test_readto_overwrites_the_block(self) -> None:
        from .oracle_checks import check_raw_inject

        check_raw_inject()
        program = "\n".join(
            ["readto data", "send data", "skip", "data;", "old", "data;"]
        )
        assert _run(program, "new\n") == "new"

    def test_a_rewrite_does_not_move_its_own_opening_delimiter(self) -> None:
        """Only positions strictly *after* the rewritten block's start move."""
        program = "\n".join(["d;", "d;", "readto d", "send d", "e;", "x", "e;"])
        assert _run(program, "A\nB\n") == "A"

    def test_skipif_does_not_fire_on_an_empty_block(self) -> None:
        """A false guard falls through to the next line instead of jumping."""
        program = "\n".join(
            [
                "empty;",
                "empty;",
                "skipif empty",
                "seen;",
                "send mark",
                "seen;",
                "skip",
                "mark;",
                "here",
                "mark;",
            ]
        )
        assert _run(program) == "here"

    def test_clause_two_returns_to_the_innermost_block(self) -> None:
        """With two blocks enclosing the pointer, the inner one wins."""
        program = "\n".join(
            [
                "outer;",
                "send a",
                "inner;",
                "send b",
                "skipif empty",
                "skip",
                "inner;",
                "outer;",
                "a;",
                "A",
                "a;",
                "b;",
                "B",
                "b;",
                "empty;",
                "empty;",
            ]
        )
        # The pointer sits in both blocks; ``skip`` returns to ``inner``,
        # which re-runs "send b" only -- never "send a" a second time.
        machine = _Machine(program, ScriptedIO(""))
        for _ in range(24):
            if machine.halted:
                break
            machine.step()
        assert machine.io.getvalue().startswith("A\nB\nB"), machine.io.getvalue()

    def test_overlapping_blocks_pick_the_shorter_span(self) -> None:
        """``_innermost`` ranks by span width, not by declaration order."""
        program = "\n".join(
            [
                "wide;",
                "narrow;",
                "send mark",
                "skip",
                "narrow;",
                "send mark",
                "wide;",
                "mark;",
                "M",
                "mark;",
            ]
        )
        # The ``skip`` is inside both; returning to ``narrow`` re-runs only
        # the first ``send``, so the output is a stream of M and never
        # reaches the second one.  Returning to ``wide`` would look the
        # same on output, so the landing line is what separates them: step
        # to the jump and read the pointer.
        machine = _Machine(program, ScriptedIO(""))
        while machine.lines[machine.ind].strip() != "skip":
            machine.step()
        machine.step()
        assert machine.ind == 1, "clause 2 targets the narrow block's label"

    def test_skip_clause_three_exits(self) -> None:
        """A bare ``skip`` outside every block ends the program."""
        program = "\n".join(["skip", "send data", "data;", "unreachable", "data;"])
        assert _run(program) == ""

    def test_a_non_command_line_is_data(self) -> None:
        """A line whose first word is not a command executes as a no-op."""
        assert _run("not a command\nsend d\nskip\nd;\nx\nd;") == "x"


class TestMalformed:
    def test_a_third_occurrence_of_a_label_is_rejected(self) -> None:
        with raises_message(ValueError, "label written more than twice: a"):
            _run("a;\na;\na;")

    def test_an_unclosed_block_is_rejected(self) -> None:
        with raises_message(ValueError, "unclosed label-block: a"):
            _run("a;\nsend a")

    def test_an_unknown_label_is_rejected(self) -> None:
        with raises_message(ValueError, "unknown label: nowhere"):
            _run("send nowhere")

    def test_inject_needs_a_regex(self) -> None:
        with raises_message(ValueError, "inject needs a label and a regex: data"):
            _run("inject data")


class TestSnapshot(SnapshotContract):
    machine = staticmethod(_machine)
    stepping_program: ClassVar[str] = INJECT_TRUTH_MACHINE


class TestStateView(StateViewContract):
    machine = staticmethod(_machine)
    # Inject's cursor is a *line* index and its memory is each labelled
    # block's line count, so the two are different shapes over one program.
    state_views: ClassVar[tuple[str, ...]] = ("ind", "memory")
    # HELLO_WORLD moves only the cursor; this one writes the store too.
    viewing_program: ClassVar[list[str]] = [
        "data;",
        "data;",
        "readto data",
        "send data",
    ]


class TestCycle(CycleContract):
    machine = staticmethod(_machine)
    halting_program: ClassVar[str] = HELLO_WORLD
    # The corrected truth machine's "1" branch: it re-enters the loop block
    # with the input already consumed, so the state repeats exactly.
    looping_program: ClassVar[str] = "\n".join(
        ["loop;", "send data", "skip", "loop;", "data;", "x", "data;"]
    )


@pytest.mark.medium
def test_a_malformed_replacement_is_a_halt(tmp_path: Path) -> None:
    """``\\2`` names a missing group; re's error becomes HaltError."""
    program = "inject data=a/\\2\nsend data\nskip\ndata;\na\ndata;"
    with pytest.raises(HaltError, match="invalid replacement"):
        run(program, ScriptedIO(""))

    language = Language("Inject")
    path = tmp_path / "program"
    path.write_text(program.replace("\\2", "\x1b[2J\\2"))
    outcome = language.run(path)
    assert isinstance(outcome.error, HaltError)
    assert str(outcome.error) == "invalid replacement: \x1b[2J\\2"
    failed = run_cli("run", language.name, str(path))
    assert (failed.returncode, failed.stdout, failed.stderr) == (
        1,
        "",
        r"invalid replacement: \x1b[2J\2" + "\n",
    )

    path.write_text(program.replace("\\2", "\x1b[2Jy"))
    passed = run_cli("run", language.name, str(path))
    output = language.run(path).unwrap().output
    assert (passed.returncode, passed.stdout, passed.stderr) == (0, output, "")
    assert output == "\x1b[2Jy"


@pytest.mark.medium
def test_a_rewrite_cannot_erase_a_nested_block_s_delimiters() -> None:
    """Anchors are fixed at parse; ``send in`` once printed ``data;``."""
    program = "readto data\nsend in\nskip\ndata;\nin;\nx\nin;\ndata;"
    with pytest.raises(HaltError, match="another block's delimiters"):
        run(program, ScriptedIO("q\n"))

    language = Language("Inject")
    program = "send p\n" + program + "\np;\npre\np;"
    plan = language.prepare(program)
    limits = ExecutionLimits(max_steps=12)
    for stdin, position, reads, eof in (("q\nw\n", 2, 1, 0), ("", 0, 0, 1)):
        expected = ExecutionResult("pre", position, reads, eof, steps=1)
        debug = plan.make_debugger(stdin=stdin)
        with pytest.raises(HaltError, match="another block's delimiters") as initial:
            debug.run(limits=limits)
        assert initial.value.observation == expected
        saved = debug.snapshot()
        for _ in range(2):
            with pytest.raises(HaltError, match="another block's delimiters") as retry:
                debug.step()
            assert retry.value is not initial.value
            assert retry.value.observation == debug.observation == expected
            assert debug.ip == 1
            assert debug.snapshot() == saved
        worker = plan.run(stdin=stdin, limits=limits, isolated=True)
        assert worker.status == "fault"
        assert worker.observation == expected

    valid = program.replace("send in", "send data").replace("in;\nx\nin;", "x")
    assert (
        language.run(valid, stdin="q\nw\n", limits=limits).unwrap().output == "pre\nq"
    )


def test_skip_as_the_last_line_exits() -> None:
    """No next line to be a label: the outermost ``skip`` ends the program."""
    assert _run("send d\nd;\nx\nd;\nskip") == "x"


def test_inject_needs_a_replacement_and_skip_forms_are_checked() -> None:
    with pytest.raises(ValueError, match="inject needs a replacement: d=x"):
        _run("d;\nd;\ninject d=x")
    with pytest.raises(ValueError, match="skip takes no argument"):
        _run("skip now")
    with pytest.raises(ValueError, match="skipq takes two labels"):
        _run("a;\na;\nskipq a")


def test_a_rewrite_cannot_move_the_pointer_before_the_program() -> None:
    """A ``readto`` at EOF inside its own block deletes lines around the pointer."""
    program = "a;\nreadto a\nx\ny\na;"
    with pytest.raises(HaltError, match="before the program"):
        run(program, ScriptedIO(""))


def test_rewrite_transition_keeps_old_lines_and_spans_immutable(monkeypatch) -> None:
    from esolangs.languages.inject.interpreter import _advance

    machine = _Machine(["readto data", "data;", "old", "data;"], ScriptedIO(""))
    before = machine._state
    moved, output = _advance(before, "new")
    assert before[0][2] == "old"
    assert moved[0][2] == "new"
    assert output == ()
    with pytest.raises(TypeError):
        moved[0][2] = "changed"
    with pytest.raises(TypeError):
        moved[1]["data"] = (0, 1)
    assert _advance(before, "new") == (moved, output)

    from esolangs.languages.inject import interpreter
    from tests.support.prepared_support import check_image_reuse

    check_image_reuse(
        "Inject",
        "readto data\nsend data\nskip\ndata;\nold\ndata;",
        interpreter,
        "_parse",
        monkeypatch,
        cases=(("A\n", "A"), ("Z\n", "Z"), ("Q\n", "Q")),
    )


def test_memory_is_each_block_s_interior_line_count() -> None:
    """The count is ``end - begin - 1``, so a block not at line 0 still reads 1."""
    assert _machine("\nd;\nx\nd;\ne;\ne;").memory == [1, 0]


def test_a_rewrite_landing_on_the_first_line_is_legal() -> None:
    """A pointer that moves to line 0 or 1 is inside the program."""
    assert _run("a;\nreadto a\na;", "") == ""
    assert _run("a;\nreadto a\nx\na;", "") == ""


def test_a_tail_pattern_substitutes_as_re_does() -> None:
    from esolangs.languages.inject.interpreter import _advance, _parse

    for pattern, line, replacement in product(
        ("..$", ".{2}$", ".{02}$", ".{0}$", ".{9}$"),
        ("abcde", "ab", "a", "", "abc\n"),
        ("", "x", r"<\g<0>>"),
    ):
        image = _parse([f"inject t={pattern}/{replacement}", "t;", line, "t;"])
        (lines, *_), _ = _advance((image.lines, image.spans, 0, False))
        expected = re.sub(pattern, replacement, line)
        assert lines[2] == expected, (pattern, line, replacement)
