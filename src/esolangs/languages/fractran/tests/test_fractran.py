"""Execution tests for the FRACTRAN interpreter."""

import random
import re
import sys
from dataclasses import replace
from fractions import Fraction
from itertools import product

import pytest

from esolangs import ExecutionLimits, HaltError, InterpreterLimitError, Language
from esolangs.languages.fractran.interpreter import _choose, _Machine, _parse, run
from esolangs.languages.fractran.interpreter import index as fractran_index
from esolangs.runtime._state import WorkspaceVariant
from esolangs.runtime.io import IO, ScriptedIO
from tests.interpreters.runner import run_program
from tests.support.raises import assert_rejected_with_hint

#: Conway's PRIMEGAME.  The powers of two it passes through are the primes.
PRIMEGAME = (
    "17/91 78/85 19/51 23/38 29/33 77/29 95/23 77/19 1/17 11/13 13/11 15/14 15/2 55/1"
)


def test_decimal_exponents_parse_exactly() -> None:
    for text, expected in (
        ("0", ()),  # 2^0 is the empty product; zero exponents drop out
        ("000000", ()),
        ("00037", ((2, 37),)),
        ("\u0661\u0662\u0663", ((2, 123),)),  # Arabic-Indic digits
        ("\uff19\uff19\uff19", ((2, 999),)),  # Fullwidth digits
        ("999", ((2, 999),)),
        ("1000", ((2, 1000),)),
        ("8", ((2, 8),)),
    ):
        index = fractran_index.compile_index(f"2 3/2^{text}")
        assert index is not None
        assert index.literal[0][1] == expected


@pytest.mark.medium
def test_decimal_exponent_preserves_int_conversion_limit() -> None:
    limit = sys.get_int_max_str_digits()
    if limit:
        with pytest.raises(ValueError, match="limit"):
            fractran_index.compile_index(f"2 3/2^{'1' * (limit + 1)}")

    language = Language("FRACTRAN")
    # Pad exponent one so this reaches the parser limit without huge arithmetic.
    source = "2 3/2^" + "0" * 640 + "1"
    try:
        sys.set_int_max_str_digits(640)
        native = language.run(source)
        assert isinstance(native.error, InterpreterLimitError)
        assert "640 digits" in str(native.error)
        for options in (
            {},
            {"limits": ExecutionLimits(max_steps=5)},
            {"isolated": True},
            {"limits": ExecutionLimits(max_output=1)},
        ):
            failed = language.run(source, **options)
            assert failed.status == native.status == "limit"
            assert isinstance(failed.error, InterpreterLimitError)
            assert str(failed.error) == str(native.error)
            assert failed.observation == native.observation
            assert language.run("2 3/2^1", **options).unwrap().output == "3"
        sys.set_int_max_str_digits(0)
        assert language.run(source, isolated=True).unwrap().output == "3"
        expected = str(2**2200)
        sys.set_int_max_str_digits(640)
        assert len(expected) > 640
        assert language.run(
            "2^2200", limits=ExecutionLimits(max_steps=1)
        ).unwrap().output == (expected)
    finally:
        sys.set_int_max_str_digits(limit)


def test_monotone_empty_or_singleton_suffix_skips_bisection(monkeypatch) -> None:
    index = fractran_index.compile_index("107^2 7/107^99 11/107^3 1/107^2")
    assert index is not None

    def forbidden(*_args):
        pytest.fail("an empty or singleton eligible suffix reached bisection")

    monkeypatch.setattr(fractran_index, "bisect_left", forbidden)
    assert index.choose(((107, 2),)) == (2, 1)
    assert index.choose(((107, 1),)) == (None, 0)


def test_indexed_removal_guards_match_independent_literal_runs() -> None:
    rng = random.Random(20261011)
    primes = (2, 3, 107)
    for _ in range(24):
        start = "*".join(f"{prime}^{rng.randrange(11)}" for prime in primes)
        rules = []
        for _ in range(12):
            exponents = [rng.randrange(6) for _ in primes]
            if not any(exponents):
                exponents[0] = 1
            guard = "*".join(
                f"{prime}^{exponent}"
                for prime, exponent in zip(primes, exponents, strict=True)
            )
            rules.append(f"1/{guard}")
        source = " ".join([start, *rules])
        index = fractran_index.compile_index(source)
        assert index is not None
        value, fractions, _offsets = _parse(source)
        factors = index.initial
        cursor = _Machine(source, ScriptedIO())
        scan = _Machine(source, ScriptedIO())
        scan._cursor = None
        retained = {cursor.workspace_snapshot()}
        cursor.snapshot = scan.snapshot = lambda: ("unrelated cycle key",)
        for _ in range(31):
            assert fractran_index.integer(factors) == value
            assert cursor.value == scan.value == value
            assert cursor.workspace_snapshot() == scan.workspace_snapshot()
            assert all(saved in retained for saved in tuple(retained))
            retained.add(cursor.workspace_snapshot())
            rule, _probes = index.choose(factors)
            assert rule == _choose(value, fractions)
            if rule is None:
                cursor.step()
                scan.step()
                assert cursor.halted
                assert scan.halted
                assert cursor.io.getvalue() == scan.io.getvalue() == str(value)
                break
            cursor.step()
            scan.step()
            numerator, denominator = fractions[rule]
            value = value * numerator // denominator
            factors = fractran_index.advance(factors, index.rules[rule][1])
        else:
            pytest.fail("strict removal exceeded its initial exponent sum")


@pytest.mark.parametrize(
    "source", ["2^5*3^2 5/7 1/2^2 1/3 1/2", "2^3 3/2 1/3", "2 3/2 2/3 1/2", "2 1/2 1/1"]
)
def test_removal_suffix_matches_literal_priority(source: str) -> None:
    index = fractran_index.compile_index(source)
    assert index is not None
    from esolangs.languages.fractran.interpreter import prepare_machine

    plan = prepare_machine(source, {})
    first, second = plan(ScriptedIO()), plan(ScriptedIO())
    assert first._index is second._index
    assert first._cursor is not second._cursor
    before = second.snapshot()
    first.step()
    assert second.snapshot() == before
    cursor = fractran_index.Cursor(index)
    value, fractions, _ = _parse(source)
    for _ in range(40):
        rule, _ = cursor.choose()
        assert rule == _choose(value, fractions)
        assert fractran_index.integer(tuple(cursor.value.items())) == value
        if rule is None:
            break
        numerator, denominator = fractions[rule]
        value = value * numerator // denominator
        cursor.advance(rule)
    if source.startswith("2^5"):
        assert cursor.cleanup_position == len(index.rules)
        assert cursor.guard_updates == 0


def test_the_two_fraction_adder() -> None:
    """``3/2`` moves every 2 in the value over to a 3: 2**3 * 3**4 -> 3**7."""
    assert run_program(run, "2^3*3^4 3/2") == str(3**7)


def test_a_value_no_fraction_divides_is_printed_at_once() -> None:
    assert run_program(run, "7") == "7"


def test_prime_power_notation_is_only_notation() -> None:
    start, fractions, _offsets = _parse("2^3*5 7/2")
    assert start == 40
    assert fractions == ((7, 2),)


def test_the_first_matching_fraction_wins() -> None:
    """Both divide 6, so the order decides -- the language's only control flow."""
    first = _Machine("6 5/2 7/3", ScriptedIO(""))
    first.step()
    assert first.value == 15
    second = _Machine("6 7/3 5/2", ScriptedIO(""))
    second.step()
    assert second.value == 14

    # Rational arithmetic handles cancellation without the interpreter's parser
    # or factor index. The source retains unreduced numerators and denominators.
    ratios = ((1, 2), (6, 4), (3, 9), (7, 6), (2, 3), (101, 101))
    for start, left, right in product((1, 2, 6, 12, 101), ratios, ratios):
        tokens = [str(start), f"{left[0]}/{left[1]}", f"{right[0]}/{right[1]}"]
        source = " ".join(tokens)
        offsets = (len(tokens[0]) + 1, len(tokens[0]) + len(tokens[1]) + 2)
        fractions = tuple(Fraction(*pair) for pair in (left, right))
        io = ScriptedIO("unused")
        machine = _Machine(source, io)
        current = start
        for _ in range(12):
            candidates = (current * fraction for fraction in fractions)
            selected = next(
                (
                    (offset, value.numerator)
                    for offset, value in zip(offsets, candidates, strict=True)
                    if value.denominator == 1
                ),
                None,
            )
            assert machine.value == current
            assert machine.ip == (selected[0] if selected else None)
            assert io.getvalue() == ""
            machine.step()
            if selected is None:
                assert machine.halted
                machine.step()
                assert io.getvalue() == str(current)
                break
            current = selected[1]
            assert not machine.halted
        assert io.position() == 0


@pytest.mark.medium
def test_primegame_passes_through_the_primes() -> None:
    machine = _Machine("2 " + PRIMEGAME, ScriptedIO(""))
    seen = []
    for _ in range(60_000):
        if machine.halted:
            break
        value, power = machine.value, 0
        while value % 2 == 0:
            value //= 2
            power += 1
        if value == 1 and power > 1:
            seen.append(power)
        machine.step()
    assert seen[:8] == [2, 3, 5, 7, 11, 13, 17, 19]


@pytest.mark.parametrize(
    ("program", "message"),
    [
        ("", "needs a starting value"),
        ("2 3/x", "not a FRACTRAN number or power"),
        ("0 3/2", "must be positive"),
        ("2 3/0", "divides by zero"),
    ],
)
def test_a_malformed_program_is_refused(program: str, message: str) -> None:
    with pytest.raises(ValueError, match=re.escape(message)):
        run_program(run, program)


def test_the_pointer_is_the_offset_of_the_fraction_about_to_fire() -> None:
    source = "6 5/2 7/3"
    machine = _Machine(source, ScriptedIO(""))
    assert machine.ip == source.index("5/2")
    machine.step()
    assert machine.ip == source.index("7/3")


def test_the_final_print_is_its_own_step(monkeypatch: pytest.MonkeyPatch) -> None:
    """``halted`` stays false until the value has been printed."""
    machine = _Machine("7", ScriptedIO(""))
    assert not machine.halted
    assert _choose(machine.value, machine.fractions) is None
    machine.step()
    assert machine.halted
    assert machine.ip is None

    language = Language("FRACTRAN")
    write = ScriptedIO._write
    limits = ExecutionLimits(max_steps=2)
    for source, result, indexed, cursor in (
        ("2 123/2", 123, True, True),
        ("2 123/2 " + "1/4 " * 16, 123, True, False),
        ("2 321/2", 321, False, False),
    ):
        machine = _Machine(source, ScriptedIO(""))
        assert (machine._index is not None, machine._cursor is not None) == (
            indexed,
            cursor,
        )
        output = str(result)
        complete = language.run(source, limits=limits).unwrap()
        assert (complete.output, complete.steps) == (output, 2)
        for accepted in range(len(output) + 1):
            attempts: list[object] = []
            fault = HaltError("temporary final print refusal")

            def refuse_first(
                io: ScriptedIO,
                value: object,
                *,
                attempts: list[object] = attempts,
                fault: HaltError = fault,
                prefix: str = output[:accepted],
            ) -> None:
                attempts.append(value)
                if len(attempts) == 1:
                    write(io, prefix)
                    raise fault
                write(io, value)

            with monkeypatch.context() as patch:
                patch.setattr(ScriptedIO, "_write", refuse_first)
                debugger = language.make_debugger(source)
                debugger.step()
                boundary = debugger.snapshot()
                partial = replace(debugger.observation, output=output[:accepted])
                with pytest.raises(HaltError, match="final print refusal") as caught:
                    debugger.run(limits=limits)
                assert caught.value is fault
                assert fault.observation == debugger.observation == partial
                assert not debugger.halted
                assert debugger.snapshot() == (
                    (*boundary, accepted) if accepted else boundary
                )
                assert debugger.run(limits=limits) == "halted"
                assert debugger.observation == complete
                assert fault.observation == partial
            assert attempts[0] == result
            if accepted < len(output):
                assert attempts[1:] == [output[accepted:] if accepted else result]
            else:
                assert len(attempts) == 1

    class RefusingIO(IO):
        def __init__(self) -> None:
            super().__init__()
            self.attempts: list[object] = []

        def _write(self, value: object) -> None:
            self.attempts.append(value)
            if len(self.attempts) == 1:
                raise HaltError("no output accepted")

    port = RefusingIO()
    machine = _Machine("7", port)
    boundary = machine.snapshot()
    with pytest.raises(HaltError, match="no output accepted"):
        machine.step()
    assert not machine.halted
    assert machine.snapshot() == boundary
    machine.step()
    assert machine.halted
    assert port.attempts == [7, 7]


def test_a_non_positive_numerator_is_refused() -> None:
    with pytest.raises(ValueError, match="is not positive"):
        run_program(run, "5 0/3")


def test_indexed_transitions_do_not_materialize_factor_snapshots(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    machine = _Machine("2^20*3^20 5/2 7/3 1/5 1/7", ScriptedIO(""))
    assert machine._cursor is not None
    # The snapshot charges the integer itself (fractran-v2); stepping must not.
    saved = machine.workspace_snapshot()
    assert saved.parts[0] == WorkspaceVariant("integer", (6**20,))
    machine._cursor.value = dict(reversed(tuple(machine._cursor.value.items())))
    machine._cursor.value[257] = 0
    assert machine.workspace_snapshot() == saved

    def forbidden(_machine: _Machine) -> None:
        pytest.fail("ordinary indexed execution copied the canonical factor snapshot")

    monkeypatch.setattr(_Machine, "_factors", property(forbidden))
    value_property = _Machine.value
    monkeypatch.setattr(_Machine, "value", property(forbidden))
    while not machine.halted:
        machine.step()
    monkeypatch.setattr(_Machine, "value", value_property)
    assert machine.value == 1
    assert machine._cursor.factor_updates == 120


def test_a_base_at_the_index_limit_is_indexed() -> None:
    # A short source's limit is SMALL_BASE; it is inclusive.
    base = fractran_index.SMALL_BASE
    assert fractran_index.compile_index(f"{base} 1/2") is not None
    assert fractran_index.compile_index(f"{base + 1} 1/2") is None
    machine = _Machine(f"{base + 1} 1/{base + 1}", ScriptedIO())
    assert machine._index is None
    before = machine.workspace_snapshot()
    assert before.parts[0].kind == "integer"
    assert before.parts[0].values == (base + 1,)
    machine.snapshot = lambda: ("unrelated cycle key",)
    machine.step()
    assert machine.workspace_snapshot().parts[0].values == (1,)
    machine.step()
    assert machine.halted
    assert machine.io.getvalue() == "1"


def test_least_prime_sieve_factors_match_literal_arithmetic() -> None:
    for value in range(1, 513):
        # Unit factors admit bases through 512 without changing the integer.
        start = "*".join([str(value), *(["1"] * 22)])
        source = f"{start} {value}/2 {value}/3 {value}/5"
        index = fractran_index.compile_index(source)
        assert index is not None
        initial, fractions, _offsets = _parse(source)
        assert fractran_index.integer(index.initial) == initial
        assert (
            tuple(
                (fractran_index.integer(head), fractran_index.integer(tail))
                for head, tail in index.literal
            )
            == fractions
        )


def test_loader_sieve_uses_actual_bases_and_keeps_sparse_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = fractran_index._least_primes
    limits = []

    def record(limit: int) -> list[int]:
        limits.append(limit)
        return original(limit)

    monkeypatch.setattr(fractran_index, "_least_primes", record)
    dense = "*".join(["2"] * 100) + " 3/2 1/3"
    machine = _Machine(dense, ScriptedIO(""))
    assert machine._index is not None
    assert limits == [3]
    assert run_program(run, "239 1/239") == "1"
    assert limits == [3]
    assert fractran_index.compile_index("257 1/257") is None
    assert limits == [3]


def test_sieve_products_have_linear_fractional_bit_weight(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pairs: list[tuple[int, int]] = []

    class Tracked(int):
        def __mul__(self, other: int) -> int:
            pairs.append((int(self), int(other)))
            return int(self) * int(other)

    def tracked_range(*args: int):
        return (Tracked(value) for value in range(*args))

    monkeypatch.setattr(fractran_index, "range", tracked_range, raising=False)
    for bound in (0, 1, 2, 8, 64, 256, 1024):
        pairs.clear()
        least = fractran_index._least_primes(bound)
        products = []
        weight = 0
        for prime, candidate in pairs:
            assert prime <= least[candidate]
            if prime * candidate <= bound:
                products.append(prime * candidate)
            # Exact ceiling of bit_length(prime)**(2/3), without floats.
            amount = 1
            while amount**3 < prime.bit_length() ** 2:
                amount += 1
            weight += amount
        composites = {value for value in range(2, bound + 1) if least[value] != value}
        assert set(products) == composites
        assert len(products) == len(composites)
        assert weight <= 11 * bound


@pytest.mark.medium
def test_malformed_source_carries_a_repair_hint() -> None:
    assert_rejected_with_hint("FRACTRAN", "2 3/0", "nonzero denominator")
