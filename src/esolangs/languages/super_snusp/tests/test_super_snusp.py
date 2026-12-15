"""Execution tests for Super SNUSP and its boolean generator."""

import sys
from itertools import product

import pytest

from esolangs import ArgumentError, ExecutionLimits, InputExhaustedError, Language
from esolangs.exceptions import HaltError
from esolangs.languages.super_snusp import interpreter as native
from esolangs.languages.super_snusp.generator import super_snusp
from esolangs.languages.super_snusp.interpreter import _Machine as SuperSnusp
from esolangs.runtime.io import IO, ScriptedIO
from esolangs.vm import run_until_halt_or_all_branches_cycle, run_until_halt_or_cycle
from tests.interpreters.runner import run_program
from tests.support.execution import assert_branch_proof_replays
from tests.support.factories import reject_rng_options, rng_factory
from tests.support.raises import assert_halts_with_hint
from tests.support.vm_support import (
    assert_one_row_moves_along_it,
    assert_rejected_input_retry,
    assert_rejected_output_retry,
)


def run_super(program: str, stdin: str = "") -> str:
    """Run a grid program and return its captured output."""
    return run_program(native.run, program.splitlines(), stdin)


def _check_accumulator_arithmetic() -> None:
    for divisor, value, sign in product(
        (1, 2, 7, 13), (0, 1, 65, 255, 2**55 + 1), ("", "_")
    ):
        signed = -value if sign else value
        quotient = value // divisor * (-1 if sign else 1)
        prefix = f'"{divisor}{{{value}{sign}'
        assert run_super(prefix + "*#") == str(signed * divisor)
        assert run_super(prefix + ":#") == str(signed // divisor)
        assert run_super(prefix + "%#") == str(signed - quotient * divisor)


@pytest.mark.parametrize(
    ("program", "expected"),
    [
        pytest.param('"65.', "A", id="start_marker_and_literal_emit"),
        pytest.param(
            '"65\\\n   .', "A", id="lurd_mirror_turns_rightward_flow_downward"
        ),
        pytest.param(
            "\"1\u06612#'", "2", id="non_ascii_digit_breaks_an_ascii_literal_run"
        ),
        # Letters load as ``H.``, other bytes as decimal literals, in one run.
        pytest.param(
            '"H.e.l..o.44.32.W.o.r.l.d.33.10.0.255.',
            "Hello, World!\n\x00\xff",
            id="character_and_decimal_loads_mix_in_one_program",
        ),
        # After a double quote (34), ``!`` is one decrement and output.
        pytest.param(
            '"34.(.', '"!', id="a_decrement_is_shorter_than_reloading_a_nearby_byte"
        ),
        # ``"`` alone sets character mode and halts; the empty program raises.
        pytest.param('"', "", id="a_bare_mode_switch_outputs_nothing"),
        ('"!965.', "A"),  # SKIP steps over the 9, leaving 65 to build.
        ("\"65.'99.", "A"),  # HALT ends the run before the second emit.
        ('"1{$65.', "A"),  # DROP discards the pushed 1 without reading it.
        ('"100{365%.', "A"),  # MOD: 365 % 100.
        ('"5{13*.', "A"),  # MUL reads the stack top.
        ('"5{325:.', "A"),  # DIV floors toward the operand.
        ('"2{4225;.', "A"),  # ROOT: the square root of 4225.
        ('"6{1[.', "@"),  # SHL by the stack top.
        ('"1{130].', "A"),  # SHR by the stack top.
        ('"66~_.', "C"),  # NOT gives -67; negating it emits 67.
        ('"66(.', "A"),  # DEC steps the cell down one.
        ('"64).', "A"),  # INC steps it up one.
        ('   .\n"65/', "A"),  # RULD mirror turns rightward flow upward.
        ('"1_`65.\n', chr(5)),  # NEGSKIP steps over the 6 when the cell is < 0.
        ('"0`65.', "A"),  # a zero cell does not skip.
        ('"A.', "A"),  # a letter loads its code point, at either end of a range.
        ('"Z.', "Z"),
        ('"a.', "a"),
        ('"z.', "z"),
        ('"65_`.9.', "\t"),  # a negative cell skips the emit and builds 9.
        ('"100{365_%#', "-65"),  # MOD keeps the dividend's sign.
        ('"3{27_;#', "-3"),  # an exact odd root of a negative value.
        ('"3{9_;#', "-3"),  # an inexact one floors away from zero.
        # The page's "Starts at bottom right" is the last line's last non-space
        # cell, heading right: what makes the wiki's marker-less Cat copy input.
        # The ``/`` turns the IP up to ``#``; from the padded corner it would
        # meet ``/`` moving left and leave downward, printing nothing.
        ("#\n/  ", "0"),
    ],
)
def test_output(program: str, expected: str) -> None:
    assert run_super(program) == expected


def test_wiki_hello_world_reflects_at_both_mirrors() -> None:
    """The wiki's Hello World (Super_SNUSP rev 194514) needs real reflection."""
    hello = [
        "\"33>d>l>r>o>W>32>44>o>l>l>e>H!/ ?\\' ",
        " " * 30 + "\\<./",
    ]
    assert run_program(native.run, hello) == "Hello, World!"


@pytest.mark.parametrize("character", ["\u0661", "²", "\U0001d7da", "é", "中"])
def test_non_ascii_digits_and_letters_are_not_literals(character: str) -> None:
    assert run_super('"' + character + "#'") == "0"


@pytest.mark.parametrize(
    "value", [-257, -256, -1, 0, 255, 256, 257, 0xD800, 0x110000, 2**80]
)
def test_byte_output_preserves_the_cell(value: int) -> None:
    assert run_super('"@.#', str(value)) == chr(value % 256) + str(value)


def test_decimal_io_and_output(monkeypatch: pytest.MonkeyPatch) -> None:
    _check_accumulator_arithmetic()
    assert run_super('"@#', "-42\n") == "-42"

    for source, value in (('"14#', 14), ('"65.', "A")):
        assert_rejected_output_retry(
            "Super SNUSP", source, value, str(value), prefix=3, monkeypatch=monkeypatch
        )


@pytest.mark.medium
def test_rejected_numeric_input_stays_at_the_port() -> None:
    source = '"@#'
    assert_rejected_input_retry(
        "Super SNUSP", source, "oops 7", "7", "7", position=4, reads=1, prefix=1
    )
    debugger = Language("Super SNUSP").make_debugger(source)
    debugger.step()
    boundary = debugger.snapshot()
    for attempts in (1, 2):
        with pytest.raises(InputExhaustedError):
            debugger.step()
        assert debugger.snapshot() == boundary
        assert debugger.observation.input_past_end == attempts

    api = Language("Super SNUSP")
    for make in (api.make_vm, api.make_debugger):
        machine = make(source, stdin="oops 7")
        machine.step()
        for proof in (run_until_halt_or_cycle, run_until_halt_or_all_branches_cycle):
            with pytest.raises(TimeoutError, match="needs input"):
                proof(machine, limit=4)
        with pytest.raises(ArgumentError, match="got 'oops'") as bad:
            machine.step()
        observed = bad.value.observation
        assert (observed.input_position, observed.input_reads) == (4, 1)
        rejected = machine.snapshot()

        control = make(source, stdin="7")
        control.step()
        control.step()
        for proof in (run_until_halt_or_cycle, run_until_halt_or_all_branches_cycle):
            with pytest.raises(ArgumentError, match="got 'oops'") as replay:
                proof(machine, limit=4)
            assert replay.value is not bad.value
            assert replay.value.__notes__ == bad.value.__notes__
            assert machine.snapshot() == rejected
            assert bad.value.observation == observed
            assert proof(control, limit=4) is True
            assert control.output == ""
        control.step()
        assert control.output == "7"


@pytest.mark.parametrize(
    "program",
    [
        '"+',
        '"0{1:',
        '"1_{1[',
        '"0{1%.',  # MOD by zero.
        '"1_{1[.',  # SHL by a negative amount.
        '"1_{1].',  # SHR by a negative amount.
        '"0{4;.',  # ROOT of degree zero.
        '"2{65_;#',  # an even root of a negative value.
    ],
)
def test_invalid_stack_and_arithmetic_operations_raise_halt_error(program: str) -> None:
    with pytest.raises(HaltError):
        native.run(program.splitlines(), IO())


def _run_boolean(program: str, bits: tuple[int, ...]) -> str:
    stdin = "".join(f"{bit}" for bit in bits)
    return run_super(program, stdin)


def test_generator_reduces_unused_inputs_but_reads_them() -> None:
    """Ignored inputs are still read from the stream."""
    reduced = super_snusp("00001111")  # depends only on the first input
    parity = super_snusp("01101001")
    assert reduced.count(",") == 3
    assert len(reduced) < len(parity)
    for bits in product((0, 1), repeat=3):
        assert _run_boolean(reduced, bits) == str(bits[0])


def test_generator_rejects_invalid_table() -> None:
    with pytest.raises(ValueError, match="power-of-two"):
        super_snusp("011")


@pytest.mark.parametrize(
    ("value", "degree", "root"), [(1, 1, 1), (4, 2, 2), (8, 3, 2), (0, 2, 0)]
)
def test_the_integer_root_is_exact_when_the_power_is_a_doubling(
    value: int, degree: int, root: int
) -> None:
    assert native._floor_root(value, degree) == root


def test_root_with_degree_larger_than_the_radicand_width() -> None:
    class Degree(int):
        def __rpow__(self, base):
            raise AssertionError(f"unnecessary power of {base}")

    degree = Degree(1_000_001)
    for value, root in ((0, 0), (1, 1), (-1, -1), (2, 1), (-2, -2)):
        assert native._floor_root(value, degree) == root


@pytest.mark.parametrize(("value", "degree"), [(5, 0), (-9, 2), (-1, 4)])
def test_the_integer_root_refuses_what_it_cannot_answer(
    value: int, degree: int
) -> None:
    """A non-positive degree, and an even root of a negative value."""
    with pytest.raises(HaltError):
        native._floor_root(value, degree)


def test_char_input_writes_the_byte_it_read() -> None:
    assert run_super('",.', "A") == "A"


def test_empty_program_is_rejected() -> None:
    with pytest.raises(ValueError, match="cannot be empty"):
        native.run([""], IO())


def test_advance_short_circuits_once_the_cursor_has_left_the_grid() -> None:
    """A done state is its own successor, so the shell can stop on it."""
    done = ((0, 0, 0), (0, ()), (), False, True)
    assert native._advance(done, ['"']) == (done, None)


@pytest.mark.parametrize(
    ("command", "offset"),
    [
        (",", None),  # no byte was read.
        ("@", None),  # no number was read.
        ("=", None),  # no draw was made.
        ("=", 99),  # a draw outside the two operands' span.
    ],
)
def test_advance_refuses_an_input_the_shell_did_not_supply(
    command: str, offset: int | None
) -> None:
    """The shell always supplies these, so only a direct call reaches the guard."""
    state = ((0, 0, 0), (0, ((0, 5),)), (1,), False, False)
    with pytest.raises(HaltError):
        native._advance(state, [command], random_offset=offset)


@pytest.mark.medium
def test_hints_for_bad_programs_and_input() -> None:
    assert_halts_with_hint("Super SNUSP", '"1_{1[', "negative", "nonnegative shift")

    api = Language("Super SNUSP")
    digits = "9" * 641
    previous = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(640)
        limits = ExecutionLimits(max_steps=8)
        for code, prefix, pattern in (
            ('"0{@:', "", "divides .* by zero"),
            ('"0{@;', "", "takes the 0-th root of"),
            ('"@{1[', "-", "shifts left by .*negative"),
        ):
            for magnitude in ("5", digits):
                with pytest.raises(HaltError, match=pattern) as fault:
                    api.run(code, stdin=prefix + magnitude, limits=limits).unwrap()
                assert prefix + magnitude in str(fault.value)
                assert fault.value.observation.steps == 4

        code = '"@{0=#'
        for number in ("9", "9999999999", digits):
            debugger = api.make_debugger(code, stdin=number, seed=4)
            assert debugger.run(limits=ExecutionLimits(max_steps=4)) == "max_steps"
            for proof in (
                run_until_halt_or_cycle,
                run_until_halt_or_all_branches_cycle,
            ):
                if len(number) > 1:
                    with pytest.raises(TimeoutError, match="256-outcome cap") as fault:
                        proof(debugger, limit=32)
                    assert "1" + "0" * len(number) in str(fault.value)
                elif proof is run_until_halt_or_cycle:
                    with pytest.raises(TypeError, match="some draws halt"):
                        proof(debugger, limit=32)
                else:
                    assert proof(debugger, limit=32) is True
            assert debugger.run(limits=ExecutionLimits(max_steps=2)) == "halted"
            assert (len(debugger.output), debugger.observation.input_reads) == (
                len(number),
                1,
            )
    finally:
        sys.set_int_max_str_digits(previous)


def test_root_hint_does_not_require_an_exact_root() -> None:
    assert native._floor_root(2, 2) == 1
    with pytest.raises(HaltError) as caught:
        native._floor_root(-2, 2)
    assert "even degrees need nonnegative radicands" in caught.value.__notes__[0]


def _read_cell(state: object) -> int:
    """Return the cell under the pointer of a Super SNUSP branching state."""
    _cursor, (pointer, cells), *_rest = state
    return next((value for index, value in cells if index == pointer), 0)


@pytest.mark.medium
def test_super_snusp_mirror_ring_loops_under_every_draw() -> None:
    """A mirror ring circulates forever, and no draw escapes it."""
    code = ['/"\\', "\\ /"]
    machine = SuperSnusp(code, ScriptedIO())
    assert run_until_halt_or_all_branches_cycle(machine, limit=3000) is False
    # No draw escapes, so the snapshot detector proves the hang for any run.
    assert run_until_halt_or_cycle(SuperSnusp(code, ScriptedIO()), limit=3000) is False
    assert_branch_proof_replays("Super SNUSP", "\n".join(code), "", halts=False)
    assert_branch_proof_replays("Super SNUSP", '"1{#', "1")


def test_super_snusp_forks_every_value_equals_could_store() -> None:
    """``=`` picks from the span between the cell and the stack top."""
    machine = SuperSnusp(['"3{(='], ScriptedIO())
    state = machine.branching_snapshot()
    for _ in range(4):  # '"', '3', '{', '(' -- all deterministic
        assert machine.branching_successors(state, 0) is None
        successors = machine.branching_successors(state, 100)
        assert successors is not None
        assert len(successors) == 1, "only '=' draws"
        (state,) = successors

    assert machine.branching_successors(state, 1) is None
    at_equals = machine.branching_successors(state, 100)
    assert at_equals is not None
    assert machine.branching_successors(state, 2) == at_equals
    stored = sorted(_read_cell(nxt) for nxt in at_equals)
    assert stored == [2, 3], "both ends of the span are reachable"

    source = ['"3{(=']
    rng, before, options, factory = rng_factory(native.prepare_machine, source)
    source[0] = " "
    options.clear()
    first, second = factory(ScriptedIO()), factory(ScriptedIO())
    assert first is not second
    assert first._rng is second._rng is rng
    assert first.code is second.code
    assert rng._random.getstate() == before
    initial = second.snapshot()
    for _ in range(4):
        first.step()
    assert rng._random.getstate() == before
    first.step()
    assert rng._random.getstate() != before
    assert second.snapshot() == initial
    assert second.memory == second.stack == []
    reject_rng_options(native.prepare_machine, "invalid", "split text", ['"'])


def test_super_snusp_declines_input_and_caps_a_wide_span() -> None:
    """The two undecided cases, both raising rather than guessing."""
    for code, stdin in (('",', "A\n"), ('"@', "1\n")):
        machine = SuperSnusp([code], ScriptedIO(stdin))
        with pytest.raises(TimeoutError, match="needs input"):
            run_until_halt_or_all_branches_cycle(machine)

    # '999{' pushes 999 and '>' moves to a fresh zero cell, so '=' spans
    # 1000 values -- past the per-transition cap whatever the budget.
    wide = SuperSnusp(['"999{>='], ScriptedIO())
    with pytest.raises(TimeoutError, match=r"exceeds the .* cap") as caught:
        run_until_halt_or_all_branches_cycle(wide, limit=100000)
    assert "cap on a single transition" in str(caught.value)
    assert "limit does not raise this transition cap" in caught.value.__notes__[0]


def test_a_span_of_exactly_the_cap_is_still_decided() -> None:
    """'=' over 256 values (0..255) is within the per-transition cap."""
    machine = SuperSnusp(['"255{>='], ScriptedIO())
    assert run_until_halt_or_all_branches_cycle(machine, limit=100000) is True


def test_its_one_row_program_moves_along_the_columns() -> None:
    """The row component of ``VM.ip`` stays put on a one-row program."""
    assert_one_row_moves_along_it("Super SNUSP")


def test_live_write_leaves_branch_root_and_sibling_unchanged():
    machine = SuperSnusp(['")>))"'], ScriptedIO())
    for _ in range(3):
        machine.step()
    root = machine.branching_snapshot()
    (successor,) = machine.branching_successors(root, 1)
    machine.step()
    assert machine.state == successor
    machine.step()
    assert root.tape == (1, ((0, 1),))
    assert successor.tape == (1, ((0, 1), (1, 1)))
    assert machine.state.tape == (1, ((0, 1), (1, 2)))
