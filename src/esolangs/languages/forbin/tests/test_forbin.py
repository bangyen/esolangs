"""Forbin's I/O, its loops and functions, and the state it steps through."""

from dataclasses import replace

import pytest

from esolangs import Language
from esolangs.exceptions import HaltError
from esolangs.languages.forbin.interpreter import _Machine as Forbin
from esolangs.languages.forbin.interpreter import run
from esolangs.languages.forbin.interpreter._scope import _NeedByte
from esolangs.languages.forbin.interpreter._step import _advance
from esolangs.languages.forbin.tests.forbin_support import run_program
from esolangs.runtime.io import ScriptedIO
from esolangs.runtime.persistent import chunked
from esolangs.vm import run_until_halt_or_ancestor, run_until_halt_or_cycle
from tests.interpreters.oracle_support import check_terminal
from tests.support.event_io import EventIO


def walk_until_halt_or_ancestor(machine: object, limit: int = 64) -> bool:
    """Step ``machine`` until it halts or a call provably replays an ancestor."""
    # The overlap with the shared module's walk is the point, not an
    # oversight: see the docstring above.  Importing it instead would cut
    # this file from the mutation bundle whole, so the copy stays.
    keys: dict[int, object] = {}
    pushes, steps = 0, 0
    while pushes < limit:
        if machine.halted:
            return True
        if steps >= 20000:
            raise AssertionError("walk made no progress: neither halted nor pushed")
        depth_before = len(machine.frames)
        machine.step()
        steps += 1
        if len(machine.frames) <= depth_before:
            continue
        pushes += 1
        depth = len(machine.frames) - 1
        # A shallower frame at this index belongs to a call that has since
        # returned, so drop it rather than compare against a dead ancestor.
        keys = {d: k for d, k in keys.items() if d < depth}
        keys[depth] = machine.frame_entry_key(machine.frames[-1])
        if keys[depth] in [k for d, k in keys.items() if d < depth]:
            return False
    raise TimeoutError(
        f"undecided after {limit} pushed frames: neither halted nor repeated "
        "an ancestor's entry state"
    )


@pytest.mark.parametrize(
    ("program", "error", "match"),
    [
        ("loop { out 0,0,0,0,0,0,0,0; }", ValueError, "no main"),
        ("main { out 0,0,0,0,0,0,0; }", HaltError, "8 bit"),
        ("main { out 0,0,0,0,0,0,0,x; }", HaltError, "undeclared"),
    ],
)
def test_rejected(program: str, error: type[Exception], match: str) -> None:
    with pytest.raises(error, match=match):
        run_program(program)


def test_in_running_out_raises_eof() -> None:
    with pytest.raises(EOFError):
        run("main { a,b,c,d,e,f,g,h = (in 0); }", ScriptedIO(""))


class TestStepMachine:
    def test_main_with_parameters_defaults_to_zero(self) -> None:
        # main's own parameters are set to 0 (per the wiki), same as any
        # other function's unpassed arguments

        machine = Forbin("main a { out 0,0,0,0,0,0,0,a; }", ScriptedIO())
        while not machine.halted:
            machine.step()
        assert machine.io.getvalue() == "\x00"

    def test_snapshot_is_hashable(self) -> None:
        machine = Forbin("main { out 0,0,0,0,0,0,0,1; }", ScriptedIO())
        assert hash(machine.snapshot()) is not None
        machine.step()
        assert hash(machine.snapshot()) is not None


class TestForbinMutationSurvivors:
    """The step granularity a mutation survived, pinned by counting steps."""

    @staticmethod
    def _drive(code: str, stdin: str = "") -> tuple[int, str, int]:
        """Run ``code`` to a halt; return (steps, output, deepest frame stack)."""

        machine = Forbin(code, ScriptedIO(stdin))
        steps, deepest = 0, 0
        # The programs here settle in fifteen steps or fewer.  The cap is
        # headroom, not a timeout: a mutant that stops one halting should
        # fail this in microseconds, and at 20000 it burnt 5.7 seconds
        # apiece instead -- once per such mutant, over eleven hundred.
        while not machine.halted and steps < 200:
            machine.step()
            steps += 1
            deepest = max(deepest, len(machine.frames))
        assert machine.halted
        return steps, machine.io.getvalue(), deepest

    def test_a_statement_position_call_is_its_own_step(self) -> None:
        """A call pushes a frame rather than recursing inside one step."""
        code = "main {\n helper x { out 0,1,0,0,0,0,0,x; }\n helper 1;\n helper 0;\n}\n"
        steps, out, deepest = self._drive(code)
        assert out == "A@"
        assert steps == 7
        assert deepest == 2  # main, plus the frame each call pushes

    def test_an_iteration_loop_selects_the_wildcard_columns(self) -> None:
        """``*`` marks the columns to expand, and the test is ``==``."""
        code = (
            "main {\n any = 0;\n for i:(0, 0, 1) { for _:!i..i { any = 1; } }\n"
            " out 0,0,0,0,0,0,0,any;\n}\n"
        )
        steps, out, _ = self._drive(code)
        assert out == "\x01"
        assert steps == 11


class TestForbinAncestorHangDetection:
    """Infinite recursion, proven rather than waited out."""

    @staticmethod
    def _verdict(code: str, stdin: str = "") -> bool:
        return walk_until_halt_or_ancestor(Forbin(code, ScriptedIO(stdin)))

    def test_an_unconditional_self_call_is_a_proven_hang(self) -> None:
        """``f`` calls itself with nothing changed, so it never returns."""
        code = "main {\n f {\n  f 0;\n }\n f 0;\n}\n"
        assert self._verdict(code) is False
        api = Language("Forbin")
        prepared = api.prepare(code)
        fresh = api.make_debugger(code)
        assert run_until_halt_or_ancestor(fresh, limit=2) is False
        assert fresh.observation.steps == 2
        for create in (prepared.make_vm, prepared.make_debugger):
            resumed = create()
            resumed.step()
            assert resumed.ip == (1, 0)
            assert run_until_halt_or_ancestor(resumed, limit=1) is False
            assert resumed.ip == fresh.ip == (1, 1, 0)

    def test_mutual_recursion_is_a_proven_hang(self) -> None:
        """The ancestor need not be the same function, only the same state."""
        assert self._verdict("a { b 0; }\nb { a 0; }\nmain { a 0; }\n") is False

    def test_a_flipping_argument_still_repeats(self) -> None:
        """``f !x`` alternates, so the second lap re-enters the first's state."""
        assert self._verdict("main {\n f x {\n  f !x;\n }\n f 0;\n}\n") is False

    def test_a_terminating_program_is_not_flagged(self) -> None:
        """The ordinary programs the suite already runs must stay unflagged."""
        assert self._verdict("main {\n h x { out 0,1,0,0,0,0,0,x; }\n h 1;\n h 0;\n}\n")
        assert self._verdict(
            "main {\n g x {\n  for _:!x..x { return 0; }\n  g 1;\n }\n g 0;\n}\n"
        )

    def test_the_same_helper_called_twice_is_not_recursion(self) -> None:
        """Two sequential calls share a key but neither is the other's ancestor."""
        code = "main {\n h x { out 0,1,0,0,0,0,0,x; }\n h 1;\n h 1;\n}\n"
        assert self._verdict(code)
        resumed = Language("Forbin").make_debugger(code)
        resumed.step()
        assert run_until_halt_or_ancestor(resumed, limit=2)
        assert resumed.output == "AA"

    def test_recursion_waiting_on_input_is_not_a_hang(self) -> None:
        """The input cursor is in the key, and that is what keeps it sound."""
        code = (
            "f {\n a,b,c,d,e,g,h,i = (in 0);\n for _:!i..i { return 0; }\n f 0;\n}\n"
            "main { f 0; }\n"
        )
        assert self._verdict(code, "@\nA") is True
        live = Language("Forbin").make_debugger(code, stdin="@\nA")
        for _ in range(4):
            live.step()
        assert live.observation.input_position == 1
        assert run_until_halt_or_ancestor(live, limit=3) is True
        assert live.observation.input_position == 3

    def test_an_undecided_walk_raises_rather_than_claiming_a_halt(self) -> None:
        """Exhausting the bound is not a verdict, and must not read as one."""

        class _NeverRepeats(Forbin):
            """Stands in for any mutant whose key stops repeating."""

            counter = 0

            def frame_entry_key(self, _frame: object) -> tuple[object, ...]:
                _NeverRepeats.counter += 1
                return ("unique", _NeverRepeats.counter)

        machine = _NeverRepeats("main {\n f {\n  f 0;\n }\n f 0;\n}\n", ScriptedIO(""))
        with pytest.raises(TimeoutError, match="undecided"):
            walk_until_halt_or_ancestor(machine)


class TestSnapshotWithoutTheCycleDetector:
    """What the cycle detector sees, checked without importing it."""

    def test_a_snapshot_distinguishes_the_states_it_must(self) -> None:
        """Every component of the snapshot has to move something."""

        def at(code: str, steps: int, stdin: str = "") -> tuple[object, ...]:
            machine = Forbin(code, ScriptedIO(stdin))
            for _ in range(steps):
                if machine.halted:
                    break
                machine.step()
            return machine.snapshot()

        prog = (
            "g x { out 0,1,0,0,0,0,0,x; }\nmain {\n a = 0;\n for i:0..1 { g i; }\n}\n"
        )

        # the statement cursor advances
        assert at(prog, 1) != at(prog, 2)
        # a different binding is a different state, at the same cursor
        assert at("main {\n a = 0;\n}\n", 1) != at("main {\n a = 1;\n}\n", 1)
        # so is a different loop row, and a different position within a body
        assert at(prog, 3) != at(prog, 4)
        # frames are part of it: inside a call is not the same as before it
        nested = "f { out 0,1,0,0,0,0,0,1; }\nmain {\n f 0;\n}\n"
        assert at(nested, 1) != at(nested, 2)
        # and so is the input cursor, with everything else equal
        read = "main {\n a,b,c,d,e,f,g,h = (in 0);\n}\n"
        assert at(read, 0, "HH") != at(read, 1, "HH")

    def test_scope_keys_are_first_sight_serials_that_survive_a_binding(
        self, monkeypatch
    ) -> None:
        """Native cycle keys retain first-sight scope identity across bindings.

        Each scope is keyed by a first-sight serial of its scope id (the
        global scope first).  Keyed by its locals' ``id`` instead, a binding
        minted a new key, and a recycled ``id`` made 11 of 5,197 programs
        snapshot differently on two runs.
        """

        machine = Forbin("main { x = 1; x = 0; }", ScriptedIO(""))
        machine.step()
        scopes = machine.snapshot()[5]
        assert [key for key, _locals in scopes] == [1, 2]
        assert scopes[-1][1] == (("x", "1"),)
        machine.step()
        rebound = machine.snapshot()[5]
        assert [key for key, _locals in rebound] == [1, 2]
        assert rebound[-1][1] == (("x", "0"),)

        from types import MappingProxyType

        from esolangs.languages.forbin.interpreter._scope import _Closure, _ScopeStore

        def forbidden(*_args):
            raise AssertionError("cycle serializer reached accounting")

        code = (
            "maker { x=0; bump { x=!x; out 0,1,0,0,0,0,0,x; } "
            "self=bump; return bump; } main { f=(maker 0); g=f; f 0; g 0; }"
        )
        probe = Forbin(code, ScriptedIO())
        probe.step()
        probe.step()
        saved = probe.workspace_snapshot()
        retained = {saved}
        for name in ("snapshot", "_scopes", "_serial", "_render"):
            monkeypatch.setattr(probe, name, forbidden)
        monkeypatch.setattr(_Closure, "__repr__", forbidden)
        probe._serials.clear()
        probe._next_serial = 10000
        assert probe.workspace_snapshot() == saved
        ids = {key: i for i, key in enumerate(reversed([*probe.state.scopes]))}
        assert len(ids) > 1

        def moved(value):
            return (
                replace(value, scope=ids[value.scope])
                if isinstance(value, _Closure)
                else value
            )

        scopes = {
            ids[key]: replace(
                scope,
                parent=None if scope.parent is None else ids[scope.parent],
                locals=MappingProxyType(
                    {k: moved(v) for k, v in reversed(tuple(scope.locals.items()))}
                ),
            )
            for key, scope in reversed(tuple(probe.state.scopes.items()))
        }
        scopes[len(ids)] = scopes[0]
        frames = tuple(replace(f, scope=ids[f.scope]) for f in probe.state.frames)
        store = _ScopeStore(chunked(scopes[i] for i in range(len(scopes))))
        probe.state = replace(probe.state, scopes=store, frames=frames)
        probe._global_scope = ids[probe._global_scope]
        assert probe.workspace_snapshot() == saved
        while not probe.halted:
            probe.step()
            probe.workspace_snapshot()
            assert saved in retained
        assert probe.io.getvalue() == "A@"
        separate = Forbin("main { f={return 0;}; g={return 0;}; }", ScriptedIO())
        separate.step()
        separate.step()
        locals_ = separate.state.scopes[separate.state.frames[0].scope].locals
        assert locals_["f"].fn.site != locals_["g"].fn.site
        loop = Forbin("main { for i:0..1 { } }", ScriptedIO())
        loop.step()
        before_phase = loop.workspace_snapshot()
        frame = loop.state.frames[0]
        loop.state = replace(loop.state, frames=(replace(frame, for_body_pos=999999),))
        assert loop.workspace_snapshot() == before_phase
        loop.state = replace(
            loop.state, frames=(replace(frame, for_started=not frame.for_started),)
        )
        assert loop.workspace_snapshot() != before_phase

    def test_an_anonymous_function_is_named_by_the_empty_string(self) -> None:
        """``""`` is a real value here, not a placeholder nobody reads."""

        machine = Forbin("main { f = { out 0,1,0,0,1,0,0,0; }; f 0; }", ScriptedIO(""))
        keys, steps, depth = [], 0, len(machine.frames)
        while not machine.halted and steps < 200:
            machine.step()
            steps += 1
            if len(machine.frames) > depth:
                keys.append(machine.frame_entry_key(machine.frames[-1]))
            depth = len(machine.frames)
        assert machine.halted
        assert machine.io.getvalue() == "H"
        # one frame pushed, for the anonymous function, named ""; the key
        # now holds the function itself, then visible bindings and input.
        assert len(keys) == 1
        assert keys[0][0].name == ""
        assert keys[0][2:] == (0, (), 0)

    def test_a_frame_outside_a_loop_reports_a_sentinel(self) -> None:
        """The two loop counters need a value meaning "not in a loop"."""

        def frames(code: str, steps: int) -> tuple[object, ...]:
            machine = Forbin(code, ScriptedIO(""))
            for _ in range(steps):
                if machine.halted:
                    break
                machine.step()
            # Fields past the two loop counters (function, rows, names) are
            # the loop's own state; this test reads the first five.
            return tuple(frame[:5] for frame in machine.snapshot()[0])

        looping = "g x { out 0,1,0,0,0,0,0,x; }\nmain {\n for i:0..1 { g i; }\n}\n"
        flat = "g x { out 0,1,0,0,0,0,0,x; }\nmain {\n g 0;\n g 1;\n}\n"

        # a frame that has not entered its loop yet reports the sentinel
        assert frames(looping, 0) == (("main", 0, (), -1, -1),)
        # once iterating, both counters are real and start at zero
        assert frames(looping, 1) == (("main", 0, (), 0, 0),)
        # the row index counts up, so it takes the values a sentinel must avoid
        assert frames(looping, 2) == (("main", 0, (("i", "0"),), 1, 0),)
        assert frames(looping, 6) == (("main", 0, (("i", "1"),), 2, 0),)
        # a called frame is not looping, so it carries the sentinel
        assert frames(looping, 3)[1] == ("g", 0, (("x", "0"),), -1, -1)
        # and a program with no loop at all reports it for every step
        for step in range(4):
            assert all(f[3] == -1 and f[4] == -1 for f in frames(flat, step))


@pytest.mark.parametrize(
    ("program", "stdin", "expected"),
    [
        # Wiki "Variable assignments": multiple assignment works as in Python.
        ("main { a, b = 1, 0; a, b = b, a; out 0,1,0,0,0,0,a,b; }", "", "A"),
        # Wiki "Iteration loops": (i, j):(*, *) loops over every combination.
        (
            "main { i, j = 0, 0; for (i, j):(*, *) { out 0,1,0,0,0,0,i,j; } }",
            "",
            "@ABC",
        ),
        # Wiki: variables can be global.
        ("x = 1;\nmain { out 0,1,0,0,0,0,0,x; }", "", "A"),
        # Wiki "With arguments": (arg1, ..., argN @ {code}).
        ("main { f = (a, b @ { out 0,1,0,0,0,0,a,b; }); f 1, 0; }", "", "B"),
        # Wiki "Function literals": {code} 0; runs code.
        ("main { { out 0,1,0,0,0,0,0,1; } 0; }", "", "A"),
        # A definition in a loop body belongs to the enclosing function.
        ("main { i = 0; for i:0..0 { g { out 0,1,0,0,0,0,0,1; } } g 0; }", "", "A"),
        ("main { out 0,1,0,0,1,0,0,0; }", "", "H"),
        ("main { out 1,1,1,1,1,1,1,1; }", "", "ÿ"),
        # 'A' is 0b01000001
        ("main { a,b,c,d,e,f,g,h = (in 0); out a,b,c,d,e,f,g,h; }", "A", "A"),
        # A "0" byte is echoed and the program halts.
        (
            "main { a,b,c,d,e,f,g,h = (in 0); out a,b,c,d,e,f,g,h; for _:!h..h { loop "
            "0; } } loop { out 0,0,1,1,0,0,0,1; loop 0; }",
            "0",
            "0",
        ),
        # 0..0 runs once (i=0), 0..1 runs twice (i=0,1)
        (
            "main { n = 0; for i:0..0 { n = !n; } out 0,0,0,0,0,0,0,n; n = 0; for "
            "i:0..1 { n = !n; } out 0,0,0,0,0,0,0,n; }",
            "",
            "\x01\x00",
        ),
        # for _:!c..c runs the body iff c is 1 (twice, since 0..1 iterates)
        (
            "main { c = 0; for _:!c..c { out 0,1,0,0,0,0,0,1; } c = 1; for _:!c..c { "
            "out 0,1,0,0,0,0,0,1; } }",
            "",
            "AA",
        ),
        (
            "main { s = 0; for (i, j):((1, *)) { for _:!i..i { s = 1; } } out "
            "0,0,0,0,0,0,0,s; }",
            "",
            "\x01",
        ),
        ("main { for _:0..1 { out 0,1,0,0,0,0,0,1; } }", "", "AA"),
        ("main { a = 1; a = !a; out 0,0,0,0,0,0,0,a; }", "", "\x00"),
        # Unpassed parameters are set to 0 (per the wiki).
        ("main { f a, b { out 0,0,0,0,0,0,0,b; } r = (f 1); }", "", "\x00"),
        # A bare {code} block is a function literal in value position.
        ("main { x = { return 1; }; out 0,0,0,0,0,0,0,(x 0); }", "", "\x01"),
        ("one { return 1; } main { a = (one 0); out 0,0,0,0,0,0,0,a; }", "", "\x01"),
        # loop is defined after main but still callable
        (
            "main { h = 0; for _:!h..h { helper 0; } } helper { out 1,1,1,1,1,1,1,1; }",
            "",
            "",
        ),
        # input '0' (h=0): no recursion
        (
            "main { a,b,c,d,e,f,g,h = (in 0); out a,b,c,d,e,f,g,h; for _:!h..h { "
            "again 0; } } again { out 0,0,1,1,0,0,0,1; }",
            "0",
            "0",
        ),
        # the wiki's eq helper, called via a passed function
        (
            "eq a, b { equal = 0; for _:a..b { equal = !equal; } return equal; } main "
            "{ x = 1; y = 1; r = (eq x, y); out 0,0,0,0,0,0,0,r; }",
            "",
            "\x01",
        ),
        # a statement-position call inside a for-loop body is stepped
        # through the step core's own frame-push
        ("helper { out 0,1,0,0,1,0,0,0; } main { for _:0..0 { helper 0; } }", "", "H"),
        # a return statement run directly by step() (not through a pushed
        # frame) still pops the current frame via its own return-value path
        ("main { return 1; out 0,0,0,0,0,0,0,1; }", "", ""),
        # a return statement inside a for-loop body, run through the core's
        # own for-body statement handling, also pops the frame
        ("main { for _:0..0 { return 1; } out 0,0,0,0,0,0,0,1; }", "", ""),
        # a return inside a for-loop body, reached through _run driving the
        # step core (an expression-position call), propagates out as the
        # block's return value
        (
            "f { for i:(1, 0) { return i; } return 0; } main { r = (f 0); out "
            "0,0,0,0,0,0,0,r; }",
            "",
            "\x01",
        ),
        # ``(*, 1)`` expands only the wildcard column in the recursive path too.
        (
            "f { for (i, j):((*, 1)) { out 0,1,0,0,0,0,i,j; } return 1; } main { r = "
            "(f 0); }",
            "",
            "AC",
        ),
        ("main { x = 1; g { out 0,1,0,0,0,0,0,x; } g 0; }", "", "A"),
        # Wiki: ``code`` and ``{code} 0;`` "are the same".
        ("main { x = 0; {x = 1;} 0; out 0,1,0,0,0,0,0,x; }", "", "A"),
    ],
)
def test_output(program: str, stdin: str, expected: str) -> None:
    assert run_program(program, stdin) == expected


class TestScopingIsLexical:
    """A variable is local "to a function (and its children)"."""

    def test_a_top_level_function_does_not_see_its_callers_locals(self) -> None:
        with pytest.raises(HaltError, match="undeclared identifier 'x'"):
            run_program("g { out 0,1,0,0,0,0,0,x; }\nmain { x = 1; g 0; }")


def test_forbin_for_loop_halts_without_a_false_cycle() -> None:
    """Independent full-byte reverse/negation model; calls, IO and empty frames."""
    flip = "flip bit { return !bit; }"
    for value in range(256):
        names = "a,b,c,d,e,f,g,h"
        inverted_reverse = ",".join(
            f"(flip {bit})" for bit in reversed(names.split(","))
        )
        source = f"{flip} main {{ {names} = (in 0); out {inverted_reverse}; }}"
        reversed_byte = int(f"{value:08b}"[::-1], 2)
        assert run_program(source, chr(value) + "unused") == chr(255 - reversed_byte)
        check_terminal(
            Forbin,
            source,
            chr(value) + "unused",
            lambda m: m.state.frames,
            ((), True, chr(255 - reversed_byte), 1, 1),
        )
    # Every row sets the same local to the same value, so only the loop's
    # own row index (in the snapshot) keeps this from reading as a repeat.
    machine = Forbin("main { for i:0..1 { x = 0; } }", ScriptedIO())
    assert run_until_halt_or_cycle(machine) is True


class TestPureTransition:
    """``_advance`` is a function of its arguments, and only of them."""

    def test_same_state_and_inputs_give_the_same_result(self) -> None:
        machine = Forbin("main { x = 1; }", ScriptedIO())
        state = machine.state
        assert _advance(state, machine.globals, ()) == _advance(
            state, machine.globals, ()
        )

    def test_the_transition_leaves_its_arguments_unchanged(self) -> None:
        machine = Forbin("main { x = 1; }", ScriptedIO())
        state = machine.state
        scopes = dict(state.scopes)
        _advance(state, machine.globals, ())
        assert state == machine.state
        assert dict(state.scopes) == scopes

    def test_the_transition_reports_output_instead_of_printing(self) -> None:
        """No port is reachable from ``_advance``: ``out``'s byte is a value."""
        machine = Forbin("main { out 0,1,0,0,0,0,0,1; }", ScriptedIO())
        _state, out = _advance(machine.state, machine.globals, ())
        assert out == ("A",)

    def test_an_unfed_read_asks_for_a_byte_rather_than_reading(self) -> None:
        machine = Forbin("main { x = (in 0); }", ScriptedIO())
        with pytest.raises(_NeedByte):
            _advance(machine.state, machine.globals, ())

    def test_a_read_comes_from_the_explicit_input(self) -> None:
        machine = Forbin("main { x = (in 0); }", ScriptedIO())
        state, _out = _advance(machine.state, machine.globals, (0b10101010,))
        scope = state.scopes[state.frames[-1].scope]
        assert scope.locals["x"] == 1  # most significant bit first


class TestOutputOrdering:
    """Output computed before a later read or fault is still written."""

    def test_output_before_eof_within_a_statement(self) -> None:
        """``out`` in an expression-position call precedes its own ``in``."""
        io = EventIO("")
        program = "pr { out 0,1,0,0,0,0,0,1; return (in 0); }\nmain { x = (pr 0); }"
        with pytest.raises(EOFError):
            run(program, io)
        assert io.events == [("out", "A"), ("in", "")]

    def test_output_before_eof_across_initializers(self) -> None:
        """A first initializer's ``out`` precedes a later initializer's ``in``."""
        io = EventIO("")
        program = (
            "pr { out 0,1,0,0,0,0,0,1; return 0; }\nx = (pr 0);\ny = (in 0);\nmain { }"
        )
        with pytest.raises(EOFError):
            run(program, io)
        assert io.events == [("out", "A"), ("in", "")]

    def test_output_before_a_halt_within_a_statement(self) -> None:
        """``out`` precedes a later undeclared-name halt."""
        io = EventIO("")
        program = "pr { out 0,1,0,0,0,0,0,1; return q; }\nmain { x = (pr 0); }"
        with pytest.raises(HaltError, match="undeclared"):
            run(program, io)
        assert io.events == [("out", "A")]

    def test_an_expression_resumes_after_a_caller_owned_read_failure(self) -> None:
        class InterruptedInput(ScriptedIO):
            attempts = 0

            def input_char(self, prompt="Input: "):
                self.attempts += 1
                if self.attempts == 2:
                    raise OSError("input temporarily unavailable")
                return super().input_char(prompt)

        io = InterruptedInput("AB")
        transfer = "a,b,c,d,e,f,g,h = (in 0); out a,b,c,d,e,f,g,h;"
        machine = Forbin(f"pr {{ {transfer} {transfer} }} main {{ x = (pr 0); }}", io)
        ordinary_snapshot_length = len(machine.snapshot())
        with pytest.raises(OSError, match="input temporarily unavailable"):
            machine.step()
        assert (io.getvalue(), io.position(), io.reads) == ("A", 1, 1)
        assert machine.snapshot()[-1] == ((ord("A"),), 1)
        (frame,) = machine.workspace_snapshot().parts[0]
        assert frame.kind == "pending_statement"
        assert frame.values[1:] == ((ord("A"),), 1)

        machine.step()
        assert (io.getvalue(), io.position(), io.reads, io.attempts) == ("AB", 2, 2, 3)
        assert len(machine.snapshot()) == ordinary_snapshot_length
        (frame,) = machine.workspace_snapshot().parts[0]
        assert frame.kind == "frame"

    @pytest.mark.parametrize("pending", [False, True])
    def test_a_partial_flush_tracks_the_accepted_characters(self, *, pending: bool):
        class InterruptedOutput(ScriptedIO):
            attempts = 0

            def _write(self, value):
                self.attempts += 1
                if self.attempts == 2:
                    raise OSError("output temporarily unavailable")
                super()._write(value)

        io = InterruptedOutput("Q")
        tail = "return (in 0);" if pending else "return 0;"
        source = (
            f"pr {{ out 0,1,0,0,0,0,0,1; out 0,1,0,0,0,0,1,0; {tail} }}"
            " main { x = (pr 0); }"
        )
        machine = Forbin(source, io)
        with pytest.raises(OSError, match="output temporarily unavailable"):
            machine.step()
        assert io.getvalue() == "A"
        assert machine.ip == (0,)
        machine.step()
        assert io.getvalue() == "AB"
        assert io.attempts == 3
