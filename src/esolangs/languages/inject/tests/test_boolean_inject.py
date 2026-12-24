"""inject generator tests."""

import random
from collections import Counter
from itertools import pairwise

import pytest

import esolangs
from esolangs.generation.machine import machine
from esolangs.generation.projection import input_weights
from esolangs.generation.wrap import balance_score
from esolangs.languages.inject import generator as boolean
from tests.generators.boolean_runners import _runner
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_parity_at_most_doubles,
    constant_programs,
    measure_run,
    three_input_corpus_size,
)
from tests.support.held_walks import check_walks

run_inject = _runner("inject", newline=True)


class TestInject:
    """The loop, and the chunked lookup of narrow and square layouts."""

    def test_balanced_random_table_is_chunked_square(self) -> None:
        """Random n=12: ~sqrt(T)-wide chunks, ~sqrt(T) lines (default: 686 wide)."""
        table = f"{random.Random(12).getrandbits(1 << 12):04096b}"
        program = esolangs.generate("inject", table, balance=True).source
        assert balance_score(str(program)) == (438, 5494, 270)

    def test_every_label_occurs_exactly_twice(self) -> None:
        """Inject's labels are strictly two-occurrence: an open and a close."""
        for table in ("01", "0001", "0110", "01101001", "11110000"):
            counts = Counter(
                line
                for line in boolean.inject(table).splitlines()
                if line.endswith(";")
            )
            assert all(v == 2 for v in counts.values()), (table, counts)
            assert all(len(label) == 2 for label in counts)

    @pytest.mark.parametrize("width", [1, 40, 80])
    def test_chunked_lookup_executes_every_row(self, width: int) -> None:
        """Leaf escapes join one postlude without losing the selected chunk."""

        for n in (5, 6, 7):
            table = "".join(str((row * 73 + row // 3) & 1) for row in range(1 << n))
            plain = boolean.inject(table)
            program = esolangs.generate("Inject", table, width=width).source
            assert max(map(len, program.splitlines())) <= max(width, 22)
            assert program == plain or program.count("readto ") == n
            if max(map(len, plain.splitlines())) <= width:
                assert program == plain
            for row in range(1 << n):
                assert run_inject(program, list(f"{row:0{n}b}")) == table[row] + "\n"

    def test_chunked_lookup_drops_ignored_inputs(self) -> None:
        """Input 2 of 7 is read and never tested; the table is indexed without it."""
        small = "".join(str((row * 73 + row // 3) & 1) for row in range(64))
        table = "".join(small[r >> 1 & 32 | r & 31] for r in range(128))
        # The default may take the narrower tree; test the banded lookup itself.
        program = boolean._inject_banded(input_weights(table, 7))
        assert program.count("readto ") == 7
        full = small + small[::-1]
        assert len(program) < 0.7 * len(boolean._inject_banded(input_weights(full, 7)))
        for row in range(128):
            assert run_inject(program, list(f"{row:07b}")) == table[row] + "\n"

    def test_chunked_source_growth_is_linear(self) -> None:
        sizes = [
            len(boolean.inject("01101001" * (2 ** (n - 3)), 1)) for n in (9, 10, 11)
        ]
        assert all(b <= 2 * a for a, b in pairwise(sizes))


@pytest.mark.medium
def test_leading_ignored_inputs_are_read_ahead_of_the_loop() -> None:
    inner = "".join(str(int(row.bit_count() == 1)) for row in range(32))
    base = len(boolean.inject(inner))
    for ignored in (1, 2):
        table = inner * (1 << ignored)
        program = boolean.inject(table)
        assert len(program) == base + len("readto c\n") * ignored
        for row in range(0, len(table), 5):
            bits = list(f"{row:0{5 + ignored}b}")
            assert run_inject(program, bits) == table[row] + "\n"


@pytest.mark.medium
def test_parity_source_at_most_doubles_per_input() -> None:
    assert_parity_at_most_doubles(boolean.inject, range(11, 15))


def test_a_width_the_program_exactly_fills_keeps_the_program() -> None:
    rng = random.Random(6)
    table = "".join(rng.choice("01") for _ in range(64))
    program = esolangs.generate("Inject", table).source
    widest = max(map(len, program.splitlines()))
    assert widest == 64
    assert esolangs.generate("Inject", table, width=widest).source == program
    assert len(esolangs.generate("Inject", table, width=widest - 1).source) == 686


@pytest.mark.medium
def test_constant_scratch_reuse_reads_first_and_preserves_the_next_line() -> None:
    from esolangs.languages.inject.interpreter import _Machine

    for n, bit, _options, program in constant_programs("Inject", range(1, 13)):
        assert len(program) == 9 * n + 20
        assert program.splitlines().count("readto c") == n
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs(
                "Inject", list(map(int, format(row, f"0{n}b")))
            )
            stream = ReadFirstIO(stdin + "Q\n", expected=n)
            machine = _Machine(program, stream)
            steps, _written = measure_run(machine, limit=n + 7)
            assert machine.halted
            assert steps == n + 7
            assert stream.getvalue() == bit + "\n"
            assert stream.input_str() == "Q"
    assert three_input_corpus_size("Inject") == 25578


def test_packed_symbols_expand_to_their_rows() -> None:
    """Every symbol expands, with a remainder kept as digits."""
    from esolangs.languages.inject.interpreter import run
    from tests.interpreters.runner import run_program

    bits = "".join(f"{value:05b}" for value in range(32)) + "101"
    lines, text = boolean._packed(bits)
    assert len(text) == 32 + 3
    program = "\n".join([*lines, "send t", "t;", text, "t;"])
    assert run_program(run, program, "").strip() == bits


@pytest.mark.medium
def test_walks_answer_every_row() -> None:
    for n in (4, 5):
        check_walks("Inject", lambda t, _: [boolean._walk(machine(t))], 1, arity=n)
