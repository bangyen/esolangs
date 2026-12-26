"""Very logical esolang generator tests."""

import dataclasses
import random

import esolangs
from esolangs.generation.projection import readings
from esolangs.languages.very_logical_esolang.generator import (
    _times,
    lookup,
    very_logical_esolang,
    walk,
)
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


def test_an_answer_prints_after_the_last_input() -> None:
    """Entries of two rows, in a lookup and a tree, ignored last inputs or not."""
    table = _by_runs((2, 2), 3)
    padded = "".join(answer * 4 for answer in table)
    for rows in (table, padded):
        n = len(rows).bit_length() - 1
        lookups = [lookup(rows, kept, n) for kept in readings(rows, n)]
        for source in (*lookups, very_logical_esolang(rows)):
            for row, answer in enumerate(rows):
                io = _LateIO(f"{row:0{n}b}")
                interpret(source, io)
                assert (io.getvalue(), io.position()) == (answer, n)
                assert io.past_end == 1


class _LateIO(ScriptedIO):
    """Fail on output before the last input is read."""

    def _write(self, value: str) -> None:
        assert self.position() == len(self._source)
        super()._write(value)


def test_a_term_is_repeated_by_its_count() -> None:
    """``N (? I I)`` over a bare 1 reads N bits before the 1 prints."""
    for count in range(1, 18):
        io = ScriptedIO("0" * 20)
        interpret(f"{_times(count - 1, 'CI(1I)')}(?II)", io)
        assert (io.getvalue(), io.position()) == ("1", count)
