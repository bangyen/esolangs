"""Execute the decision paths and compare with rational reflection."""

from fractions import Fraction
from itertools import product
from random import Random
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run
from esolangs.generation.decision import reduced_diagram
from esolangs.generation.projection import essential_inputs
from esolangs.languages.refractran import generator
from esolangs.languages.refractran.bank import bank
from esolangs.languages.refractran.interpreter import _Machine
from esolangs.languages.refractran.proof_formulas import _peaks
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import evaluate_generated, measure_run


def _rational_run(value: int, program: list[str]) -> int:
    """A spec-derived Fraction model, independent of the integer transition."""
    index, direction = 0, 1
    fractions = list(map(Fraction, program))
    for _ in range(10_000):
        if not 0 <= index < len(fractions):
            return value
        result = Fraction(value) * fractions[index] ** direction
        if result.denominator == 1:
            value = result.numerator
            direction = -direction
        index += direction
    raise AssertionError("reference step cap")


@pytest.mark.medium
def test_tables_and_reference() -> None:
    """Execute all small tables and every row of seeded larger tables."""
    _check_constants()
    assert (
        generator.refractran("0110") == esolangs.generate("REFRACTRAN", "0110").source
    )
    _check_marked_paths()
    with patch.object(
        generator,
        "reduced_diagram",
        side_effect=lambda table, n: reduced_diagram(
            table.translate(str.maketrans("01", "10")), n
        ),
    ) as corrupted:
        assert evaluate_generated("REFRACTRAN", "0001") == "1110"
        assert corrupted.called
    parity = "01101001"
    compact = esolangs.generate("REFRACTRAN", parity).source
    with patch.object(generator, "parity_bias", return_value=None) as disabled:
        expanded = esolangs.generate("REFRACTRAN", parity).source
        assert len(expanded) > len(compact)
        assert evaluate_generated("REFRACTRAN", parity) == parity
        assert disabled.called
    assert not hasattr(generator, "_is_parity")
    for n in (1, 2, 3):
        for value in range(2**2**n):
            table = format(value, f"0{2**n}b")
            assert evaluate_generated("REFRACTRAN", table) == table
    for n in (4, 5, 6):
        rng = Random(1847 + n)
        table = "".join(rng.choice("01") for _ in range(2**n))
        template = esolangs.generate("REFRACTRAN", table)
        for row, bits in enumerate(product((0, 1), repeat=n)):
            program = esolangs.Language("REFRACTRAN").instantiate(template, bits)
            initial, *fractions = program.source.split()
            value = 1
            for term in initial.split("*"):
                base, _, exponent = term.partition("^")
                value *= int(base) ** int(exponent or "1")
            answer = _rational_run(value, fractions)
            output = run("REFRACTRAN", program).unwrap().output
            assert int(output, 2) == answer
            assert esolangs.read_answer("REFRACTRAN", output) == table[row]


def _check_constants() -> None:
    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                template = esolangs.generate("REFRACTRAN", bit * (1 << n), **options)
                assert template.source.count("$") == n
                for bits in ([0] * n, [1] * n):
                    source = esolangs.Language("REFRACTRAN").instantiate(template, bits)
                    io = ScriptedIO("7")
                    machine = _Machine(source.source, io)
                    assert machine.state.value == (1 if bit == "1" else 2) * 3 ** sum(
                        bits
                    )
                    assert machine.state.value.bit_length() <= 2 * n + 1
                    assert not machine.fractions
                    assert not io.getvalue()
                    machine.step()
                    assert machine.halted
                    assert esolangs.read_answer("REFRACTRAN", io.getvalue()) == bit
                    assert io.reads == 0
                    assert io.input_char() == ord("7")


def _check_marked_paths() -> None:
    for table in ("10", "1101", "0110", "00110110", "00010111"):
        n = len(table).bit_length() - 1
        for options in ({}, {"width": 1}, {"balance": True}):
            language = esolangs.Language("REFRACTRAN")
            template = language.generate(table, **options)
            assert template.source.count("$") == n
            max_steps = max_bits = 0
            for row, bits in enumerate(product((0, 1), repeat=n)):
                program = language.instantiate(template, bits)
                io = ScriptedIO("Q")
                machine = _Machine(program.source, io)
                initial = machine.state.value
                steps, measured = measure_run(
                    machine, limit=2 * len(program.source) + 1
                )
                assert machine.halted
                assert machine.state.value == _rational_run(
                    initial, program.source.split()[1:]
                )
                assert io.getvalue()[-1] == table[row]
                assert io.reads == 0
                assert io.input_char() == ord("Q")
                assert (
                    measured.bits
                    <= 8 * len(program.source) + len(program.source).bit_length() + 16
                )
                max_steps = max(steps, max_steps)
                max_bits = max(measured.bits, max_bits)
            assert _peaks(template.source) == (max_steps, max_bits)

    table = "00110110"
    marks = generator.edge_marks
    with (
        patch.object(
            generator,
            "edge_marks",
            side_effect=lambda d, v: [(False, False) for _ in marks(d, v)],
        ),
        patch.object(generator, "bank_widths", return_value=range(0)),
    ):
        template = language.generate(table)
    caught = False
    for row, bits in enumerate(product((0, 1), repeat=3)):
        try:
            result = run(
                "REFRACTRAN",
                language.instantiate(template, bits),
                limits=esolangs.ExecutionLimits(max_steps=2 * len(template.source) + 1),
            ).unwrap()
        except esolangs.ExecutionCapError:
            caught = True
        else:
            caught |= esolangs.read_answer("REFRACTRAN", result.output) != table[row]
    assert caught


def _answers(source: str, n: int) -> tuple[str, int, int]:
    """Every row's answer, then the most commands and written bits."""
    answers, longest, widest = "", 0, 0
    for bits in product("01", repeat=n):
        values = iter(bits)
        program = "".join(next(values) if c == "$" else c for c in source)
        machine = _Machine(program, ScriptedIO(""))
        steps, measured = measure_run(machine, limit=4 * len(source))
        answers += str(machine.state.value & 1)
        longest, widest = max(longest, steps), max(widest, measured.bits)
    return answers, longest, widest


@pytest.mark.medium
def test_bank_rows_and_costs() -> None:
    """Every row, commands and bits of a bank, ignored inputs among them."""
    rng = Random(1848)
    for n in (3, 4, 5, 6):
        for weight in (1, 4, 7):
            table = "".join("01"[rng.randrange(8) < weight] for _ in range(1 << n))
            for text in (table, "".join(bit * 2 for bit in table[: 1 << (n - 1)])):
                used = essential_inputs(text, n)
                for low in generator.bank_widths(len(used)):
                    source = bank(text, n, used, low).source
                    answers, *costs = _answers(source, n)
                    assert answers == text
                    assert _peaks(source) == tuple(costs)


def test_bank_needs_its_guards_and_turn() -> None:
    """Equal chunks misfire unguarded, and a run leaves through chunk 0 unturned."""
    table = "0110" * 3 + "1011"
    source = bank(table, 4, [0, 1, 2, 3], 2).source
    assert _answers(source, 4)[0] == table
    root, *fractions = source.split()
    values = [Fraction(f) for f in fractions]
    words = [f.numerator for f in values[-3:]]
    assert words[0] % words[2] == words[1] % words[2] == 0
    assert len(set(words)) == 3
    plain = [f"{words[2]}/{f.denominator}" for f in values[-3:]]
    unguarded = " ".join([root, *fractions[:-3], *plain])
    unturned = " ".join([root, *fractions[:-6], *fractions[-4:]])
    for broken in (unguarded, unturned):
        assert _answers(broken, 4)[0] != table
