"""Tests for the Q-BAL interpreter, against the specification's examples."""

import sys

import pytest

import esolangs
from esolangs import Language
from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.q_bal.generator import _packed
from esolangs.languages.q_bal.interpreter import _Machine, run
from esolangs.languages.q_bal.tests import q_bal_model as model
from esolangs.languages.q_bal.walk import walked
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model
from tests.support.generator_support import evaluate_generated

_STRINGS = (
    "QQ x\nQ y\ny = 'in\n*$y -> x\n; - 3\\(#y != 0) -> ;\n"
    "$x -> 'out\n; - 2\\(#x != 0) -> ;\n; ->"
)
_SQUARE = "F square\n Q x\n *in -> x\n x \\ in -> x\n x -> out\nF\n"


def _out(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


def test_the_specifications_examples() -> None:
    dump = "x -> out\n" * 3 + "y -> out\n" * 3
    assert _out("Q x = {1,2,3}\nQ y = {4,5,6}\nx -> y\ny -> x\n" + dump) == (
        "2\n3\n4\n5\n6\n1\n"
    )
    assert _out("Q x = {1,2,3}\nQ y = {4,6}\ny = x\ny -> out\n" + "x -> out\n" * 3) == (
        "1\n1\n2\n3\n"
    )
    assert _out("Q x\nin -> x\nx + 1 -> x\nx -> out", "41\n") == "42\n"
    # "will get input repeatedly until the number 0 is entered"
    assert _out("Q x\nin -> x\n; - 2 \\ (x != 0) -> ;\n9 -> out", "3\n5\n0\n") == "9\n"
    assert _out("Q x\nx = 'in\n'out = x", "hi there\n") == "hi there\n"
    assert _out("Q x\nx = 'in\n'out = x", "A\r\r\n") == "A\r\n"
    assert _out(_SQUARE + "7 -> square\nsquare -> out") == "49\n"


def test_the_queue_of_queues_program_echoes_lines_then_a_blank() -> None:
    assert _out(_STRINGS, "hello\nworld\n\n") == "hello\nworld\n\n"


def test_end_statement_skips_lines_and_can_be_reset() -> None:
    source = ".P ;+2 -> ;\n1 -> out\n2 -> out\n.P ;+1 -> ;\n3 -> out\n4 -> out"
    assert _out(source) == "1\n3\n4\n"


def test_function_end_statement_is_local() -> None:
    source = "F f\n.P ;+2 -> ;\n1 -> :out\n2 -> :out\n3 -> :out\nF\n-> f\n4 -> out"
    assert _out(source) == "1\n3\n4\n"


def test_custom_end_statement_runs_after_a_function_returns() -> None:
    # The body resolves before the custom end statement inspects the result.
    source = "F f\n1 -> out\nF\n.P ;+f -> ;\n-> f\n.P ;+1 -> ;\n2 -> out"
    assert _out(source) == "2\n"


def test_end_statement_does_not_repeat_line_on_input_error() -> None:
    machine = _Machine(".P in -> ;\n1 -> out\n2 -> out", io := ScriptedIO())
    machine.step()
    assert io.getvalue() == "1\n"
    for _ in range(2):
        with pytest.raises(EOFError):
            machine.step()
        assert io.getvalue() == "1\n"


def test_a_label_saves_and_restores_the_program_counter() -> None:
    code = "Q LABEL\nQ n = {3}\nLABEL = ;\n*n -> out\nn - 1 -> n\nQ c\n*n -> c\n"
    loop = "; = LABEL\n"
    # Line 9 jumps back to line 4 while n is nonzero, else skips line 9.
    assert _out(code + "; + (c == 0) -> ;\n" + loop) == "3\n2\n1\n"


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("7 - 2 + 1 -> out", "4\n"),  # "^ \\ / | + -": + binds tighter than -
        ("8 / 2 \\ 2 -> out", "2\n"),  # \ binds tighter than /
        ("0 - 7 / 2 -> out", "-3\n"),  # truncates toward zero
    ],
)
def test_operator_precedence_follows_the_listed_order(code: str, expected: str) -> None:
    assert _out(code) == expected


def test_function_assignment_copies_all_three_queues() -> None:
    source = (
        "F f\nin + 1 -> out\nF\nF g\n99 -> out\nF\n"
        "40 -> &f\n7 -> @f\n2 -> &g\n3 -> @g\ng = f\ng = g\n"
        "-> g\ng -> out\ng -> out\n-> f\nf -> out\nf -> out"
    )
    assert _out(source) == "7\n41\n7\n41\n"


def test_function_assignment_changes_later_calls() -> None:
    source = "F f\n2 -> :out\nF\nF g\n:g = :f\n1 -> :out\nF\n-> g\n-> g"
    assert _out(source) == "1\n2\n"


@pytest.mark.parametrize("assignment", ["f = q", "q = f", "f = {1}"])
def test_function_assignment_requires_matching_types(assignment: str) -> None:
    with pytest.raises(HaltError, match="assigned"):
        _out("F f\nF\nQ q\n" + assignment)


def test_instruction_queue_append_and_nested_statements() -> None:
    source = "F f\n5 -> :out\nF\n[[7 -> :out] -> code] -> ~f\n-> f\n"
    assert _out(source) == "5\n7\n"


def test_function_copy_keeps_independent_instruction_queues() -> None:
    source = (
        "F f\n1 -> :out\nF\nF g\n2 -> :out\nF\n"
        "[3 -> :out] -> ~f\ng = f\n"
        "~f = [4 -> :out]\n-> f\n-> g"
    )
    assert _out(source) == "4\n1\n3\n"


def test_main_code_and_instruction_queue_move() -> None:
    source = "F f\n2 -> out\nF\n~f -> code\n#~f -> out"
    assert _out(source) == "0\n2\n"


def test_instruction_queue_rejects_numeric_items_and_arithmetic() -> None:
    for source in ("1 -> code", "[1 -> out] + 1 -> out", "Q q\n[1 -> out] -> q"):
        with pytest.raises(HaltError):
            _out(source)


def test_null_queues_and_override_prefixes() -> None:
    assert _out("Q x = {5}\nx ->\nx -> out") == ""  # an empty bare source moves nothing
    deferred = "F f\nin -> :out\nF\n"  # inside f, out is its output queue
    assert _out(deferred + "1 -> &f\n0 -> out\n-> f") == "0\n1\n"
    assert _out(deferred + "1 -> f\n0 -> out") == "1\n0\n"
    assert _out("Q x = {1,2}\n#x -> out\n*x -> out\nx =\n#x -> out") == "2\n1\n0\n"
    # A literal is a queue: attaching one attaches its top.
    assert _out("Q x\n{7,8} -> x\n#x -> out\nx -> out") == "1\n7\n"
    assert _out("Q x = {1,2}\nQ y = {3}\n$x -> y\n#x -> out\n" + "y -> out\n" * 3) == (
        "0\n3\n1\n2\n"
    )


def test_two_program_counters_interleave() -> None:
    code = "100 -> ;\n1 -> out\n2 -> out\n3 -> out\n4 -> out\n5 -> out"
    # ; = {100, 2}: the top is past the end, which halts.
    assert _out(code) == ""
    # ; = {4, 2}: lines 4, 2, 5, 3, then 6 drops one counter; 5 and 6 remain.
    code = "4 -> ;\n0 -> out\n0 -> out\n1 -> out\n2 -> out\n; ->"
    assert _out(code) == "1\n0\n2\n0\n2\n"


def test_a_function_returns_and_can_end_the_program() -> None:
    code = "F stop\n:; ->\n5 -> out\nF\n-> stop\n9 -> out"
    assert _out(code) == ""
    code = "F f\n; ->\n5 -> out\nF\n-> f\n9 -> out"
    assert _out(code) == "9\n"


def test_integers_ignore_pythons_decimal_limit() -> None:
    language = Language("Q-BAL")
    number = "1" + "0" * 1000
    previous = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(640)
        assert language.run(f"{number} -> out").unwrap().output == number + "\n"
        assert (
            language.run(f"Q x = {{{number}}}\nx -> out").unwrap().output
            == number + "\n"
        )
        assert (
            language.run("in -> out", stdin=f"-{number}\n").unwrap().output
            == f"-{number}\n"
        )
        assert language.run("10 ^ 1000 -> out").unwrap().output == number + "\n"
        with pytest.raises(HaltError, match="divides by zero"):
            language.run(f"{number} / 0 -> out").unwrap()
        with pytest.raises(ProgramError, match="literal queue holds numbers"):
            language.run("Q x = {²}").unwrap()

        table = "0" * (2**14 - 1) + "1"
        artifact = language.generate(table)
        assert artifact.evaluate([0] * 14).answer == "0"
        assert artifact.evaluate([1] * 14).answer == "1"
    finally:
        sys.set_int_max_str_digits(previous)


def test_output_retry_uses_the_same_number() -> None:
    class InterruptedOutput(ScriptedIO):
        def print_str(self, text: str) -> None:
            if not self.getvalue():
                super().print_str(text[:1])
                raise HaltError("output interrupted")
            super().print_str(text)

    for source, stdin, setup_steps, reads in (
        ("in -> out", "123\n456\n", 0, 1),
        ("Q x = {123,456}\nx -> out", "", 1, 0),
    ):
        io = InterruptedOutput(stdin)
        machine = _Machine(source, io)
        for _ in range(setup_steps):
            machine.step()
        with pytest.raises(HaltError, match="output interrupted"):
            machine.step()
        assert (io.getvalue(), io.reads) == ("1", reads)
        machine.step()
        assert machine.halted
        assert (io.getvalue(), io.reads) == ("123\n", reads)


@pytest.mark.parametrize(
    ("code", "error"),
    [
        (".M ONE 1", ProgramError),  # directives are never exercised
        ("Q x\nF", ProgramError),  # a lone F with no open block
        ("F f\nF g\nF\nF\n-> f\n-> g", HaltError),  # g is local to f's call
    ],
)
def test_errors(code: str, error: type[Exception]) -> None:
    with pytest.raises(error):
        _out(code)


@pytest.mark.parametrize(
    ("code", "stdin", "output"),
    [
        # "0 -> ;" "will reset program execution to the beginning".
        ("1 -> out\n0 -> ;", "", "1\n"),
        ("1 -> out\n0 -> ;\n2 -> out", "", "1\n2\n1\n"),
        # "F func_name" declares a function; a body needs its closing F.
        ("F f\n9 -> out", "", "9\n"),
        ("F f\n1 -> out\nF g\n2 -> out\nF\n7 -> g\ng -> out", "", "1\n2\n"),
        # "Any statement valid outside a function is valid inside a function";
        # a lone F closes the nearest open block, and a nested one is local.
        ("F f\nF g\n5 -> :out\nF\n-> g\n6 -> :out\nF\n-> f\n-> f", "", "5\n6\n" * 2),
        # The GCD rule's "excess is put onto the top of the queue".
        ("QQ x\nQ y = {1}\n*$y -> x\nx -> out", "", "1\n"),
        ("QQ x\n5 -> x\n{6} -> x\nx \\ 2 -> out\nQ y = x\ny -> out", "", "10\n6\n"),
        ("QQ x = {1,2}\n'out = x", "", "\x01\x02\n"),
        ("QQ x\nQ y = {7}\nx = y\n$x -> y\ny -> out\ny -> out", "", "7\n7\n"),
    ],
)
def test_the_pages_readings(code: str, stdin: str, output: str) -> None:
    assert _out(code, stdin) == output


def test_a_comparison_shifts_by_a_signed_sum() -> None:
    """The second operand's inputs weigh less than nothing and are negated."""
    table = "".join("01"[row >> 4 < row & 15] for row in range(256))
    source = Language("Q-BAL").generate(table).source
    assert len(source) == 68
    assert "(1-in)" in source
    assert evaluate_generated("Q-BAL", table) == table


@pytest.mark.parametrize("n", [1, 2, 3])
def test_walks_answer_every_row(n: int) -> None:
    """One step's line is queued an input."""
    for value in range(1 << (1 << n)):
        table = f"{value:0{1 << n}b}"
        code = walked(table)
        assert code is not None
        for row in range(1 << n):
            assert _out(code, "\n".join(f"{row:0{n}b}") + "\n").strip() == table[row]


def test_walks_grow_by_a_line_number_an_input() -> None:
    for rule, sizes in (
        (lambda row: row & row >> 1 > 0, (58, 66)),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, (65, 73)),
    ):
        for n, size in zip((8, 12), sizes, strict=True):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            assert len(esolangs.generate("Q-BAL", table).source) == size


def test_the_string_table_answers_every_row() -> None:
    """All 64 values of a character, and the last one short of six rows."""
    table = "".join(f"{value:06b}" for value in range(64)).ljust(512, "1")
    code = _packed([1 << k for k in reversed(range(9))], table)
    assert "`" not in code
    assert "\x7f" not in code
    for row in range(512):
        assert _out(code, "\n".join(f"{row:09b}") + "\n").strip() == table[row]


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-25) agrees on random, mutated and generated programs."""
    examples = [_STRINGS, _SQUARE + "7 -> square\nsquare -> out"]
    corpus = [
        (source, stdin)
        for source, stdin in [
            *model.programs(152296, 1000, examples),
            *generated("Q-BAL", 1, 60),
        ]
    ]
    # Control: a copy whose \\ adds.
    broken = broken_copy(
        model,
        'if op == "\\\\":\n        return a * b',
        'if op == "\\\\":\n        return a + b',
    )
    kinds = match_model("Q-BAL", model.run, corpus, 3000, control=broken)
    assert (
        min(kinds["ok"] // 10, kinds["cap"], kinds["eof"] // 2, kinds["err"] // 10) > 10
    )
    assert kinds["caught"] > 60
