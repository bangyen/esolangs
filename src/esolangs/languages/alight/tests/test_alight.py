"""Unit tests for the Alight interpreter and its generator."""

from dataclasses import replace
from fractions import Fraction
from itertools import product
from operator import add, mul, sub
from typing import ClassVar

import pytest

import esolangs
from esolangs.debugger import make_debugger
from esolangs.exceptions import HaltError
from esolangs.generation.projection import essential_inputs
from esolangs.languages.alight.generator import alight
from esolangs.languages.alight.interpreter import _machine as owned
from esolangs.languages.alight.interpreter import prepare_machine, run
from esolangs.languages.alight.interpreter._machine import _Machine
from esolangs.languages.alight.interpreter._parse import (
    _Bin,
    _Call,
    _List,
    _Num,
    _replace_first,
    _Val,
)
from esolangs.runtime._state import WorkspaceVariant
from esolangs.runtime.io import ScriptedIO
from esolangs.runtime.io import ScriptedIO as _ScriptedIO
from esolangs.vm import run_until_halt_or_cycle
from tests.interpreters.contract import (
    CycleContract,
    SnapshotContract,
)
from tests.interpreters.cursorless_io import PositionlessIO
from tests.interpreters.oracle_support import observed, stable_halt
from tests.interpreters.runner import run_program
from tests.support.fixtures import grid
from tests.support.raises import assert_halts_with_hint, assert_rejected_with_hint
from tests.support.workspace_oracle import WorkspaceWitness, workspace_model

# The wiki's three examples, transcribed from the page source.  Trailing
# spaces matter (each vertical ``turn right`` sits at a fixed column, and a
# blank row is a legal in-command space), so tests/support/fixtures is exempt from
# the whitespace hooks.
CAT_TURN = grid("alight", "cat_turn.txt")
CAT_SKIP = grid("alight", "cat_skip.txt")
REVERSED_CAT = grid("alight", "reversed_cat.txt")


@pytest.mark.parametrize("stdin", ["AB", ""])
def test_retried_input_keeps_the_accepted_character_or_eof(stdin: str) -> None:
    api = esolangs.Language("Alight")
    result = api.run("begin;var x;inp x;out x;end", stdin="AB").unwrap()
    assert (result.output, result.input_position, result.input_reads) == ("A", 1, 1)

    source = "begin;inp missing;end"
    reads = int(bool(stdin))
    accepted = Fraction(65) if stdin else "eof"
    dbg = api.make_debugger(source, stdin=stdin)
    dbg.step()
    position = dbg.ip
    for resume in (dbg.step, dbg.run, dbg.step):
        with pytest.raises(HaltError, match="no such variable: 'missing'") as caught:
            resume()
        assert caught.value.observation == esolangs.ExecutionResult(
            "", reads, reads, 1 - reads, steps=1
        )
        assert dbg.ip == position
        assert dbg.snapshot()[-1] == accepted

    raw = _Machine(source, ScriptedIO(stdin))
    raw.step()
    with pytest.raises(HaltError, match="no such variable: 'missing'"):
        raw.step()
    assert raw.workspace_snapshot().parts[3] == WorkspaceVariant(
        "pending_input", (reads, accepted)
    )


def _run(code: list[str], stdin: str = "", list_update: str = "in_place") -> str:
    return run_program(run, code, stdin, list_update=list_update)


def _machine(code: list[str]) -> _Machine:
    return _Machine(code, ScriptedIO("a\nb\n"))


class TestWikiExamples:
    """The page's own programs, run against their documented behaviour."""

    @pytest.mark.parametrize("program", [CAT_TURN, CAT_SKIP], ids=["turn", "skip"])
    @pytest.mark.parametrize(
        ("stdin", "expected"),
        [("h\ni\n", "h\ni\n"), ("", "")],
    )
    def test_cat_echoes_until_eof(
        self, program: list[str], stdin: str, expected: str
    ) -> None:
        """Both cats echo their input and stop at EOF."""
        assert _run(program, stdin) == expected

    @pytest.mark.parametrize(
        ("stdin", "expected"),
        [("h\ni\n", "\ni\nh"), ("Hello!", "!olleH"), ("", "")],
    )
    def test_reversed_cat_reverses(self, stdin: str, expected: str) -> None:
        """Default in-place ``at``; the example discards its result."""
        assert _run(REVERSED_CAT, stdin) == expected
        if stdin:
            with pytest.raises(HaltError, match="cannot output"):
                _run(REVERSED_CAT, stdin, "copy")

    def test_cat_geometry_closes_the_loop(self) -> None:
        """The turn-cat's loop returns to ``inp``, which only one geometry does."""
        assert _run(CAT_TURN, "a\nb\nc\nd\ne\n") == "a\nb\nc\nd\ne\n"


class TestExpressions:
    """The expression language, pinned where the examples do not reach."""

    def _value(self, expr: str, stdin: str = "", expected: int | None = None) -> str:
        code = [f"begin;var v;set v {expr};out v;end;"]
        if expected is not None:
            witness = WorkspaceWitness(
                workspace_model(
                    "alight-v1", "walkers heap stopped input_cursor input_reads"
                )
            )
            positions = (5, 6, 12, len(code[0]) - 10, len(code[0]) - 4)
            phase = 0

            def view(machine):
                nonlocal phase
                bindings = frozenset()
                if phase >= 2:
                    value = (
                        WorkspaceVariant("nil", ())
                        if phase == 2
                        else WorkspaceVariant("number", (expected, 1))
                    )
                    bindings = frozenset({("v", value)})
                walker = WorkspaceVariant(
                    "walker",
                    (0, positions[min(phase, 4)], (0, 1), bindings, None, None),
                )
                witness.sample(
                    machine.workspace_snapshot(), ((walker,), (), phase >= 5, 0, 0)
                )
                phase += 1
                return dict(machine.vars)

            error, trace = observed(_Machine, code, stdin, stable_halt(view), cap=12)
            assert error is None
            assert trace[-1] == ({"v": expected}, True, chr(expected), 0, 0)
        return _run(code, stdin)

    def test_evaluation_is_left_to_right_without_precedence(self) -> None:
        """Independent bounded arithmetic model; variables, IO and halt included."""
        operations = {"+": add, "-": sub, "*": mul}
        for left, middle, right, first, second in product(
            (1, 4, 8), (1, 3), (2, 5), operations, operations
        ):
            result = operations[second](operations[first](left, middle), right)
            expression = f"{left}{first}{middle}{second}{right}+64"
            assert self._value(expression, expected=result + 64) == chr(result + 64)

        for numerator, divisor in product((1, 3, 7), (2, 3, 5)):
            expression = f"{numerator}/{divisor}*{divisor}+64"
            assert self._value(expression, expected=numerator + 64) == chr(
                numerator + 64
            )

    def test_character_and_string_literals(self) -> None:
        """``'c`` is a character's code and ``"str"`` a list of them."""
        assert self._value("'A") == "A"
        assert _run(['begin;var v;set v at{"AB", 1.5};out v;end;']) == "B"

    def test_a_semicolon_inside_a_string_is_data(self) -> None:
        """The wiki says a string may contain ``;``, so it cannot end a command."""
        assert _run(['begin;var v;set v at{";x", 0.5};out v;end;']) == ";"

    def test_list_index_out_of_range_reads_nil(self) -> None:
        """Two-argument ``at`` past the end is ``nil``, not an error."""
        program = 'begin;var v;set v at{"A", 9.5};skip v = nil;end;set v 65;out v;end;'
        assert _run([program]) == "A"

    def test_a_non_half_index_is_a_runtime_error(self) -> None:
        """Indices are ``0.5 + k``; a whole number is the language's own trap."""
        with pytest.raises(HaltError, match=r"0\.5"):
            run(['begin;var v;set v at{"AB", 1};out v;end;'], ScriptedIO())

    def test_len_in_both_arities(self) -> None:
        """One argument measures; two pad with ``nil``."""
        assert self._value('len{"AB"}+48') == "2"
        assert self._value('len{len{"AB", 3}}+48') == "5"

    def test_trunc_and_sign(self) -> None:
        assert self._value("trunc{50.7}") == "2"
        assert self._value("sign{0-5}+49") == "0"
        assert self._value("sign{7}+48") == "1"

    @pytest.mark.parametrize(
        ("expr", "expected"),
        [
            ("left&left", "left"),
            ("left&right", "right"),
            ("left|right", "left"),
            ("right|right", "right"),
            ("left^left", "right"),
            ("left^right", "left"),
            ("!right", "left"),
            ("!left", "right"),
        ],
    )
    def test_logic_operators(self, expr: str, expected: str) -> None:
        """``!``, ``&``, ``|`` and ``^`` over the two booleans."""
        program = (
            f"begin;var v;set v {expr};skip v = {expected};end;set v 65;out v;end;"
        )
        assert _run([program]) == "A"

    def test_comparison_across_types_is_false_not_an_error(self) -> None:
        """``c = eof`` has to be askable of a character, which needs this."""
        assert _run(["begin;var v;set v 65 = eof;skip v = right;out v;end;"]) == ""


class TestErrors:
    """Malformed programs against invalid operations: ValueError vs HaltError."""

    def test_a_program_without_begin_is_malformed(self) -> None:
        with pytest.raises(ValueError, match="no 'begin'"):
            run(["var c;end;"], ScriptedIO())

    def test_a_reversed_end_does_not_halt(self) -> None:
        """The wiki says meeting ``dne`` is not meeting ``end``."""
        with pytest.raises(ValueError, match="unknown command 'dne'"):
            run(["begin;;dne;"], ScriptedIO())
        # And the same word travelling the other way *is* a halt, so the
        # test above is about the spelling and not about the cell.
        assert _run(["begin;;end;"]) == ""

    def test_walking_off_the_grid_is_a_runtime_error(self) -> None:
        with pytest.raises(HaltError, match="walked off the grid"):
            run(["begin;;;"], ScriptedIO())

    def test_naming_an_undeclared_variable_is_a_runtime_error(self) -> None:
        """``out``/``inp`` take an *existing* name, and say so when it is not."""
        with pytest.raises(HaltError, match="no such variable: 'c'"):
            run(["begin;out c;end;"], ScriptedIO("1\n"))
        with pytest.raises(HaltError, match="no such variable: 'c'"):
            run(["begin;inp c;end;"], ScriptedIO("1\n"))

    def test_a_redeclared_variable_is_a_runtime_error(self) -> None:
        with pytest.raises(HaltError, match="already exists"):
            run(["begin;var q;var q;end;"], ScriptedIO())

    def test_a_non_boolean_guard_is_a_runtime_error(self) -> None:
        with pytest.raises(HaltError, match="guard is not a boolean"):
            run(["begin;var v;set v 1;turn v;end;"], ScriptedIO())

    def test_outputting_a_non_character_is_a_runtime_error(self) -> None:
        with pytest.raises(HaltError, match="cannot output"):
            run(["begin;var v;out v;end;"], ScriptedIO())

    def test_a_reserved_word_is_not_a_variable_name(self) -> None:
        with pytest.raises(ValueError, match="bad variable name"):
            run(["begin;var end;end;"], ScriptedIO())


class TestFunctions:
    """``func`` definitions, their namespaces, and the Evil Hack."""

    def test_a_function_returns_its_value(self) -> None:
        assert (
            _run(["begin;var v;set v twice{24};out v;end;", "func twice{n};end n+n;"])
            == "0"
        )

    def test_a_program_may_run_down_a_column(self) -> None:
        """The walk resumes just past ``begin`` going down, with or without a ``;``."""
        text = "beginvar v;set v 33+32;out v;end;"
        assert _run(list(text)) == "A"

    def test_a_function_may_run_down_a_column(self) -> None:
        body = "func f{a};end a+64;"
        code = ["begin;var v;set v f{1};out v;end;", "", *body]
        assert _run(code) == "A"

    def test_a_function_namespace_is_its_own(self) -> None:
        """The callee's ``n`` does not disturb the caller's."""
        assert (
            _run(
                [
                    "begin;var n;set n 65;var v;set v pick{66};out n;out v;end;",
                    "func pick{n};end n;",
                ]
            )
            == "AB"
        )

    def test_an_unknown_function_is_a_runtime_error(self) -> None:
        with pytest.raises(HaltError, match="no such function"):
            run(["begin;var v;set v nope{1};end;"], ScriptedIO())

    def test_wrong_argument_count_is_a_runtime_error(self) -> None:
        with pytest.raises(HaltError, match="takes 1 arguments"):
            run(
                ["begin;var v;set v one{1, 2};end;", "func one{a};end a;"], ScriptedIO()
            )

    @pytest.mark.parametrize(
        "program",
        [
            ["begin;var v;set v loop{1};end;", "func loop{a};end loop{a};"],
            ["begin;var v;set v f{1};end;", "func f{a};var b;set b f{a};end b;"],
        ],
        ids=["return-position", "body-position"],
    )
    def test_unbounded_recursion_grows_walkers_without_crashing(
        self, program: list[str]
    ) -> None:
        """No depth cap: walkers grow on the heap, not Python's stack."""
        machine = _machine(program)
        for _ in range(3000):
            machine.step()
        # Far past Python's own recursion limit, and still going.
        assert len(machine.walkers) > 1000
        assert not machine.halted

    @pytest.mark.parametrize("calls", ["+f{0}", "+f{0}+g{0}"])
    def test_an_in_place_at_beside_calls_fires_once(self, calls: str) -> None:
        """Each re-entry would increment again: 'B' is once, 'C' twice."""
        program = [
            'begin;var l;set l "A";var v;'
            f"set v len{{at{{l, 0.5, at{{l, 0.5}}+1}}}}{calls};"
            "var c;set c at{l, 0.5};out c;end;",
            "func f{a};end a;",
            "func g{a};end a;",
        ]
        assert _run(program) == "B"

    def test_a_ring_inside_a_called_function_is_provable(self) -> None:
        """The reason calls are framed rather than run inline."""
        # The proven ring from :class:`TestCycles`, entered by a call.  Its
        # continuation rows shift right by 3: a walk resumes just past its
        # header, which is column 5 for ``begin`` and column 8 for
        # ``func r{}``, so the arms have to move with the pivots.
        program = [
            "begin;var v;set v r{};end;",
            "func r{};turn right;",
            *["   " + line for line in TestCycles.looping_program[1:]],
        ]
        assert run_until_halt_or_cycle(_machine(program)) is False


class TestGenerators:
    """Both generators, checked by running what they emit."""

    def test_boolean_reads_n_inputs_whatever_the_table_says(self) -> None:
        """The reads are the interface, so a constant table still consumes them."""
        counts = set()
        for table in ("00000000", "01101001", "11111111"):
            io = ScriptedIO("0" * 8)
            run(alight(table).splitlines(), io)
            counts.add(io.position())
        assert counts == {3}

    def test_boolean_length_does_not_leak_the_table(self) -> None:
        """Tables reading as many inputs render to the same length.

        An ignored input is read and dropped, so the essential count, not
        the entries, sets the length.
        """
        lengths: dict[int, set[int]] = {}
        for v in range(256):
            table = f"{v:08b}"
            count = len(essential_inputs(table, 3))
            lengths.setdefault(count, set()).add(len(alight(table)))
        assert all(len(group) == 1 for group in lengths.values()), lengths

    def test_boolean_refuses_a_nullary_table(self) -> None:
        with pytest.raises(ValueError, match="at least one input"):
            alight("0")

    def test_numeric_literals_print_characters_that_are_alight_syntax(self) -> None:
        """``out`` on a numeric literal sidesteps Alight's own quoting."""
        program = "begin;var c;set c 39;out c;set c 34;out c;set c 59;out c;end;"
        assert _run(program.splitlines()) == "'\";"


class TestSnapshot(SnapshotContract):
    machine = staticmethod(_machine)
    stepping_program = CAT_TURN

    def test_snapshot_includes_the_input_cursor(self) -> None:
        """Two states differing only in consumed input must not compare equal."""
        machine = _Machine(CAT_TURN, ScriptedIO("a\na\na\n"))
        seen = set()
        for _ in range(40):
            if machine.halted:
                break
            seen.add(machine.snapshot())
            machine.step()
        positions = {snap[-1] for snap in seen}
        assert len(positions) > 1

    def test_a_banked_snapshot_survives_list_mutation(self, monkeypatch) -> None:
        """An in-place ``at`` must not alter a banked snapshot."""
        machine = _Machine(
            ['begin;var l;set l "A";set l at{l,0.5,66};end;'], ScriptedIO()
        )
        banked = None
        for _ in range(400):
            if machine.halted:
                break
            if banked is None and any(
                isinstance(v, list) and v for v in machine.vars.values()
            ):
                banked = machine.snapshot()
                copy = machine.snapshot()
            machine.step()
        assert banked is not None, "the run never held a non-empty list"
        assert banked == copy
        assert banked != machine.snapshot()

        from esolangs.languages.alight.interpreter._parse import _Not
        from esolangs.languages.alight.interpreter._workspace import _Graph
        from scripts.benchmark import state_bits

        def forbidden(*_args):
            raise AssertionError("cycle serializer reached accounting")

        first = _Machine(["begin;end;"], ScriptedIO("x"))
        cyclic = []
        cyclic.append(cyclic)
        first.vars.update(a=cyclic, b=cyclic, r=Fraction(1))
        first.walker.pending = _Val("val", cyclic)
        saved = first.workspace_snapshot()
        retained = {saved}
        monkeypatch.setattr(owned, "_freeze", forbidden)
        monkeypatch.setattr(owned._Walker, "key", forbidden)
        monkeypatch.setattr(owned._Machine, "snapshot", forbidden)
        assert first.workspace_snapshot() == saved
        second = _Machine(["begin;end;"], ScriptedIO("x"))
        other = []
        other.append(other)
        second.vars.update(r=1, b=other, a=other)
        second.walker.pending = _Val("val", other)
        assert second.workspace_snapshot() == saved
        split = []
        split.append(split)
        second.vars["b"] = split
        assert second.workspace_snapshot() != saved
        cyclic.append(Fraction(2))
        assert first.workspace_snapshot() != saved
        assert saved in retained
        before_read = first.workspace_snapshot()
        assert first.io.input_char() == ord("x")
        assert first.workspace_snapshot() != before_read
        term = _Num("num", 1)
        expected = WorkspaceVariant("num", (WorkspaceVariant("number", (1, 1)),))
        for _ in range(5000):
            term = _Not("not", term)
            expected = WorkspaceVariant("not", (expected,))
        observed = _Graph().expression(term)
        assert observed == expected
        assert hash(observed) == hash(expected)
        assert state_bits(observed, {}) == 2


class TestCycles(CycleContract):
    machine = staticmethod(_machine)
    halting_program: ClassVar[list[str]] = ["begin;;end;"]
    # Four ``turn right`` commands around a rectangle, each starting one
    # cell past the previous one's pivot.  The pointer walks the ring
    # forever reading no input and setting no variable, so its snapshot
    # repeats exactly -- a real cycle rather than a state that grows.
    looping_program: ClassVar[list[str]] = [
        "begin;turn right;",
        "     t          t",
        "     h          u",
        "     g          r",
        "     i          n",
        "     r",
        "                r",
        "     n          i",
        "     r          g",
        "     u          h",
        "     t          t",
        "     ;thgir nrut;",
    ]


class TestEdgeCases:
    """The error and edge paths the wiki examples never reach."""

    @pytest.mark.parametrize(
        ("program", "message"),
        [
            # An unterminated string runs to the grid edge still quoted.
            ('begin;var v;set v "abc;', "unterminated string"),
            # A '{' with no matching '}' runs out of command text.
            ("begin;var v;set v len{v;", "expected"),
            # A trailing ' shields the terminator, so the command runs to
            # the grid edge still escaping -- which _scan refuses.
            ("begin;var v;set v '", "unterminated string"),
            # An operator with no right-hand operand.
            ("begin;var v;set v 1+;", "expression ends early"),
            # Nothing that can start an operand.
            ("begin;var v;set v @;", "cannot parse operand"),
            # A list whose elements are not comma-separated.
            ("begin;var v;set v [1 2];", "expected"),
            # Text after a complete expression.
            ("begin;var v;set v 1 2;", "trailing text"),
            # A command that is neither a keyword nor a call.
            ("begin;var v;v 1;", "unknown command"),
            # A non-empty command with no leading word at all.
            ("begin;+;", "cannot parse command"),
        ],
    )
    def test_malformed_programs_raise_value_error(
        self, program: str, message: str
    ) -> None:
        """Every structural error is a ``ValueError``, not a ``HaltError``."""
        with pytest.raises(ValueError, match=message):
            run([program], ScriptedIO())

    @pytest.mark.parametrize(
        ("program", "message"),
        [
            # Two lists can only be concatenated.
            ('begin;var v;set v "ab"*"cd";end;', "two lists"),
            # A list and a number can only be repeated.
            ('begin;var v;set v "ab"-2;end;', "list and"),
            # A repeat count has to be a whole non-negative number.
            ('begin;var v;set v "ab"*1.5;end;', "repeat count"),
            # Arithmetic on a special value.
            ("begin;var v;set v nil+1;end;", "cannot apply"),
            # A pad count that is not a whole number.
            ('begin;var v;set v len{"ab", 1.5};end;', "pad count"),
            # trunc/sign of something that is not a number.
            ("begin;var v;set v trunc{nil};end;", "takes one number"),
            # A list builtin applied to a non-list.
            ("begin;var v;set v len{1};end;", "takes a list"),
            # Three-argument at past the end of the list.
            ('begin;var v;set v at{"ab", 9.5, 65};end;', "past the end"),
            # A code point outside the Unicode range.
            ("begin;var v;set v 0-1;out v;end;", "not a character code"),
            # A non-integral code point.
            ("begin;var v;set v 65.5;out v;end;", "not a character code"),
            # A non-numeric list index.
            ('begin;var v;set v at{"ab", nil};end;', "index is not a number"),
            # ``len`` with three arguments.
            ('begin;var v;set v len{"ab", 1, 2};end;', "optionally a count"),
            # ``at`` with four.
            ('begin;var v;set v at{"ab", 0.5, 65, 1};end;', "optionally a value"),
        ],
    )
    def test_invalid_operations_raise_halt_error(
        self, program: str, message: str
    ) -> None:
        """Every runtime error is a ``HaltError``, not a ``ValueError``."""
        with pytest.raises(HaltError, match=message):
            run([program], ScriptedIO())

    def test_list_concatenation_and_repetition(self) -> None:
        """``+`` joins two lists and ``*`` repeats one, in either spelling."""
        joined = 'begin;var v;set v at{"ab"+"cd", 2.5};out v;end;'
        assert _run([joined]) == "c"
        repeated = 'begin;var v;set v at{"ab"*2, 3.5};out v;end;'
        assert _run([repeated]) == "b"
        # A number on the left repeats the same way.
        commuted = 'begin;var v;set v at{2*"ab", 3.5};out v;end;'
        assert _run([commuted]) == "b"

    def test_nested_lists_and_the_type_check_on_at(self) -> None:
        """A list of lists is legal; mixing a number into one is not."""
        nested = "begin;var v;set v at{at{[[65], [66]], 1.5}, 0.5};out v;end;"
        assert _run([nested]) == "B"
        with pytest.raises(HaltError, match="wrong type"):
            run(["begin;var v;set v at{[[65]], 0.5, 66};end;"], ScriptedIO())

    def test_wait_is_a_nop_but_still_evaluates(self) -> None:
        """The argument runs -- an error in it fires -- and nothing is waited."""
        assert _run(["begin;var v;set v 65;wait 0;out v;end;"]) == "A"
        with pytest.raises(HaltError, match="no such variable"):
            run(["begin;wait q;end;"], ScriptedIO())

    def test_newline_input_is_distinct_from_eof(self) -> None:
        """Newline is character code 10, distinct from EOF."""
        program = "begin;var c;inp c;skip c = 10;end;set c 65;out c;end;"
        assert _run([program], "\n") == "A"

    def test_a_function_with_no_arguments_and_a_bare_end(self) -> None:
        """``func f{}`` takes nothing and a bare ``end`` returns ``nil``."""
        program = [
            "begin;var v;set v f{};skip v = nil;end;set v 65;out v;end;",
            "func f{};end;",
        ]
        assert _run(program) == "A"

    def test_comparisons_between_mismatched_types_are_false(self) -> None:
        """``<`` and ``>`` are false on anything but two numbers."""
        program = "begin;var v;set v nil < 1;skip v = right;end;set v 65;out v;end;"
        assert _run([program]) == "A"


class TestFunctionDefinitionEdges:
    """The ``func`` header paths, and the last few error branches."""

    @pytest.mark.parametrize(
        "definition",
        [
            # A different function's name -- the finder must keep looking.
            "func other{a};end a;",
            # A header whose parameter is a reserved word.
            "func g{end};end 65;",
            # A header with a parameter list that never closes.
            "func g{a;end a;",
            # A header with a stray token after the closing brace.
            "func g{a}x;end a;",
            # A parameter separated by something other than a comma.
            "func g{a b};end a;",
        ],
    )
    def test_a_header_that_does_not_match_is_not_the_function(
        self, definition: str
    ) -> None:
        """None of these define ``f``, so calling ``f`` is a runtime error."""
        with pytest.raises(HaltError, match="no such function"):
            run(["begin;var v;set v f{1};end;", definition], ScriptedIO())

    def test_a_two_parameter_function(self) -> None:
        """A comma-separated header binds both arguments."""
        program = [
            "begin;var v;set v add{60, 5};out v;end;",
            "func add{a, b};end a+b;",
        ]
        assert _run(program) == "A"

    def test_a_function_may_call_another_function(self) -> None:
        """Each call gets its own frame, so nesting composes."""
        program = [
            "begin;var v;set v outer{64};out v;end;",
            "func outer{n};end inner{n}+1;",
            "func inner{n};end n;",
        ]
        assert _run(program) == "A"

    def test_division_by_zero_and_ordinary_division(self) -> None:
        """The guard fires only on a zero divisor."""
        assert _run(["begin;var v;set v 130/2;out v;end;"]) == "A"
        with pytest.raises(HaltError, match="division by zero"):
            run(["begin;var v;set v 1/0;end;"], ScriptedIO())

    @pytest.mark.parametrize(
        ("lines", "message"),
        [
            # Trailing text after a variable name.
            (["begin;var v x;end;"], "trailing text after variable name"),
            # Trailing text after a turn's expression.
            (["begin;turn right x;end;"], "trailing text"),
            # Trailing text after an end value.
            (
                ["begin;var v;set v f{1};end;", "func f{a};end a b;"],
                "trailing text after end value",
            ),
        ],
    )
    def test_trailing_text_is_malformed(self, lines: list[str], message: str) -> None:
        """A command with text left over after its expression is malformed."""
        with pytest.raises(ValueError, match=message):
            run(lines, ScriptedIO())

    def test_a_function_body_may_run_commands_before_its_end(self) -> None:
        """The callee is a real walk, not just an expression."""
        program = [
            "begin;var v;set v f{1};out v;end;",
            "func f{a};var b;set b a+64;end b;",
        ]
        assert _run(program) == "A"

    def test_a_parameter_that_is_not_alphanumeric_is_not_a_header(self) -> None:
        """A malformed parameter list means the function is not defined."""
        with pytest.raises(HaltError, match="no such function"):
            run(
                ["begin;var v;set v f{1};end;", "func f{a-b};end a;"],
                ScriptedIO(),
            )

    def test_an_unterminated_string_inside_a_list_is_malformed(self) -> None:
        """An unclosed ``"`` swallows its own terminator and runs to the edge."""
        with pytest.raises(ValueError, match="unterminated string literal"):
            run(['begin;var v;set v [1, "a];'], ScriptedIO())

    def test_a_malformed_number_literal_is_refused(self) -> None:
        """Two decimal points is not a number."""
        from esolangs.languages.alight.interpreter._parse import _parse_number, _Parser

        with pytest.raises(ValueError, match="bad number literal"):
            _parse_number(_Parser("1.2.3"))

    def test_an_empty_parameter_name_is_not_a_header(self) -> None:
        """``func f{,}`` names no parameter, so it defines nothing."""
        with pytest.raises(HaltError, match="no such function"):
            run(
                ["begin;var v;set v f{1};end;", "func f{,};end 1;"],
                ScriptedIO(),
            )


@pytest.mark.parametrize(
    ("command", "list_update", "expected"),
    [("", "in_place", "BB"), ("", "copy", "AA"), ("set l ", "copy", "BA")],
)
def test_at_list_update_and_aliases(
    command: str, list_update: str, expected: str
) -> None:
    """In place, ``set m l`` aliases and a bare call writes; a copy does neither."""
    program = (
        'begin;var l;var m;var c;set l "A";set m l;'
        + command
        + "at{l,0.5,66};set c at{l,0.5};out c;"
        "set c at{m,0.5};out c;end;"
    )
    assert _run([program], "", list_update) == expected

    source = [program]
    options = {"list_update": list_update}
    factory = prepare_machine(source, options)
    first, second = factory(ScriptedIO()), factory(ScriptedIO())
    source.clear()
    options["list_update"] = "invalid"
    before = second.snapshot()
    assert first.walkers is not second.walkers
    while not first.halted:
        first.step()
    assert first.io.getvalue() == expected
    from esolangs import run as run_api

    settings = esolangs.Language("Alight").settings(list_update=list_update)
    native = run_api("Alight", program, settings=settings).unwrap()
    assert native.output == expected
    debug = make_debugger("Alight", program, settings=settings)
    assert debug.run(limits=esolangs.ExecutionLimits(max_steps=100)) == "halted"
    assert debug.observation == replace(native, steps=debug.observation.steps)
    assert (
        run_api("Alight", program, settings=settings, isolated=True).unwrap() == native
    )
    assert second.snapshot() == before
    assert second.vars == {}
    assert factory(ScriptedIO()).snapshot() == before
    with pytest.raises(TypeError, match="text or split text"):
        prepare_machine(None, {})
    with pytest.raises(TypeError, match="only expression_syntax"):
        prepare_machine([], {"unexpected": True})


@pytest.mark.medium
def test_bad_programs_carry_a_repair_hint() -> None:
    assert_rejected_with_hint("Alight", "begin;vra x;end;", "did you mean 'var'")
    assert_halts_with_hint(
        "Alight", "begin;var v;set v 1/0;end;", "division by zero", "divisor"
    )
    assert_halts_with_hint(
        "Alight", 'begin;var v;set v at{"AB",1};end;', "0.5 + k", "0.5, 1.5"
    )


@pytest.mark.medium
@pytest.mark.parametrize(
    ("source", "syntax"),
    [("65 1 +", "postfix"), ("65+1", "infix"), ("[65, 66] 0.5", "bad")],
)
def test_alight_notation(source, syntax) -> None:
    io = ScriptedIO("")
    if syntax == "bad":
        with pytest.raises(ValueError, match="one value"):
            run(f"begin;var a;set a {source};end;", io, expression_syntax="postfix")
    else:
        run(f"begin;var a;set a {source};out a;end;", io, expression_syntax=syntax)
        assert io.getvalue() == "B"

    if syntax != "bad":
        factory = prepare_machine(
            f"begin;var a;set a {source};out a;end;",
            {"expression_syntax": syntax},
        )
        machine = factory(ScriptedIO())
        while not machine.halted:
            machine.step()
        assert machine.io.getvalue() == "B"


@pytest.mark.medium
@pytest.mark.parametrize(
    ("expr", "expected"),
    [("right !", "A"), ("left !", "B"), ("at{[65, 66], 1.5}", "B")],
)
def test_postfix_unary_and_nested_lists(expr, expected) -> None:
    io = ScriptedIO("")
    command = (
        f"set a {expr}" if expr.startswith("at") else f"set a 65;skip {expr};set a 66"
    )
    run(f"begin;var a;{command};out a;end;", io, expression_syntax="postfix")
    assert io.getvalue() == expected


@pytest.mark.medium
@pytest.mark.parametrize("expr", ["65 +", "!"])
def test_postfix_operator_requires_operands(expr) -> None:
    with pytest.raises(ValueError, match="lacks operands"):
        run(
            f"begin;var a;set a {expr};end;",
            ScriptedIO(""),
            expression_syntax="postfix",
        )


@pytest.mark.parametrize("io_type", [ScriptedIO, PositionlessIO])
def test_cycle_detector_tracks_cursorless_input(io_type) -> None:
    io = io_type("aaaa")
    machine = _Machine(CAT_TURN, io)
    assert run_until_halt_or_cycle(machine, limit=2000)
    assert machine.halted
    assert io.getvalue() == "aaaa"
    assert io.reads == 4


def test_a_list_without_a_placeholder_is_left_unchanged() -> None:
    """The no-match return for a node that is not a call."""
    expr = _List("list", [_Num("num", 1)])
    assert _replace_first(expr, 2) == (expr, False)


def test_a_binary_node_keeps_its_operand_order() -> None:
    expr = _Bin("bin", "-", _Call("call", "f", []), _Num("num", 2))
    assert _replace_first(expr, 7) == (
        _Bin("bin", "-", _Val("val", 7), _Num("num", 2)),
        True,
    )


class TestPureTransition:
    """``_advance`` is the semantics; the machine is only its shell."""

    def test_advance_leaves_its_input_and_makes_no_effects(self) -> None:
        from esolangs.languages.alight.interpreter._machine import _advance
        from esolangs.languages.alight.interpreter._state import _freeze

        machine = _Machine(["begin;var l;set l 1;end;"], ScriptedIO())
        before = machine.snapshot()
        core = machine.core
        first_core, first_output = _advance(core)
        second_core, second_output = _advance(core)
        # The inputs are untouched and neither call wrote anything.
        assert machine.snapshot() == before
        assert machine.io.getvalue() == ""
        assert first_output is None
        assert second_output is None
        # Same arguments, same result.
        first = _freeze(tuple(w.key() for w in first_core.walkers))
        second = _freeze(tuple(w.key() for w in second_core.walkers))
        assert first == second
        assert first != _freeze(tuple(w.key() for w in core.walkers))

    def test_advance_returns_output_as_an_effect_not_a_write(self, monkeypatch) -> None:
        from esolangs.languages.alight.interpreter._machine import _advance
        from tests.support.vm_support import assert_rejected_output_retry

        assert_rejected_output_retry(
            "Alight",
            "begin;var a;set a 65;out a;set a 66;out a;end;",
            "A",
            "AB",
            prefix=3,
            monkeypatch=monkeypatch,
            unchanged_if_unwritten=True,
            following_writes=("B",),
        )

        machine = _Machine(
            ["begin;var l;set l 65;out l;end;"],
            ScriptedIO(),
        )
        before = machine.snapshot()
        core = machine.core
        output = None
        for _ in range(10):
            core, output = _advance(core)
            if output is not None:
                break
        assert output == ord("A")
        assert machine.io.getvalue() == ""
        assert machine.snapshot() == before

    def test_an_in_place_list_write_does_not_edit_the_state_handed_in(self) -> None:
        from esolangs.languages.alight.interpreter._machine import _advance
        from esolangs.languages.alight.interpreter._state import _freeze

        machine = _Machine(
            ['begin;var l;var m;set l "A";set m l;at{l,0.5,66};end;'],
            ScriptedIO(),
        )
        original = machine.core
        frozen = _freeze(tuple(w.key() for w in original.walkers))
        core = original
        for _ in range(50):
            core, _output = _advance(core)
            if core.halted:
                break
        # The in-place ``at`` replaced the list everywhere it was aliased
        # without ever editing the state the first call was handed.
        assert _freeze(tuple(w.key() for w in original.walkers)) == frozen

    def test_the_shell_writes_before_a_later_read(self) -> None:
        """An ``out`` effect is applied before a later ``inp`` reads."""

        class LoggingIO(_ScriptedIO):
            def __init__(self, stdin: str) -> None:
                super().__init__(stdin)
                self.events: list[tuple[str, int]] = []

            def input_char(self, prompt: str = "Input: ") -> int:
                value = super().input_char(prompt)
                self.events.append(("read", value))
                return value

            def print_char(self, char: str) -> None:
                self.events.append(("print", ord(char)))
                super().print_char(char)

        io = LoggingIO("B")
        machine = _Machine(["begin;var c;set c 65;out c;inp c;end;"], io)
        while not machine.halted:
            machine.step()
        assert io.events == [("print", 65), ("read", ord("B"))]


def test_deep_binary_chain_resumes_after_a_call() -> None:
    expression = "twice{33}" + "-0" * 2000 + "-1"
    assert (
        _run([f"begin;var v;set v {expression};out v;end;", "func twice{n};end n+n;"])
        == "A"
    )

    postfix = "65 " + "0 " * 2000 + "+" * 2000
    io = ScriptedIO()
    run(f"begin;var v;set v {postfix};out v;end;", io, expression_syntax="postfix")
    assert io.getvalue() == "A"


def test_deep_binary_chain_keeps_an_in_place_list_update() -> None:
    expression = "len{at{l,0.5,66}}" + "+0" * 2000
    source = (
        f'begin;var l;set l "A";var v;set v {expression};set v at{{l,0.5}};out v;end;'
    )
    assert _run([source]) == "B"


@pytest.mark.parametrize("syntax", ["infix", "postfix"])
def test_deep_list_literal_resumes_its_element_call(syntax: str) -> None:
    nested = "[" * 2000 + "f{}" + "]" * 2000
    expression = f"len{{{nested}}}" + ("+64" if syntax == "infix" else "64+")
    io = ScriptedIO()
    run(
        [f"begin;var v;set v {expression};out v;end;", "func f{};end 0;"],
        io,
        expression_syntax=syntax,
    )
    assert io.getvalue() == "A"
