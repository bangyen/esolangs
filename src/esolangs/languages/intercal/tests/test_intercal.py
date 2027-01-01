"""C-INTERCAL expression, I/O, and NEXT-stack semantics."""

import sys
from functools import partial
from itertools import product

import pytest

from esolangs import ExecutionLimits, ExecutionResult, InputExhaustedError, Language
from esolangs.exceptions import HaltError
from esolangs.languages.intercal.interpreter import _Machine, prepare_machine, run
from esolangs.languages.intercal.interpreter._expr import _evaluate
from esolangs.languages.intercal.interpreter._parse import _Parser
from esolangs.languages.intercal.interpreter._semantics import (
    _advance,
    _NeedDraw,
    _NeedInput,
)
from esolangs.runtime._state import WorkspaceVariant
from esolangs.runtime.io import ScriptedIO
from esolangs.runtime.randomness import FirstDraw
from esolangs.vm import run_until_halt_or_all_branches_cycle, run_until_halt_or_cycle
from tests.interpreters.runner import run_program
from tests.support.factories import reject_rng_options, rng_factory
from tests.support.paths import ROOT
from tests.support.vm_support import assert_rejected_output_retry

_run = partial(run_program, run, suppress_eof=False)


def _expression(text: str, variables: dict[int, int]) -> tuple[tuple[int, int], int]:
    """Parse and evaluate one expression over onespot ``variables``."""
    parser = _Parser(text, 0)
    node, end = parser.expression(), parser.at
    scalars = {(".", number): value for number, value in variables.items()}
    return _evaluate(node, scalars, {}), end


def test_calculate_mingle_select_unary_and_output() -> None:
    # The unary operator rotates right (manual s3.4.3, #&77 = 4): &3 keeps
    # bit0, not bit1.
    source = 'PLEASE .1 <- \'"&#1$#1"~"#0$#65535"\'\nDO READ OUT .1\nDO GIVE UP'
    assert _run(source) == "I"

    # Interleave fixed-width strings, then retain only positions named by
    # the mask. This avoids the evaluator's bit operations entirely.
    for left, right, mask in product(
        (0, 1, 173, 65535), (0, 2, 256, 65535), (0, 1, 0xAAAA, 0xFFFF)
    ):
        bits = "".join(
            a + b for a, b in zip(f"{left:016b}", f"{right:016b}", strict=True)
        )
        selected = "".join(
            bit for bit, keep in zip(bits, f"{mask:032b}", strict=True) if keep == "1"
        )
        source = f"PLEASE :1 <- #{left}$#{right}\nDO .2 <- :1~#{mask}\nDO GIVE UP"
        machine = _Machine(source, ScriptedIO("unused"))
        machine.step()
        assert machine.memory == [int(bits, 2)]
        machine.step()
        assert sorted(machine.memory) == sorted((int(bits, 2), int(selected or "0", 2)))

    for left in (0, 32767, 32768, 65535):
        source = f'PLEASE .2 <- "#{left}$#0"~"#32768$#0"\nDO GIVE UP\nDO .1 <- #0'
        machine = _Machine(source, ScriptedIO(""))
        machine.step()
        assert machine.memory == [int(left >= 32768)]


def test_written_number_words_are_read() -> None:
    source = "PLEASE WRITE IN .1\nDO READ OUT .1\nDO GIVE UP"
    assert _run(source, "FOUR TWO\n") == "XLII"


def test_next_and_resume_return() -> None:
    source = "\n".join(
        [
            "PLEASE DO (10) NEXT",
            "DO READ OUT #1",
            "DO GIVE UP",
            "(10) DO RESUME #1",
        ]
    )
    assert _run(source) == "I"


def test_vm_views_are_copies() -> None:
    machine = _Machine("PLEASE .1 <- #1\nDO GIVE UP\nDO GIVE UP", ScriptedIO(""))
    machine.step()
    saved = machine.workspace_snapshot()
    retained = {saved}
    store = machine.state.scalars
    buckets = [{} for _ in range(8)]
    for key, value in store.items():
        buckets[hash(key) & 7][key] = value
    store._buckets = tuple(buckets)
    machine.snapshot = lambda: ("unrelated cycle key",)
    assert machine.workspace_snapshot() == saved
    assert saved in retained
    memory = machine.memory
    memory.append(9)
    assert machine.memory == [1]


@pytest.mark.parametrize(
    "expression",
    # E533 limits mingle by value (manual s9), so '#1$#1'$#1 is legal.
    ["", "'#1", "\"'#65535$#65535'$#1\""],
)
def test_invalid_expressions_raise(expression: str) -> None:
    with pytest.raises(HaltError):
        _expression(expression, {})


def test_inactive_statement_is_skipped() -> None:
    source = "PLEASE .1 <- #0\nDON'T .1 <- #1\nDO READ OUT .1"
    assert _run(source) == "_\n"


@pytest.mark.parametrize(
    ("statement", "stdin"),
    [
        (".1 <- #1#1", ""),
        ("READ OUT #1#1", ""),
        ("WRITE IN .1", "\n"),
        ("WRITE IN .1", "TEN\n"),
        ("RESUME #0", ""),
        ("FORGET #1#1", ""),
        # Manual s7.6: GIVE UP has no gerund.
        ("ABSTAIN FROM GIVING UP", ""),
    ],
)
def test_invalid_statements_raise(statement: str, stdin: str) -> None:
    source = f"PLEASE {statement}\nDO GIVE UP\nDO GIVE UP"
    with pytest.raises(HaltError):
        _run(source, stdin)


def test_forget_discards_next_frames_without_resuming() -> None:
    source = "\n".join(
        [
            "PLEASE DO (10) NEXT",
            "DO READ OUT #1",
            "DO GIVE UP",
            "(10) DO FORGET #1",
            "DO READ OUT #0",
        ]
    )
    assert _run(source) == "_\n"


@pytest.mark.parametrize(
    "source",
    [
        "DO GIVE UP",
        "PLEASE GIVE UP\nPLEASE GIVE UP",
        "PLEASE RESUME #1\nDO GIVE UP\nDO GIVE UP",
    ],
)
def test_politeness_and_stack_errors(source: str) -> None:
    with pytest.raises(HaltError):
        _run(source)


@pytest.mark.parametrize(
    "source",
    [
        # '?.2$#1' sets bit31 (right rotation), overflowing .1 (E275).
        "PLEASE\n.1\n<-\n'\n?\n#1\n$\n.2\n'\nDO\nREAD\nOUT\n.1\nDO\nGIVE\nUP",
        "PLEASE\nDO\n.1 <- '#0 $ #1' DO READ OUT .1 DO GIVE UP",
    ],
)
def test_logical_statements_allow_token_boundary_newlines(source: str) -> None:
    machine = _Machine(source, ScriptedIO(""))
    assert len(machine.lines) == 3
    expected = "III" if "?" in source else "I"
    assert _run(source) == expected


def test_wrapped_labels_next_resume_and_input() -> None:
    source = (
        "PLEASE\nDO\n(10)\nNEXT\nDO\nREAD\nOUT\n.1\nDO\nGIVE\nUP\n"
        "(10)\nDO\nWRITE\nIN\n.1\nDO\nRESUME\n#1"
    )
    assert _run(source, "ONE\n") == "I"


def test_bare_core_lines_remain_separate_statements() -> None:
    source = "PLEASE .1 <- #1\nREAD OUT .1\nGIVE UP"
    assert _run(source) == "I"


@pytest.mark.parametrize("statement", ["RE\nAD OUT #1", ".1 <\n- #1"])
def test_newlines_cannot_split_keyword_or_operator(statement: str) -> None:
    """C-INTERCAL's lexer matches READ{W}OUT and <- whole."""
    with pytest.raises(HaltError):
        _run(f"PLEASE {statement}\nDO GIVE UP\nDO GIVE UP")


@pytest.mark.parametrize(
    "statement", ["READ OUT #1\n2", ".1 <- #1\n2\nDO READ OUT .1", "READ OUT #\n1 2"]
)
def test_numbers_may_span_whitespace_as_in_the_c_lexer(statement: str) -> None:
    """lexer.l: a number is [0-9][ \\t\\n0-9]* and whitespace separates tokens."""
    assert _run(f"PLEASE {statement}\nDO GIVE UP\nDO GIVE UP") == "XII"


@pytest.mark.parametrize(
    ("source", "code"),
    [
        ("DO GIVE UP", "E079"),
        ("PLEASE GIVE UP\nPLEASE GIVE UP", "E099"),
    ],
)
def test_politeness_error_code_names_the_direction(source: str, code: str) -> None:
    with pytest.raises(HaltError, match=code):
        _run(source)


def test_subscript_list_stops_at_the_closing_group_mark() -> None:
    source = "PLEASE ,1 <- #1\nDO ,1 SUB #1 <- #5\nDO READ OUT ',1 SUB #1'\nDO GIVE UP"
    assert _run(source) == "V"


def test_empty_lines_do_not_count_toward_politeness() -> None:
    assert _run("\nPLEASE\n\nREAD OUT #1\n\nDO GIVE UP\nDO GIVE UP\n") == "I"


def test_truncated_group_after_whitespace_is_rejected() -> None:
    with pytest.raises(HaltError, match="incomplete INTERCAL expression"):
        _expression("'\n ", {})


def test_manual_unary_example_and_operand_placement() -> None:
    """Manual s3.4.3: ``#&77`` is 4; the unary sits after the mesh."""
    assert _run("PLEASE READ OUT #&77\nDO GIVE UP\nDO GIVE UP") == "IV"


def test_forget_zero_is_a_no_op() -> None:
    """Only RESUME #0 is an error (manual s4.4.4); FORGET #0 discards nothing."""
    assert _run("PLEASE FORGET #0\nDO READ OUT #1\nDO GIVE UP") == "I"


@pytest.mark.parametrize(
    ("statement", "stdin", "error"),
    [
        # E275: a 32-bit value assigned to a onespot is not masked.
        (".1 <- '#65535$#1'", "", "assignment overflow"),
        # Manual s4.4.7: 65536 into a 16-bit variable is DON'T BYTE OFF.
        ("WRITE IN .1", "SIX FIVE FIVE THREE SIX\n", "input overflow"),
        # E182: a label defined twice.
        ("GIVE UP\n(1) DO GIVE UP\n(1) DO GIVE UP", "", "duplicate"),
        # E129: a NEXT to a missing label.
        ("(2) NEXT", "", "unknown"),
        # Variables and constants run 1..65535 and 0..65535.
        (".0 <- #1", "", "variable number"),
        ("READ OUT .0", "", "variable number"),
        ("(65536) DO GIVE UP", "", "label number"),
        ("WRITE IN .1x", "", "invalid INTERCAL variable"),
        ("READ OUT #65536", "", "out of range"),
        # E533: input above twospot range (4294967296).
        ("WRITE IN :1", "FOUR TWO NINE FOUR NINE SIX SEVEN TWO NINE SIX\n", "E533"),
        # Manual s7.3 and s7.6: these bodies parse as no statement (E000).
        (".1 <- ,1", "", "E000"),
        ("STASH #1", "", "E000"),
        ("WRITE IN .&1", "", "E000"),
        ("WRITE IN #1", "", "E000"),
        ("(1) GIVE UP", "", "E000"),
        ("ABSTAIN #1 (1)", "", "E000"),
        # The page: "operators must be grouped"; a chain is not parsed.
        (".1 <- #2~#3~#2", "", "ungrouped"),
        ("READ OUT #0$'#1'$#1", "", "ungrouped"),
        # E123: the NEXT stack is bounded.
        ("(1) NEXT\n(1) DO (1) NEXT", "", "stack overflow"),
    ],
)
def test_manual_limits_raise(statement: str, stdin: str, error: str) -> None:
    with pytest.raises(HaltError, match=error):
        _run(f"PLEASE {statement}\nDO GIVE UP\nDO GIVE UP", stdin)


def test_the_next_stack_holds_exactly_eighty_entries() -> None:
    """E123 fires on the 81st NEXT: every compiler's hard limit is 80 entries."""
    machine = _Machine("PLEASE (1) NEXT\n(1) DO (1) NEXT\nDO GIVE UP", ScriptedIO(""))

    def drive() -> None:
        while not machine.halted:
            machine.step()

    with pytest.raises(HaltError, match="stack overflow"):
        drive()
    assert len(machine.stack) == 80


def test_values_from_4000_print_an_overbar_line() -> None:
    """Manual s4.4.8: #4000 is IV with overbars; #3999 stays on one line."""
    assert _run("PLEASE READ OUT #4000\nDO READ OUT #3999\nDO GIVE UP") == (
        "__\nIV\nMMMCMXCIX"
    )


def test_roman_digits_five_to_eight_use_the_five_symbol() -> None:
    """Manual s4.4.8: 5-8 are V plus ones, 4 is IV, 9 is IX."""
    source = "PLEASE READ OUT #4\nDO READ OUT #6\nDO READ OUT #9\nDO READ OUT #38\n"
    source += "DO GIVE UP"
    assert _run(source) == "IV\nVI\nIX\nXXXVIII"


def _program(*statements: str, stdin: str = "", rng: FirstDraw | None = None) -> str:
    """Run one statement per line; the caller keeps the politeness ratio."""
    io = ScriptedIO(stdin)
    run("\n".join(statements), io, rng)
    return io.getvalue()


# Wikipedia's INTERCAL article: thirteen Turing Tape elements, no newline.
_HELLO = (
    "DO ,1 <- #13/PLEASE DO ,1 SUB #1 <- #238/DO ,1 SUB #2 <- #108/"
    "DO ,1 SUB #3 <- #112/DO ,1 SUB #4 <- #0/DO ,1 SUB #5 <- #64/"
    "DO ,1 SUB #6 <- #194/DO ,1 SUB #7 <- #48/PLEASE DO ,1 SUB #8 <- #22/"
    "DO ,1 SUB #9 <- #248/DO ,1 SUB #10 <- #168/DO ,1 SUB #11 <- #24/"
    "DO ,1 SUB #12 <- #16/DO ,1 SUB #13 <- #162/PLEASE READ OUT ,1/PLEASE GIVE UP"
)


def test_wikipedia_hello_world_uses_turing_tape_output() -> None:
    assert _program(*_HELLO.split("/")) == "Hello, world!"


def test_turing_tape_input_stores_differences_and_eof_as_256() -> None:
    """Manual s7.7.2: the code minus the previous code mod 256; EOF is 256."""
    out = _program(
        "PLEASE ,1 <- #3",
        "DO WRITE IN ,1",
        "DO READ OUT ,1 SUB #1 + ,1 SUB #2 + ,1 SUB #3",
        stdin="AB",
    )
    assert out == "LXV\nI\nCCLVI"


def test_manual_array_example_reads_nested_subscripts() -> None:
    """Manual s6.3.4's sample program: ;1 SUB #1 .1 ends up 1."""
    assert _program(
        "PLEASE ,1 <- #2",
        "DO .1 <- #2",
        "DO ,1 SUB .1 <- #1",
        "DO ,1 SUB #1 <- ,1 SUB #2",
        "PLEASE ;1 <- #2 BY #2",
        "DO ;1 SUB #1 #2 <- ,1 SUB ,1 SUB .1",
        "DO READ OUT ;1SUB#1.1",
        "DO READ OUT ;1 SUB #1 '#2~#3'",
        "DO GIVE UP",
    ) == ("I\nI")


@pytest.mark.parametrize(
    ("statement", "code"),
    [
        ("DO READ OUT ,1 SUB #3", "E241"),
        ("DO READ OUT ,1 SUB #1 #1", "E241"),
        ("DO WRITE IN ;2", "E241"),
        ("DO ,1 <- #0", "E240"),
    ],
)
def test_array_bounds_and_empty_dimensions_raise(statement: str, code: str) -> None:
    with pytest.raises(HaltError, match=code):
        _program("PLEASE ,1 <- #2", statement, "DO GIVE UP")


def test_mingle_builds_twospot_values() -> None:
    """Manual s6.3.1: 65536 is #0$#256, too big for a onespot (E275)."""
    assert _program("PLEASE :1 <- #0$#256", "DO READ OUT :1", "DO GIVE UP") == (
        "___      \nLXVDXXXVI"
    )
    with pytest.raises(HaltError, match="E275"):
        _program("PLEASE .1 <- #0$#256", "DO GIVE UP", "DO GIVE UP")


@pytest.mark.parametrize(
    ("twospot", "expected"),
    [("ONE THREE ONE ZERO SEVEN ONE", "XXI"), ("THREE ZERO", "X"), ("TWO ONE", "VII")],
)
def test_manual_select_examples(twospot: str, expected: str) -> None:
    """Manual s6.3.2: #21~:1 is 21, 10 or 7 for :1 = 1FFFF hex, 30 or 21.

    The manual's decimal "131061" contradicts its hex 1FFFF (131071).
    """
    out = _program(
        "PLEASE WRITE IN :1", "DO READ OUT #21~:1", "DO GIVE UP", stdin=twospot
    )
    assert out == expected


def test_manual_unary_examples() -> None:
    """Manual s6.3.3: #V26 is 31 and #?26 is 23.

    Its "#&26 is 16" contradicts those two and C-INTERCAL's ick_and16
    (n & rotate-right(n)), which gives 8.
    """
    out = _program("PLEASE READ OUT #&26 + #V26 + ?#26", "DO GIVE UP", "DO GIVE UP")
    assert out == "VIII\nXXXI\nXXIII"


def test_stash_and_retrieve_restore_a_value() -> None:
    out = _program(
        "PLEASE .1 <- #1",
        "DO STASH .1",
        "DO .1 <- #2",
        "PLEASE RETRIEVE .1",
        "DO READ OUT .1",
        "DO GIVE UP",
    )
    assert out == "I"
    with pytest.raises(HaltError, match="E436"):
        _program("PLEASE RETRIEVE .1", "DO GIVE UP", "DO GIVE UP")


def test_ignore_makes_assignments_fail_silently_until_remember() -> None:
    out = _program(
        "PLEASE .1 <- #1",
        "DO IGNORE .1",
        "DO .1 <- #2",
        "DO READ OUT .1",
        "PLEASE REMEMBER .1",
        "DO .1 <- #3",
        "DO READ OUT .1",
        "DO GIVE UP",
    )
    assert out == "I\nIII"


def test_abstain_and_reinstate_by_gerund_and_label() -> None:
    """Manual s7.6: REINSTATE undoes DO NOT; GIVE UP cannot be reinstated."""
    out = _program(
        "PLEASE ABSTAIN FROM CALCULATING",
        "DO .1 <- #5",
        "DO REINSTATE (2)",
        "(1) DON'T GIVE UP",
        "PLEASE REINSTATE (1)",
        "(2) DO NOT READ OUT .1",
        "DO GIVE UP",
    )
    assert out == "_\n"


def test_come_from_takes_control_after_its_label_runs() -> None:
    out = _program(
        "(1) PLEASE READ OUT #1",
        "DO READ OUT #2",
        "DO COME FROM (1)",
        "DO READ OUT #3",
        "DO GIVE UP",
    )
    assert out == "I\nIII"


@pytest.mark.parametrize(("first", "expected"), [(0, "I"), (99, "")])
def test_double_oh_seven_draws_a_percentage(first: int, expected: str) -> None:
    """Manual s5.4: %50 runs when the draw below 100 is under 50."""
    out = _program(
        "PLEASE %50 READ OUT #1", "DO GIVE UP", "DO GIVE UP", rng=FirstDraw(first)
    )
    assert out == expected


def test_syntax_errors_raise_only_when_executed() -> None:
    """Manual s5.3: PLEASE NOTE is an abstained comment; DOUBT runs E000."""
    with pytest.raises(HaltError, match="E000"):
        _program("PLEASE NOTE THIS IS FINE", "DO READ OUT #1", "DOUBT THIS WILL WORK")


def test_millions_print_in_lowercase() -> None:
    """Manual s7.7.1: lowercase multiplies by a million; 4000000 is iv."""
    out = _program(
        "PLEASE WRITE IN :1",
        "DO READ OUT :1",
        "DO GIVE UP",
        stdin="FOUR ZERO ZERO ZERO ZERO ZERO ZERO",
    )
    assert out == "iv"


def test_write_in_an_array_element() -> None:
    out = _program(
        "PLEASE ,1 <- #2",
        "DO WRITE IN ,1 SUB #2",
        "DO READ OUT ,1 SUB #2",
        stdin="SEVEN",
    )
    assert out == "VII"


def test_once_and_again_self_abstain_and_self_reinstate() -> None:
    """Manual s5.5, over two passes of TRY AGAIN (s7.9)."""
    out = _program(
        "DO NOT READ OUT #1 ONCE",
        "PLEASE READ OUT #2 ONCE",
        "DO READ OUT #3 AGAIN",
        "DON'T READ OUT #4 AGAIN",
        "PLEASE DON'T GIVE UP ONCE",
        "DO TRY AGAIN",
    )
    assert out == "II\nIII\nI\nIII"


def test_computed_abstain_needs_as_many_reinstates() -> None:
    """Manual s7.6: ABSTAIN #2 double-abstains; one REINSTATE is not enough."""
    out = _program(
        "PLEASE ABSTAIN #2 FROM READING OUT",
        "DO REINSTATE READING OUT",
        "DO READ OUT #1",
        "DO GIVE UP",
    )
    assert out == ""


def test_computed_abstain_is_undone_by_exactly_as_many_reinstates() -> None:
    out = _program(
        "PLEASE ABSTAIN #2 FROM (1)",
        "DO REINSTATE (1)",
        "DO REINSTATE (1)",
        "(1) DO READ OUT #1",
        "DO GIVE UP",
    )
    assert out == "I"


def test_plain_abstain_does_not_stack() -> None:
    """Manual s7.6: a plain ABSTAIN of an abstained statement changes nothing."""
    out = _program(
        "PLEASE ABSTAIN FROM (1)",
        "DO ABSTAIN FROM (1)",
        "DO REINSTATE (1)",
        "(1) DO READ OUT #1",
        "DO GIVE UP",
    )
    assert out == "I"


@pytest.mark.parametrize("write", [",1 <- #3", ",1 SUB #1 <- #6"])
def test_an_ignored_array_keeps_its_shape_and_elements(write: str) -> None:
    out = _program(
        "PLEASE ,1 <- #1",
        "DO ,1 SUB #1 <- #5",
        "DO IGNORE ,1",
        f"DO {write}",
        "PLEASE READ OUT ,1 SUB #1",
        "DO GIVE UP",
    )
    assert out == "V"


def test_write_in_reads_one_line_per_item() -> None:
    out = _program(
        "PLEASE WRITE IN .1 + .2", "DO READ OUT .2", "DO GIVE UP", stdin="ONE\nTWO\n"
    )
    assert out == "II"


@pytest.mark.parametrize(
    ("source", "stdin", "error", "output", "reads", "control"),
    [
        ("WRITE IN .1 + .2", "ONE\nTEN\n", "E579", "", 2, "I"),
        ("READ OUT #1 + ,1", "", "E241", "I", 0, "I\nII"),
        ("%50 READ OUT #1 + ,1", "", "E241", "I", 0, "I\nII"),
    ],
)
def test_retries_keep_the_original_intercal_fault(
    source: str, stdin: str, error: str, output: str, reads: int, control: str
) -> None:
    api = Language("INTERCAL")
    program = f"PLEASE {source}\nDO {'READ OUT .1' if reads else 'GIVE UP'}\nDO GIVE UP"
    valid = program.replace(",1", "#2")
    result = api.run(valid, stdin=stdin.replace("TEN", "TWO"), seed=1).unwrap()
    assert (result.output, result.input_position, result.input_reads) == (
        control,
        len(stdin),
        reads,
    )

    debugger = api.make_debugger(program, stdin=stdin, seed=1)
    initial = debugger.snapshot()
    observed = ExecutionResult(output, len(stdin), reads, 0, steps=0)
    with pytest.raises(HaltError, match=error) as first:
        debugger.step()
    faulted = debugger.snapshot()
    assert initial != faulted
    with pytest.raises(HaltError, match=error) as retry:
        debugger.run()
    assert debugger.snapshot() == faulted
    assert debugger.ip == 0
    assert first.value.observation == retry.value.observation == observed
    assert debugger.output == output
    with pytest.raises(HaltError, match=error):
        run_until_halt_or_all_branches_cycle(debugger.vm)
    assert debugger.snapshot() == faulted


def test_only_a_tail_array_element_overflows_at_sixteen_bits() -> None:
    """Manual s4.3: tail elements are 16-bit (E275), hybrid elements 32-bit."""
    with pytest.raises(HaltError, match="E275"):
        _program("PLEASE ,1 <- #1", "DO ,1 SUB #1 <- '#65535$#1'", "DO GIVE UP")
    assert (
        _program("PLEASE ;1 <- #1", "DO ;1 SUB #1 <- '#65535$#1'", "DO GIVE UP") == ""
    )


def test_retrieve_restores_an_array_but_not_an_ignored_scalar() -> None:
    """Manual s7.4: C-INTERCAL treats a retrieval like an assignment."""
    statements = (
        "PLEASE ,1 <- #1",
        "DO ,1 SUB #1 <- #5",
        "DO .1 <- #7",
        "DO STASH ,1 + .1",
        "PLEASE .1 <- #8",
        "DO IGNORE .1",
        "DO ,1 <- #2",
        "PLEASE RETRIEVE ,1 + .1",
        "DO READ OUT ,1 SUB #1 + .1",
        "DO GIVE UP",
    )
    machine = _Machine("\n".join(statements), ScriptedIO())
    machine.snapshot = lambda: ("unrelated cycle key",)
    retained = {machine.workspace_snapshot()}
    for index in range(len(statements)):
        machine.step()
        captured = machine.workspace_snapshot()
        assert all(saved in retained for saved in tuple(retained))
        retained.add(captured)
        if index == 3:
            components = dict(
                zip(captured.model.components, captured.parts, strict=True)
            )
            array = ((1,), frozenset({(0, 5)}))
            assert components["arrays"] == frozenset({((",", 1), *array)})
            assert components["stashes"] == frozenset(
                {((",", 1), (array,)), ((".", 1), (7,))}
            )
    assert machine.halted
    assert machine.io.getvalue() == "V\nVIII"


@pytest.mark.parametrize(
    "source",
    [
        # NEXT FROM saves the place after (1); RESUME returns there.
        "(1) PLEASE READ OUT #1/DO GIVE UP/DO NEXT FROM (1)/DO READ OUT #3/"
        "DO RESUME #1",
        # Computed COME FROM: '#1$#0' is 2.
        "(2) PLEASE READ OUT #1/DO GIVE UP/DO COME FROM '#1$#0'/DO READ OUT #3/"
        "DO GIVE UP",
        # Gerund COME FROM; ONCE stops it firing a second time.
        "PLEASE READ OUT #1/DO GIVE UP/DO COME FROM READING OUT + WRITING IN ONCE/"
        "DO READ OUT #3/DO GIVE UP",
    ],
)
def test_next_from_computed_and_gerund_come_from(source: str) -> None:
    assert _program(*source.split("/")) == "I\nIII"


@pytest.mark.parametrize(
    ("source", "code"),
    [
        ("PLEASE COME FROM (9)/DO GIVE UP/DO GIVE UP", "E444"),
        ("(1) PLEASE GIVE UP/DO COME FROM (1)/DO COME FROM (1)", "E555"),
        ("PLEASE TRY AGAIN/DO GIVE UP/DO GIVE UP", "E993"),
        # Two computed COME FROMs fire together only at run time.
        ("(1) PLEASE .1 <- #1/DO COME FROM #1/DO COME FROM #1", "E555"),
    ],
)
def test_come_from_and_try_again_errors(source: str, code: str) -> None:
    with pytest.raises(HaltError, match=code):
        _program(*source.split("/"))


@pytest.mark.parametrize(("last", "halts"), [("GIVE UP", True), (".1 <- #2", False)])
def test_branch_search_explores_both_chance_outcomes(last: str, *, halts: bool) -> None:
    """A %30 statement that a COME FROM loops on halts only if it gives up."""
    source = f"PLEASE ,1 <- #1\nDO STASH ,1 + .1\nDO COME FROM (2)\n(2) DO %30 {last}"
    machine = _Machine(source, ScriptedIO(""))
    assert run_until_halt_or_all_branches_cycle(machine) is halts


def test_branch_search_cannot_fork_input() -> None:
    machine = _Machine("PLEASE WRITE IN .1\nDO GIVE UP\nDO GIVE UP", ScriptedIO(""))
    assert machine.branching_successors(machine.branching_snapshot(), 10) is None

    class _NoDraw:
        def __init__(self) -> None:
            self.calls: list[int] = []

        def randbelow(self, upper: int) -> int:
            self.calls.append(upper)
            raise AssertionError("branch enumeration consumed its provider")

    source = "(1) PLEASE %50 .1 <- #1\nDO GIVE UP\nDO %50 COME FROM (1)\nDO GIVE UP"
    io = ScriptedIO("")
    provider = _NoDraw()
    branching = _Machine(source, io, provider)
    saved = branching.snapshot()
    for limit in (0, 1, 2, 3):
        assert branching.branching_successors(saved, limit) is None
        assert branching.snapshot() == saved
    successors = branching.branching_successors(saved, 4)
    assert successors is not None
    assert len(successors) == 4
    assert {(state[0], state[1]) for state in successors} == {
        (1, ()),
        (2, ()),
        (1, (((".", 1), 1),)),
        (2, (((".", 1), 1),)),
    }
    with pytest.raises(TimeoutError, match="outcome budget") as caught:
        run_until_halt_or_all_branches_cycle(branching, limit=2)
    assert "cannot be safely forked" in str(caught.value)
    assert "increase the branch limit" in caught.value.__notes__[0]
    assert run_until_halt_or_all_branches_cycle(branching, limit=16)
    assert branching.snapshot() == saved
    assert provider.calls == []
    assert (io.getvalue(), io.position(), io.reads, io.past_end) == ("", 0, 0, 0)
    with pytest.raises(AssertionError, match="consumed its provider"):
        branching.step()
    assert provider.calls == [100]
    assert branching.snapshot() == saved
    assert (io.getvalue(), io.position(), io.reads, io.past_end) == ("", 0, 0, 0)

    halted = _Machine("PLEASE GIVE UP\nDO GIVE UP\nDO GIVE UP", ScriptedIO(), provider)
    halted.step()
    boundary = halted.snapshot()
    assert halted.halted
    assert halted.branching_successors(boundary, 0) is None
    assert halted.branching_successors(boundary, 1) == (boundary,)
    assert halted.snapshot() == boundary
    assert provider.calls == [100]


def test_c_intercal_test2_multiplies_with_its_library_copy() -> None:
    """C-INTERCAL's pit/tests/test2.i (gitlab.com/esr/intercal, GPL-2.0+).

    Its library copy splits ``#`` from ``0`` across a line; test2.chk is XXXV.
    """
    path = ROOT / "src/esolangs/languages/intercal/tests" / "intercal_test2.i"
    assert _run(path.read_text(encoding="utf-8"), "FIVE\nSEVEN\n") == "XXXV"


@pytest.mark.parametrize(
    ("words", "out"), [("BAT BI", "XII"), ("NULI EKA", "I"), ('J\\"OL', "VIII")]
)
def test_digits_in_the_manuals_other_languages_are_read(words: str, out: str) -> None:
    # Basque, Georgian + Sanskrit, Volapuk (TeX spelling); C-INTERCAL's numerals.c.
    source = "PLEASE WRITE IN .1\nDO READ OUT .1\nDO GIVE UP"
    assert _run(source, words + "\n") == out


def test_a_label_after_the_coming_from_gerund_starts_a_statement() -> None:
    # Was one statement, ABSTAIN FROM COMING FROM (1), and E000.
    assert (
        _program("PLEASE ABSTAIN FROM COMING FROM", "(1) DO READ OUT #1", "DO GIVE UP")
        == "I"
    )


@pytest.mark.parametrize("target", ["(1)", "COMING FROM"])
def test_a_come_from_finishing_fires_what_comes_from_it(target: str) -> None:
    """The manual: DO COME FROM COMING FROM is an infinite loop; so is (1)'s."""
    source = f"(1) PLEASE COME FROM {target}\nDO GIVE UP\nDO GIVE UP"
    assert (
        run_until_halt_or_all_branches_cycle(_Machine(source, ScriptedIO(""))) is False
    )


class TestPureTransition:
    """``_advance`` is a function of its arguments, and only of them."""

    def test_same_state_and_draws_give_the_same_result(self) -> None:
        machine = _Machine("PLEASE READ OUT #1\nDO GIVE UP\nDO GIVE UP", ScriptedIO(""))
        program = machine._program
        state = machine.state
        assert _advance(state, program, (), ()) == _advance(state, program, (), ())

    def test_the_transition_leaves_its_arguments_unchanged(self) -> None:
        machine = _Machine("PLEASE READ OUT #1\nDO GIVE UP\nDO GIVE UP", ScriptedIO(""))
        program = machine._program
        state = machine.state
        scalars = dict(state.scalars)
        _advance(state, program, (), ())
        assert machine.state == state
        assert dict(state.scalars) == scalars

    def test_the_transition_reports_output_instead_of_printing(self) -> None:
        """No port is reachable from ``_advance``: ``READ OUT`` is a value."""
        machine = _Machine("PLEASE READ OUT #1\nDO GIVE UP\nDO GIVE UP", ScriptedIO(""))
        program = machine._program
        _state, effects, _used = _advance(machine.state, program, (), ())
        assert effects == ("I",)

    def test_a_chance_qualifier_asks_for_a_draw_rather_than_drawing(self) -> None:
        machine = _Machine(
            "PLEASE DO %30 GIVE UP\nDO GIVE UP\nDO GIVE UP", ScriptedIO("")
        )
        program = machine._program
        with pytest.raises(_NeedDraw):
            _advance(machine.state, program, (), ())

    def test_an_unfed_read_asks_for_input_rather_than_reading(self) -> None:
        machine = _Machine("PLEASE WRITE IN .1\nDO GIVE UP\nDO GIVE UP", ScriptedIO(""))
        program = machine._program
        with pytest.raises(_NeedInput):
            _advance(machine.state, program, (), ())

    def test_a_read_comes_from_the_explicit_input(self) -> None:
        machine = _Machine("PLEASE WRITE IN .1\nDO GIVE UP\nDO GIVE UP", ScriptedIO(""))
        program = machine._program
        state, _effects, _used = _advance(machine.state, program, (), ("ONE\n",))
        assert state.scalars[(".", 1)] == 1

    def test_a_draw_request_carries_the_output_prefix(self) -> None:
        """A READ OUT that fires a ``%`` COME FROM draws after it prints."""
        source = (
            "PLEASE ,1 <- #1\n"
            "DO STASH ,1 + .1\n"
            "DO %30 COME FROM (2)\n"
            "(2) DO READ OUT #1"
        )
        machine = _Machine(source, ScriptedIO(""))
        program = machine._program
        for _ in range(3):
            machine.step()
        with pytest.raises(_NeedDraw) as caught:
            _advance(machine.state, program, (), ())
        assert caught.value.effects == ("I",)


class _StopRun(Exception):  # noqa: N818 - a test sentinel
    """Stops a run at its first draw so the prefix can be inspected."""


class _DrawRecorder:
    """Records the output written before each draw, then stops the run."""

    def __init__(self, io: ScriptedIO) -> None:
        self.io = io
        self.before: list[str] = []

    def randbelow(self, _upper: int) -> int:
        self.before.append(self.io.getvalue())
        raise _StopRun


def _step_until_stopped(machine: _Machine) -> None:
    """Step ``machine`` until its recorder raises to stop the run."""
    while not machine.halted:
        machine.step()


def test_output_before_a_draw_is_flushed(monkeypatch) -> None:
    """The shell writes the READ OUT text before it services the draw."""
    source = (
        "PLEASE ,1 <- #1\nDO STASH ,1 + .1\nDO %30 COME FROM (2)\n(2) DO READ OUT #1"
    )
    io = ScriptedIO("")
    recorder = _DrawRecorder(io)
    machine = _Machine(source, io, recorder)
    with pytest.raises(_StopRun):
        _step_until_stopped(machine)
    assert recorder.before == ["I"]

    source = "PLEASE %50 .1 <- #7\nDO READ OUT .1\nDO GIVE UP"

    rng, before, options, factory = rng_factory(prepare_machine, source)
    options.clear()
    first, second = factory(ScriptedIO()), factory(ScriptedIO())
    assert first is not second
    assert first._rng is second._rng is rng
    assert rng._random.getstate() == before
    initial = second.snapshot()
    first.step()
    assert rng._random.getstate() != before
    assert first.memory == [7]
    assert second.memory == second.stack == []
    assert second.snapshot() == initial
    reject_rng_options(prepare_machine, [], "text source", "")

    from esolangs.languages.intercal import interpreter
    from tests.support.prepared_support import check_random_plan_reuse

    assignment = "%1 .1 <- #7\n"
    source = ("PLEASE " + assignment + ("DO " + assignment) * 3) * 2
    source += "DO READ OUT .1\nDO GIVE UP"
    check_random_plan_reuse(
        "INTERCAL", source, interpreter, "_prepare_source", monkeypatch
    )


def test_suspended_statement_forks_only_its_remaining_draws() -> None:
    source = "(1) PLEASE %50 READ OUT #1\nDO GIVE UP\nDO %50 COME FROM (1)\nDO GIVE UP"
    provided = iter((0, None, 99))
    seen = []

    class Draws:
        def randbelow(self, upper: int) -> int:
            assert upper == 100
            seen.append(io.getvalue())
            value = next(provided)
            if value is None:
                raise _StopRun
            return value

    io = ScriptedIO("")
    machine = _Machine(source, io, Draws())
    boundary = machine.branching_snapshot()
    assert machine.branching_successors(boundary, 2) is None
    with pytest.raises(_StopRun):
        machine.step()
    suspended = machine.branching_snapshot()
    workspace = machine.workspace_snapshot()
    assert workspace.parts[0] == WorkspaceVariant("pending_statement", (0, (0,), (), 1))
    assert machine.branching_successors(suspended, 1) is None
    successors = machine.branching_successors(suspended, 2)
    assert successors is not None
    assert {state[0] for state in successors} == {1, 2}
    assert all(len(state) == len(boundary) and state[-1] == 0 for state in successors)
    assert machine.branching_snapshot() == suspended
    assert seen == ["", "I"]

    machine.step()
    assert machine.ip == 1
    assert machine.snapshot() in successors
    assert machine.workspace_snapshot().parts[0] == 1
    assert workspace.parts[0] == WorkspaceVariant("pending_statement", (0, (0,), (), 1))
    assert io.getvalue() == "I"
    assert seen == ["", "I", "I"]


def test_a_partial_fault_flush_resumes_at_the_unaccepted_output(monkeypatch) -> None:
    assert_rejected_output_retry(
        "INTERCAL",
        "PLEASE .1 <- #4\nDO READ OUT .1\nDO GIVE UP",
        "IV",
        "IV",
        prefix=1,
        unchanged_if_unwritten=True,
        following_writes=(),
        monkeypatch=monkeypatch,
        pending_snapshot=lambda accepted: ((), (), (0, accepted)),
    )

    class InterruptOutput(ScriptedIO):
        def print_str(self, text: str) -> None:
            if self.getvalue() == "I" and not failed:
                failed.append(text)
                super().print_str(text[:1])
                raise _StopRun
            super().print_str(text)

    failed: list[str] = []
    io = InterruptOutput()
    machine = _Machine("PLEASE READ OUT #1 + #2 + ,1\nDO GIVE UP\nDO GIVE UP", io)
    with pytest.raises(_StopRun):
        machine.step()
    assert io.getvalue() == "I\n"
    assert failed == ["\nII"]
    assert machine.snapshot()[-1] == ((), (), (1, 1))
    for _ in range(2):
        with pytest.raises(HaltError, match="E241"):
            machine.step()
        assert io.getvalue() == "I\nII"
        assert machine.ip == 0


def test_a_failed_read_retries_only_the_missing_input() -> None:
    class InterruptInput(ScriptedIO):
        def _read(self, prompt: str) -> str:
            if self.reads == 1 and not interrupted:
                interrupted.append(self.position())
                raise _StopRun
            return super()._read(prompt)

    interrupted: list[int] = []
    io = InterruptInput("ONE\nTWO\n")
    source = "PLEASE WRITE IN .1 + .2\nDO READ OUT .1 + .2\nDO GIVE UP"
    machine = _Machine(source, io)
    with pytest.raises(_StopRun):
        machine.step()
    assert machine.ip == 0
    assert interrupted == [4]
    assert machine.branching_successors(machine.branching_snapshot(), 2) is None
    assert (io.reads, io.past_end, io.position()) == (1, 0, 4)

    assert machine.workspace_snapshot().parts[0] == WorkspaceVariant(
        "pending_statement", (0, (), ("ONE",), 0)
    )
    machine.step()
    assert machine.workspace_snapshot().parts[0] == 1
    machine.step()
    machine.step()
    assert machine.halted
    assert io.getvalue() == "I\nII"
    assert (io.reads, io.past_end, io.position()) == (2, 0, 8)


@pytest.mark.medium
def test_branch_search_keeps_clean_qualified_statement_outcomes() -> None:
    _check_wide_chance()
    api = Language("INTERCAL")
    source = "PLEASE DO %0 WRITE IN .1\nDO .2 <- #7\nDO GIVE UP"
    assert api.run(source, limits=ExecutionLimits(max_steps=3)).unwrap().steps == 3
    for proof in (run_until_halt_or_all_branches_cycle, run_until_halt_or_cycle):
        vm = api.make_vm(source)
        assert proof(vm, limit=4) is True
        with pytest.raises(TimeoutError, match="needs input"):
            proof(api.make_vm(source.replace("%0 ", "")), limit=4)

    for command, error in (
        ("WRITE IN .1", InputExhaustedError),
        ("RESUME #1", HaltError),
    ):
        source = f"PLEASE DO %50 {command}\nDO .2 <- #7\nDO GIVE UP"
        limits = ExecutionLimits(max_steps=3)
        assert api.run(source, seed=5, limits=limits).unwrap().steps == 3
        with pytest.raises(error):
            api.run(source, seed=0, limits=limits).unwrap()
        vm = api.make_vm(source, seed=0)
        saved = vm.snapshot()
        assert run_until_halt_or_all_branches_cycle(vm, limit=4) is True
        assert vm.snapshot() == saved


def _check_wide_chance() -> None:
    api = Language("INTERCAL")
    previous = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(640)
        limits = ExecutionLimits(max_steps=3)
        for chance in (
            "100",
            "0 " * 641 + "100",
            "\u0660" * 641 + "\u0661\u0660\u0660",
            "9" * 641,
        ):
            source = f"PLEASE .1 <- #4\nDO READ OUT .1\nDO %{chance} GIVE UP"
            plan = api.prepare(source)
            for result, steps in (
                (api.run(source, seed=1).unwrap(), None),
                (plan.run(limits=limits, seed=1).unwrap(), 3),
                (plan.run(limits=limits, seed=1, isolated=True).unwrap(), 3),
            ):
                assert result.output == "IV"
                assert result.steps == steps
    finally:
        sys.set_int_max_str_digits(previous)


def test_deep_select_groups() -> None:
    # 2 ~ (3 ~ 2) gives zero, and (2 ~ 3) ~ 2 one; then 2000 groups deep.
    for first, shown in (("#2~'#3~#2'", "_\n"), ("'#2~#3'~#2", "I")):
        expression = first
        for depth in range(2000):
            mark = "\"'"[depth % 2]
            expression = f"{mark}{expression}{mark}~#65535"
        source = f"DO .1 <- {expression}\nPLEASE READ OUT .1\nDO GIVE UP"
        assert _run(source) == shown


def test_deep_unary_chain_applies_innermost_operator_first() -> None:
    # XOR first leaves set bits for OR to spread. XOR last clears all ones.
    expression = "V " * 2000 + "?#1~#1"
    assert _run(f"DO .1 <- {expression}\nPLEASE READ OUT .1\nDO GIVE UP") == "I"


def test_deep_groups_with_and_without_operators() -> None:
    marks = "'\"" * 750
    for suffix in ("", "~#1"):
        expr = marks + "#1" + "".join(suffix + mark for mark in reversed(marks))
        assert _run(f"PLEASE .1 <- {expr}\nDO READ OUT .1\nDO GIVE UP") == "I"
