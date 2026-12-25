"""Very logical esolang generator tests."""

import dataclasses
import random

import esolangs
from esolangs.languages.very_logical_esolang.generator import _numeral, lookup, walk
from esolangs.languages.very_logical_esolang.interpreter import run as interpret
from esolangs.runtime.io import ScriptedIO
from tests.support.evaluation import _evaluate

LANGUAGE = "Very logical esolang"


def _answers(table: str, source: str) -> str:
    program = dataclasses.replace(esolangs.generate(LANGUAGE, table), source=source)
    return _evaluate(LANGUAGE, program, None, inputs=len(table).bit_length() - 1)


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
    source = lookup(padded)
    for row in range(1 << 6):
        io = _LateIO(f"{row:06b}")
        interpret(source, io)
        assert (io.getvalue(), io.position()) == (padded[row], 6)
        assert io.past_end == 1


class _LateIO(ScriptedIO):
    """Fail on output before the last input is read."""

    def _write(self, value: str) -> None:
        assert self.position() == 6
        super()._write(value)


def test_a_numeral_iterates_its_count() -> None:
    """``N (? I I) 1`` reads N bits before the 1 prints."""
    for count in range(1, 18):
        io = ScriptedIO("0" * 20)
        interpret(f"{_numeral(count)}(?II)1I", io)
        assert (io.getvalue(), io.position()) == ("1", count)
