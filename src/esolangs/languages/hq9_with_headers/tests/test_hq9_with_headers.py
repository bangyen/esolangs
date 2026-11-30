"""Tests for the HQ9+ with headers interpreter."""

import sys
from itertools import product
from operator import add, floordiv, mul, sub

import pytest

from esolangs import ExecutionLimits, ExecutionResult, Language
from esolangs.exceptions import HaltError
from esolangs.languages.hq9_with_headers import interpreter as native
from esolangs.languages.hq9_with_headers.interpreter import _Machine, run
from esolangs.runtime._state import WorkspaceVariant
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.prepared_support import check_image_reuse
from tests.support.vm_support import assert_rejected_output_retry

_HQ = """==== HEADER ====
COMMAND FLOW
    2,1,3
CHARACTER SEMANTICS
    H
        p("Hello, World!")
    Q
        p({{CODE}})
    9
        p({{99BOB}})
    +
        a++
STARTUP
    a = 0
    placeholders = ["CODE", "99BOB"]
CHECKSUM
    277
==== END HEADER ====
QHQ
"""
_TRUTH = """==== HEADER ====
COMMAND FLOW
    1,'JZtruth#3,2,'J_2,3
CHARACTER SEMANTICS
    i
        [>>. truth]
    1
        p("1")
    0
        p("0")
STARTUP
    p()
CHECKSUM
    245
==== END HEADER ====
i10
"""
_LOOP = """==== HEADER ====
COMMAND FLOW
    1,'J_1
CHARACTER SEMANTICS
    N
        p()
STARTUP
    p()
CHECKSUM
    121
==== END HEADER ====
N
"""


def _source(
    flow: str, commands: dict[str, list[str]], startup: list[str], program: str
) -> str:
    """A source with the right checksum."""
    lines = ["==== HEADER ====", "COMMAND FLOW", "    " + flow, "CHARACTER SEMANTICS"]
    for name, body in commands.items():
        lines += ["    " + name, *("        " + line for line in body)]
    lines += ["STARTUP", *("    " + line for line in startup), "CHECKSUM"]
    lines += [
        f"    {sum(map(ord, program)) % 1024 + 43}",
        "==== END HEADER ====",
        program,
    ]
    return "\n".join(lines)


_run = native_runner(run)


def _steps(code: str, stdin: str, count: int) -> _Machine:
    machine = _Machine(code, ScriptedIO(stdin))
    for _ in range(count):
        machine.step()
    return machine


def test_wiki_hq9_example_prints_its_title(monkeypatch: pytest.MonkeyPatch) -> None:
    # Labelled 'Print "Hello, World!QHQQHQ"': flow 2,1,3 runs H, Q, Q.
    from .oracle_checks import check_raw_hq9_with_headers

    check_raw_hq9_with_headers()
    assert _run(_HQ) == "Hello, World!QHQQHQ"
    check_image_reuse(
        "HQ9+ with headers",
        _HQ,
        native,
        "parse",
        monkeypatch,
        cases=(("", "Hello, World!QHQQHQ"),) * 3,
    )

    for body, startup, value in (
        (['p("AB")'], ["p()"], "AB"),
        (["p(Vx)"], ["x = 14"], 14),
    ):
        assert_rejected_output_retry(
            "HQ9+ with headers",
            _source("1", {"P": body}, startup, "P"),
            value,
            str(value),
            prefix=1,
            monkeypatch=monkeypatch,
        )

    # Startup supplies the operands. Flow executes the arithmetic before print
    # despite their opposite order in the source program.
    operations = {"ADD": add, "SUB": sub, "MUL": mul, "DIV": floordiv}
    for (name, evaluate), left, right in product(
        operations.items(), (0, 7, 11, 2**55 + 1), (0, 2, 13)
    ):
        source = _source(
            "2,1",
            {"P": ["p(Vz)"], "A": [f"[{name} x y z]"]},
            [f"x = {left}", f"y = {right}"],
            "PA",
        )
        if name == "DIV" and not right:
            with pytest.raises(HaltError, match="DIV by 0"):
                _run(source)
        else:
            assert _run(source) == str(evaluate(left, right))

    for value, tail in product(("", "0", "0007", "42"), ("", "x", "\nZ")):
        source = _source(
            "2,'JZx#3,1,'H,3",
            {"P": ["p(Vx)"], "R": ["[>>. x]"], "Z": ['p("zero")']},
            ["p()"],
            "PRZ",
        )
        io = ScriptedIO(value + tail)
        run(source, io)
        number = int(value or "0")
        assert io.getvalue() == (str(number) if number else "zero")
        assert io.position() == len(value) + bool(tail)


def test_wiki_truth_machine_jumps_to_command_numbers() -> None:
    # ``'JZtruth#3`` reaches command 3 at flow position 5, not position 3.
    assert _run(_TRUTH, "0\n") == "0"
    machine = _steps(_TRUTH, "1\n", 100)
    assert not machine.halted
    assert set(machine.io.getvalue()) == {"1"}


def test_wiki_infinite_loop_never_halts() -> None:
    assert not _steps(_LOOP, "", 100).halted


def test_decimal_read_stops_at_and_consumes_a_non_digit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    code = _source(
        "1,2,3", {"n": ["[>>. v]", "p(Vv)"], "c": ["[>>, v]", "p(Vv)"]}, [], "nnc"
    )
    assert _run(code, "12x34\n7") == "123455"
    # EOF: the assumed 0, and 0 for a character.
    assert _run(code, "") == "000"

    code = _source("1", {"n": ["[>>. v]", "p(Vv)"]}, [], "n")
    api = Language("HQ9+ with headers")
    stdin = "12\n"
    limits = ExecutionLimits(max_steps=2)
    expected = api.run(code, stdin=stdin, limits=limits).unwrap()
    assert api.run(code, stdin=stdin).unwrap().output == expected.output == "12"
    assert api.run(code, stdin=stdin, limits=limits, isolated=True).unwrap() == expected

    def interrupted(port: ScriptedIO, prompt: str) -> str:
        position = port.position()
        if position < len(stdin) and position not in refusals:
            refusals.add(position)
            raise HaltError("transient input failure")
        return read_char(port, prompt)

    refusals: set[int] = set()
    read_char = ScriptedIO._read_char
    monkeypatch.setattr(ScriptedIO, "_read_char", interrupted)
    debugger = api.make_debugger(code, stdin=stdin)
    start_ip = debugger.ip
    for count in range(3):
        with pytest.raises(HaltError, match="transient input failure") as fault:
            debugger.run(limits=limits)
        assert debugger.ip == start_ip
        assert fault.value.observation == ExecutionResult("", count, count, 0, steps=0)
        assert fault.value.observation == debugger.observation
        workspace = _capture_workspace(debugger.vm).parts
        if count:
            assert debugger.snapshot()[-1] == stdin[:count]
            assert workspace[0] == WorkspaceVariant("pending_input", (0, stdin[:count]))
        else:
            assert workspace[0] == 0
    assert debugger.run(limits=limits) == "halted"
    assert debugger.observation == expected
    assert _capture_workspace(debugger.vm).parts[0] == 2


def test_arithmetic_is_unbounded_and_div_floors(monkeypatch) -> None:
    body = ["[SUB z t d]", "[DIV d s q]", "p(Vq)", "[MUL t t t]", "p(Vt)"]
    code = _source(
        "1", {"x": body}, ["z = 0", "t = 7", "s = 2", "t = 99999999999"], "x"
    )
    assert _run(code) == "-50000000000" + str(99999999999**2)

    from tests.support.execution import assert_digit_cap_independent

    zeros, value = "0" * 641, "9" * 641
    wide = _source(
        zeros + "1,'J_" + zeros + "2,'H,2",
        {"R": ["[>>. y]"], "P": ["p(Vx)", "p(Vy)"]},
        ["x = " + value],
        "RP",
    )
    assert_digit_cap_independent("HQ9+ with headers", wide, zeros + "7", value + "7")

    seen_caps = []
    print_num = ScriptedIO.print_num

    def record_cap(io, number):
        seen_caps.append(sys.get_int_max_str_digits())
        print_num(io, number)

    monkeypatch.setattr(ScriptedIO, "print_num", record_cap)
    cap = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(640)
        assert (
            Language("HQ9+ with headers").run(wide, stdin=zeros + "7").unwrap().output
            == value + "7"
        )
        assert seen_caps == [640, 640]
    finally:
        sys.set_int_max_str_digits(cap)


def test_conditional_runs_hex_encoded_commands() -> None:
    then, other = (s.encode().hex().upper() for s in ('p("big")', 'p("@41@0A")'))
    code = _source("1", {"x": [f"[~:: a b {then} {other}]"]}, ["a = 2", "b = 3"], "x")
    assert _run(code) == "A\n"
    assert _run(code.replace("a = 2", "a = 4")) == "big"


def test_fork_cannot_fork_and_jumps() -> None:
    code = _source("'Fv#2,1,2", {"a": ['p("a")'], "b": ['p("b")']}, ["v = 5"], "ab")
    assert _run(code) == "b"


def test_halt_comments_and_a_continued_line() -> None:
    code = _source("/skip,1,'H,2", {"a": ['p("a\\', 'b")'], "b": ['p("c")']}, [], "ab")
    assert _run(code) == "a        b"


def test_program_spans_lines_and_code_prints_it_joined() -> None:
    code = _source("1,2", {"a": ["p({{CODE}})"]}, [], "aa").replace("\naa", "\na\na")
    assert _run(code) == "aaaa"


def test_ninety_nine_bob_prints_the_song() -> None:
    out = _run(_source("1", {"9": ["p({{99BOB}})"]}, [], "9"))
    assert out.startswith("99 bottles of beer on the wall, 99 bottles of beer.\n")


@pytest.mark.parametrize(
    "code",
    [
        _HQ.replace("277", "278"),
        _HQ.replace("2,1,3", "2,1"),
        _HQ.replace("2,1,3", "2,1,1,3"),
        _HQ.replace("    a = 0", "   a = 0"),
        _HQ.replace("QHQ\n", "QHX\n"),
        _HQ + "==== HEADER ====\n",
        _HQ.replace("CHECKSUM\n    277\n", ""),
        _TRUTH.replace("'J_2", "'J_9"),
        _TRUTH.replace("'J_2", "'X"),
        _HQ.replace("a++", "a+++"),
        _HQ.replace("a = 0", "placeholders++"),
    ],
)
def test_malformed_sources_are_rejected(code: str) -> None:
    with pytest.raises(ValueError, match="HQ9\\+ with headers"):
        run(code, ScriptedIO(""))


def test_runtime_errors() -> None:
    with pytest.raises(HaltError, match="before being set"):
        _run(_source("1", {"x": ["p(Vq)"]}, [], "x"))
    with pytest.raises(HaltError, match="DIV by 0"):
        _run(_source("1", {"x": ["[DIV a b c]"]}, ["a = 1", "b = 0"], "x"))


def test_deep_checksum_reports_first_invalid_line() -> None:
    extra = "".join("\n" + "    " * level + "0" for level in range(2, 2002))
    with pytest.raises(ValueError, match="line 18: too deep inside CHECKSUM"):
        _run(_HQ.replace("    277", "    277" + extra))
