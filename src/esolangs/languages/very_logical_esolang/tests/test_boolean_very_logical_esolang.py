"""Very logical esolang generator tests."""

import dataclasses
import random

import esolangs
from esolangs.languages.very_logical_esolang.generator import (
    classed,
    counted,
    lookup,
    signed,
    walk,
)
from esolangs.languages.very_logical_esolang.interpreter import run as interpret
from esolangs.runtime.io import ScriptedIO
from tests.support.evaluation import _evaluate
from tests.support.generator_support import assert_halves_in_step

LANGUAGE = "Very logical esolang"


def _table(outputs: str, n: int, run: range) -> str:
    """Index ``outputs`` by the ones among the inputs in ``run``, MSB first."""
    return "".join(
        outputs[sum(row >> (n - 1 - i) & 1 for i in run)] for row in range(1 << n)
    )


def _answers(table: str, source: str) -> str:
    program = dataclasses.replace(esolangs.generate(LANGUAGE, table), source=source)
    return _evaluate(LANGUAGE, program, None, inputs=len(table).bit_length() - 1)


def test_the_counted_window_prints_the_output_at_the_one_count() -> None:
    """The tree undercuts the window below nine inputs, so its text runs here."""
    for outputs, n, run in (
        ("01", 2, range(1, 2)),
        ("011", 2, range(2)),
        ("0110", 3, range(3)),
        ("00101", 4, range(4)),
        ("010011", 5, range(5)),
        # Ignored inputs before and after the run.
        ("0100", 6, range(1, 4)),
        ("101", 5, range(3, 5)),
    ):
        table = _table(outputs, n, run)
        source = counted(table)
        if len(run) < 2:
            assert source is None
            continue
        assert source is not None
        assert _answers(table, source) == table, (outputs, n)
        assert source.count("?II") == n - len(run)


def test_the_counted_window_needs_one_run_of_symmetric_inputs() -> None:
    assert counted(_table("011", 4, range(0, 4, 3))) is None  # a gap
    assert counted("00010111" + "11101000") is None  # not symmetric
    assert counted("0000") is None


def test_a_symmetric_table_ships_the_window_from_nine_inputs() -> None:
    majority = "".join(str(int(row.bit_count() > 4)) for row in range(1 << 9))
    assert esolangs.generate(LANGUAGE, majority).source == counted(majority)
    assert len(counted(majority) or "") == 621


def _by_runs(runs: tuple[int, ...], seed: int) -> str:
    """A random output for each count of ones in every run, last input first."""
    rng, outputs = random.Random(seed), {}
    table = ""
    for row in range(1 << sum(runs)):
        key, rest = (), row
        for run in runs:
            key, rest = (*key, (rest & (1 << run) - 1).bit_count()), rest >> run
        table += outputs.setdefault(key, rng.choice("01"))
    return table


def test_a_window_by_runs_drops_a_weight_at_one_end() -> None:
    """Other routes undercut it below ten inputs, so its text runs here."""
    for runs in ((3, 2), (2, 3), (2, 2, 2)):
        table = _by_runs(runs, 3)
        source = classed(table)
        assert source is not None
        assert _answers(table, source) == table, runs
    assert classed(_by_runs((3, 1, 2), 3)) is None  # a run of one
    table = _by_runs((5, 5), 1)
    assert esolangs.generate(LANGUAGE, table).source == classed(table)


def test_a_walk_reads_once_past_the_input() -> None:
    """The walk's leftovers go to one read at the end of input, on every row."""
    for n in (2, 5):
        table = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << n))
        source = walk(table, 10**4)
        assert source is not None
        assert _answers(table, source) == table
        for row in range(1 << n):
            io = ScriptedIO(f"{row:0{n}b}")
            interpret(source, io)
            assert (io.position(), io.past_end) == (n, 1)


def test_a_stored_answer_prints_after_ignored_last_inputs() -> None:
    """The answer is chosen at input 4, but two bits are still to be read."""
    table = _by_runs((2, 2), 3)
    padded = "".join(answer * 4 for answer in table)
    routes = [lookup(padded), counted(_table("01101", 6, range(4)))]
    routes += [classed(padded), *signed(padded)]
    assert len(routes) > 3
    for source, answers in zip(
        routes, [padded, _table("01101", 6, range(4)), *[padded] * 9], strict=False
    ):
        assert source is not None
        for row in range(1 << 6):
            io = _LateIO(f"{row:06b}")
            interpret(source, io)
            assert (io.getvalue(), io.position()) == (answers[row], 6)
            assert io.past_end == 1


class _LateIO(ScriptedIO):
    """Fail on output before the last input is read."""

    def _write(self, value: str) -> None:
        assert self.position() == 6
        super()._write(value)


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Very logical esolang", 882)
