"""Covers :mod:`esolangs.languages.bfstack.generator`."""

import random

import pytest

import esolangs
from esolangs import run
from esolangs.languages.bfstack import generator
from esolangs.languages.bfstack.descriptor import LANGUAGE
from esolangs.languages.bfstack.interpreter import _Machine
from esolangs.registry._certification import load as load_certification
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_an_ignored_input_costs,
    assert_every_row,
    assert_saved_rows,
    constant_programs,
)


def _random(n: int, seed: int = 0) -> str:
    return f"{random.Random(seed or n).getrandbits(1 << n):0{1 << n}b}"


def _answers(program: str, n: int, rows: range) -> str:
    found = ""
    for row in rows:
        io = ScriptedIO(f"{row:0{n}b}Q")
        machine = _Machine(program, io)
        while not machine.halted:
            machine.step()
        assert io.input_char() == ord("Q")  # every input read, and no more
        found += io.getvalue()
    return found


@pytest.mark.medium
def test_small_tables_answer_every_row() -> None:
    total = 0
    for n in range(1, 4):
        rows = range(1 << n)
        for value in range(1 << (1 << n)):
            table = f"{value:0{1 << n}b}"
            program = generator.bfstack(table)
            total += len(program) * (n == 3)
            assert _answers(program, n, rows) == table
    assert total == 46_131


@pytest.mark.medium
def test_the_byte_index_does_not_wrap() -> None:
    """Eight inputs index at most 255, and ten and eleven branch or hold codes."""
    language = esolangs.Language("BFStack")
    for witness in construction_boundaries(language.name)["eight_input_index"]:
        table = witness.table()
        rows = (0, 1, len(table) // 2, len(table) - 1)
        assert_saved_rows(language, language.generate(table), table, rows)

    places = [1 << k for k in reversed(range(8))]
    for table in ("1" * 252 + "0110", "0" * 255 + "1", "1" + "0" * 255):
        source = generator._summed(places, table)
        for row in range(256):
            io = ScriptedIO(f"{row:08b}")
            machine = _Machine(source, io)
            while not machine.halted:
                command = machine.code[machine.ind]
                if command == "+":
                    assert machine.stk[-1] < 255
                elif command == "-":
                    assert machine.stk[-1] > 0
                machine.step()
            assert io.getvalue() == table[row]


@pytest.mark.medium
@pytest.mark.parametrize("n", [3, 5, 8, 11, 12])
def test_codes_answer_with_inputs_ignored_anywhere(n: int) -> None:
    """Skips before, among and after the reads, in blocks and above them."""
    for used in (
        range(n),
        [at for at in range(n) if at not in (0, n - 1)],
        [at for at in range(n) if at not in (1, n - 2)],
    ):
        if len(used) < 3:
            continue
        # Seed 40 draws tables that read all their inputs.
        inner = _random(len(used), 40)
        table = "".join(
            inner[int("".join(f"{row:0{n}b}"[at] for at in used), 2)]
            for row in range(1 << n)
        )
        program = generator._coded(*generator.input_weights(table, n))
        assert program is not None
        rows = range(0, 1 << n, max(1, (1 << n) // 97))
        assert _answers(program, n, rows) == "".join(table[row] for row in rows)


def test_every_pattern_of_four_rows_has_one_code() -> None:
    cyclic = generator._PATTERNS + generator._PATTERNS[:3]
    assert len({cyclic[at : at + 4] for at in range(16)}) == 16


def test_an_ignored_input_is_read_and_dropped() -> None:
    """``,<``, in a table that no walk answers shorter."""
    assert_an_ignored_input_costs("BFStack", 8, 2, inner=_random(8))


@pytest.mark.medium
def test_one_loop_walks_every_input() -> None:
    """Inputs ignored before, between and after the ones it reads."""
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert len(generator.bfstack(adjacent)) == 180
    rules = (
        lambda row: row & row >> 1 > 0,
        lambda row: row % 5 == 0,
        lambda row: row % 5 > 0,
        lambda row: row.bit_count() % 3 > 1,
    )
    for rule in rules:
        for kept in ([0, 1, 2, 3], [1, 3, 4, 5], [0, 3, 6, 7]):
            n = kept[-1] + 1 + (kept[0] > 0)
            table = "".join(
                str(int(rule(int("".join(f"{row:0{n}b}"[at] for at in kept), 2))))
                for row in range(1 << n)
            )
            walk = generator._walk(table, n)
            assert walk is not None
            assert walk.rindex(",") < walk.index(".")  # reads, then prints
            rows = range(0, 1 << n, 1 if n < 5 else 5)
            assert _answers(walk, n, rows) == "".join(table[row] for row in rows)


def test_a_walk_past_a_byte_is_not_tried(monkeypatch: pytest.MonkeyPatch) -> None:
    """The states fit twice in a cell, or four times round an ignored input."""
    table = "".join(str(int(row % 5 == 0)) for row in range(1 << 6))
    split = "".join(table[row >> 4 << 3 | row & 7] for row in range(1 << 7))
    for size, both in ((20, True), (19, False)):
        monkeypatch.setattr(generator, "_BYTE", size)
        assert generator._walk(table, 6) is not None
        assert (generator._walk(split, 7) is not None) == both
    monkeypatch.setattr(generator, "_BYTE", 9)
    assert generator._walk(table, 6) is None


def test_constants_read_every_input_and_print() -> None:
    for n, bit, options, program in constant_programs("BFStack", range(1, 13)):
        length = n + 50 + int(bit)
        if not options:
            assert len(program) == length
        peak = 0
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("BFStack", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "7", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = count_steps(machine, 999, written=written)
            assert io.getvalue() == bit
            assert io.past_end == 0
            assert io.input_char() == ord("7")
            if not options:
                assert steps == length
                peak = max(peak, written.bits)
        if not options:
            assert peak == 6 + 6 * n + length.bit_length() + n.bit_length()


@pytest.mark.medium
def test_dense_tables_answer_around_a_block() -> None:
    for n in (7, 8, 9, 12):
        table = _random(n)
        if n < 9:
            assert_every_row("BFStack", table)
        rows = range(0, 1 << n, max(1, (1 << n) // 97))
        program = generator.bfstack(table)
        assert _answers(program, n, rows) == "".join(table[row] for row in rows)


def test_the_certified_payload_drops_the_input_cursor() -> None:
    machine = _Machine(",.", ScriptedIO("A"))
    machine.step()
    machine.step()
    assert machine.halted
    state = machine.snapshot()
    assert state[-1] > 0
    payload = load_certification(LANGUAGE).payload
    assert payload is not None
    assert payload(state) == (*state[:3], 0)
    assert payload((*state[:-1], 100)) == payload(state)
    assert run("BFStack", ",.", stdin="A").unwrap().output == "A"
