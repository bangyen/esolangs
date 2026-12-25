"""Executed tests for the INTERCAL generator."""

import random

import pytest

import esolangs
from esolangs.languages.intercal import generator
from esolangs.languages.intercal.descriptor import PAIR, TEMPLATE_CHAR
from esolangs.languages.intercal.generator import (
    intercal,
)
from esolangs.languages.intercal.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.support.evaluation import _evaluate
from tests.support.generator_support import (
    constant_artifacts,
    measure_run,
    run_filled,
    three_input_corpus_size,
)


def _run(table: str, row: int) -> str:
    n = len(table).bit_length() - 1
    output = run_filled(run, intercal(table), [PAIR] * n, row, n, TEMPLATE_CHAR)
    assert output in {"_\n\n", "I\n"}
    return "1" if output == "I\n" else "0"


def test_setters_are_equal_width_and_embedded_once() -> None:
    assert not hasattr(generator, "TEMPLATE_CHAR")
    assert len(PAIR[0]) == len(PAIR[1]) == 2
    for n in range(1, 8):
        template = intercal("01" * (1 << (n - 1)))
        assert template.count(TEMPLATE_CHAR) == 2 * n


@pytest.mark.parametrize("n", range(4, 7))
@pytest.mark.medium
def test_templates_execute_on_sampled_tables(n: int) -> None:
    rng = random.Random(n)
    for _ in range(3):
        table = format(rng.getrandbits(1 << n), f"0{1 << n}b")
        assert "".join(_run(table, row) for row in range(1 << n)) == table


@pytest.mark.parametrize("table", ["00"])
def test_narrow_balance_regime_edge_executes(table) -> None:
    """The smallest tables reaching an otherwise-untaken balance arm."""
    balanced = esolangs.generate("INTERCAL", table, balance=True)
    assert _evaluate("INTERCAL", balanced, inputs=len(table).bit_length() - 1) == table


@pytest.mark.medium
def test_constants_reuse_one_variable_and_print_the_literal() -> None:
    for n, bit, options, template in constant_artifacts("INTERCAL", range(1, 13)):
        assert template.source.count(TEMPLATE_CHAR) == 2 * n
        if not options:
            assert template.source.count(".1 <-") == n
            assert f"READ OUT #{bit}" in template.source
            if n == 8:
                assert len(template.source) == 129
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            inputs = list(map(int, format(row, f"0{n}b")))
            program = esolangs.Language("INTERCAL").instantiate(template, inputs)
            assert len(program.source) == len(template.source)
            stream = ScriptedIO()
            machine = _Machine(program.source, stream)
            steps, _written = measure_run(machine, limit=n + 2)
            assert machine.halted
            assert steps == n + 2
            assert esolangs.read_answer("INTERCAL", stream.getvalue()) == bit
    assert three_input_corpus_size("INTERCAL") == 23649


def test_a_symmetric_table_packs_its_ones_with_a_select() -> None:
    """Majority of 12; a mask drops ignored inputs."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("INTERCAL", majority).source) == 115
    # Zero, three or four of inputs 0, 1, 3, 4, 5, 6 and 8 of 9: every row.
    table = "".join("10011000"[(r & 0b110111101).bit_count()] for r in range(512))
    artifact = esolangs.generate("INTERCAL", table)
    assert "$#1" in artifact.source
    assert "~#" in artifact.source.split("\n")[0]
    for r in range(512):
        bits = [r >> (8 - j) & 1 for j in range(9)]
        assert artifact.evaluate(bits).answer == table[r]


def test_the_walk_sets_ignored_inputs_aside() -> None:
    """Two adjacent ones among nine of eleven inputs, the outer ones ignored."""
    table = "".join(str(int("11" in f"{row >> 1 & 511:09b}")) for row in range(1 << 11))
    artifact = esolangs.generate("INTERCAL", table)
    assert ",1SUB" in artifact.source
    for row in random.Random(1).sample(range(1 << 11), 60):
        bits = [row >> (10 - at) & 1 for at in range(11)]
        assert artifact.evaluate(bits).answer == table[row]
