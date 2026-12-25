"""brainfuck generator tests."""

import random
from collections.abc import Iterable
from itertools import product

import pytest

import esolangs
from esolangs.debugger import make_vm
from esolangs.generation.machine import machine
from esolangs.generation.projection import SignedSum, read_at
from esolangs.generation.tape_walk import cancelled
from esolangs.languages.brainfuck import generator
from esolangs.languages.brainfuck.generator import brainfuck
from esolangs.languages.brainfuck.interpreter import run
from scripts.benchmark import WrittenState
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    constant_programs,
    three_input_corpus_size,
)
from tests.support.reference import REFERENCE


@pytest.mark.parametrize("blocks", [((1, 0), (1, 4)), ((2, 0), (1, 0)), ((3, 0),)])
def test_deferred_flags_require_ordered_distinct_levels(blocks) -> None:
    from esolangs.generation.shared_flag import flag_tree_body

    with pytest.raises(ValueError, match="deferred levels"):
        flag_tree_body("01101001", (0, 1, 2), 4, 6, shared_blocks=blocks)


def _answers(program: str, table: str, rows: Iterable[int]) -> None:
    """Check rows of ``table``, and that the byte after the inputs is left."""
    n = len(table).bit_length() - 1
    for row in rows:
        io = ReadFirstIO(f"{row:0{n}b}Q", expected=n)
        run(cancelled(program), io)
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("Q")


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6, 8, 10, 11])
def test_every_program_answers(n: int) -> None:
    """A dense table, all its inputs read and then every third of more ignored."""
    rng = random.Random(n)
    size = 1 << n
    table = f"{rng.getrandbits(size) | 1:0{size}b}"
    rows = range(size) if n < 6 else (0, 1, size // 3, size - 2, size - 1)
    wide = [at for at in range(n + n // 2 + 1) if at % 3 != 1][:n]
    for group in (1, 2, 4, 8):
        if size > 2 * group:
            _answers(generator._lookup(table, range(n), n, group), table, rows)
    if n < 7:
        inputs = wide[-1] + 2
        spread = "".join(
            table[int("".join(f"{row:0{inputs}b}"[at] for at in wide), 2)]
            for row in range(1 << inputs)
        )
        picked = rng.sample(range(1 << inputs), min(1 << inputs, 40))
        for group in (1, 2, 4, 8):
            if size > 2 * group:
                code = generator._lookup(table, wide, inputs, group)
                _answers(code, spread, picked)
        _answers(brainfuck(spread), spread, picked)


@pytest.mark.parametrize("weights", [(1, 1, 1), (1, 2, 4), (3, 0, 1), (2, -1, 1)])
def test_weighted_sums_answer(weights: tuple[int, ...]) -> None:
    """A negative weight counts its input's zero, and 0 ignores it."""
    sums = [
        sum(abs(w) * (bit == (w > 0)) for w, bit in zip(weights, bits, strict=True))
        for bits in product((0, 1), repeat=3)
    ]
    outputs = f"{random.Random(3).getrandbits(8) | 1:08b}"[: max(sums) + 1]
    table = "".join(outputs[at] for at in sums)
    _answers(generator._weighted(SignedSum(weights, 0, outputs)), table, range(8))


def test_the_walk_drops_ignored_inputs() -> None:
    """Two adjacent ones among inputs 1 to 5 of seven."""
    table = "".join(str(int("11" in f"{row >> 1 & 31:05b}")) for row in range(128))
    found = machine(read_at(table, range(1, 6), 7))
    assert found is not None
    _answers(generator._walk(found, set(range(1, 6)), 7), table, range(128))


def test_constants() -> None:
    from esolangs.languages.brainfuck.interpreter import _Machine

    for n, bit, _options, program in constant_programs("brainfuck", range(1, 13)):
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("brainfuck", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "Q", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = 0
            while not machine.halted:
                command = machine.code[machine.ind]
                machine.step()
                written.sample(machine.workspace_snapshot())
                steps += int(command in "+-<>[],.")
                assert steps <= n + 82 + int(bit)
            assert steps == n + 82 + int(bit)
            assert io.getvalue() == bit
            assert written.bits == 16 + len(program).bit_length() + n.bit_length()
            assert io.input_char() == ord("Q")
    assert three_input_corpus_size("brainfuck") == 21379


def test_level_moves_stay_under_their_price() -> None:
    """Writing k chunks moves a cell's level at most 2k + 1 in all, for every k.

    The future depends only on each level's cost less the least of them, and
    finitely many such vectors occur, so relaxing the excess over 2k to a
    fixed point covers every length.
    """
    from esolangs.generation.two_counters import TOP_LEVEL

    targets = [range(low, TOP_LEVEL + 1, 4) for low in range(4)]
    excess = {((0, 0),): 0}
    changed = set(excess)
    while changed:
        pending, changed = changed, set()
        for vector in pending:
            for target in targets:
                costs = [min(c + abs(h - g) for g, c in vector) for h in target]
                low = min(costs)
                key = tuple(zip(target, (c - low for c in costs), strict=True))
                value = excess[vector] + low - 2
                if value > excess.get(key, value - 1):
                    excess[key] = value
                    changed.add(key)
    assert max(excess.values()) == 1


@pytest.mark.medium
def test_later_inputs_move_the_walk_from_fourteen_inputs() -> None:
    table = f"{random.Random(1847).getrandbits(1 << 14):0{1 << 14}b}"
    program = esolangs.generate(REFERENCE, table).source
    assert len(program) == 18425
    for row in (0, 8191, 8192, 16383):
        vm = make_vm(REFERENCE, program, stdin=f"{row:014b}")
        count_steps(vm, 10_000_000)
        assert vm.output == table[row]
