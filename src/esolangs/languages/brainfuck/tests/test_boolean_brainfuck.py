"""brainfuck generator tests."""

import random

import pytest

import esolangs
from esolangs.debugger import make_vm
from esolangs.languages.brainfuck.interpreter import run
from scripts.benchmark import WrittenState
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    constant_programs,
    three_input_corpus_size,
)
from tests.support.held_walks import check_held_walks
from tests.support.reference import REFERENCE


@pytest.mark.parametrize("blocks", [((1, 0), (1, 4)), ((2, 0), (1, 0)), ((3, 0),)])
def test_deferred_flags_require_ordered_distinct_levels(blocks) -> None:
    from esolangs.generation.shared_flag import flag_tree_body

    with pytest.raises(ValueError, match="deferred levels"):
        flag_tree_body("01101001", (0, 1, 2), 4, 6, shared_blocks=blocks)


def _tables(n: int) -> list[str]:
    """Return tables for each route: dense, blank at an end, counted, affine."""
    rows = range(1 << n)
    rng = random.Random(n)
    dense = f"{rng.getrandbits(1 << n):0{1 << n}b}"
    odd = rng.randrange(1 << n)
    mask = rng.randrange(1, 1 << n)
    return [
        dense,
        "0" * (3 << n - 2) + dense[: 1 << n - 2],
        dense[: 1 << n - 2] + "1" * (3 << n - 2),
        "".join(dense[row & ~mask] for row in rows),
        "".join("01"[row == odd] for row in rows),
        "".join("01"[row != odd] for row in rows),
        "".join(dense[row.bit_count()] for row in rows),
        "".join(str((row & mask).bit_count() & 1) for row in rows),
        "".join(str(1 - (row & mask).bit_count() % 2) for row in rows),
    ]


@pytest.mark.medium
@pytest.mark.parametrize("n", [2, 3, 4, 5, 6, 8, 10])
def test_every_lookup_answers(n: int) -> None:
    from esolangs.generation.algebraic import affine_form
    from esolangs.generation.projection import essential_inputs, read_at
    from esolangs.generation.raw_index import filled_gaps
    from esolangs.languages.brainfuck.lookup import counted as spell
    from esolangs.languages.brainfuck.lookup import (
        counted_lookup,
        lookups,
        parity_lookup,
    )

    used = set()
    for table in _tables(n):
        kept = essential_inputs(table, n)
        if not kept:
            continue
        programs = [("shipped", esolangs.generate(REFERENCE, table).source)]
        if (form := affine_form(table, n)) is not None:
            programs.append(("parity", parity_lookup(kept, n, form.bias)))
        counted = counted_lookup(read_at(table, kept, n), kept, n, spell)
        if counted is not None:
            programs.append(("counted", counted))
        for places in filled_gaps(kept):
            programs += [
                ("walk", code) for code in lookups(read_at(table, places, n), places, n)
            ]
        used.update(name for name, _ in programs)
        size = 1 << n
        rows = range(size) if n < 6 else (0, 1, size // 3, size - 2, size - 1)
        for _, program in programs:
            for row in rows:
                io = ReadFirstIO(f"{row:0{n}b}Q", expected=n)
                run(program, io)
                assert io.getvalue() == table[row]
                assert io.input_char() == ord("Q")
    assert used == {"shipped", "parity", "counted", "walk"}


@pytest.mark.slow
def test_a_wrapped_walk_answers() -> None:
    """Leaving leading rows out walks 255 strides for the row before them."""
    from esolangs.languages.brainfuck.lookup import gapped_lookup

    table = "00" * 8 + "1000" * 11 + "0111"
    for halvings in (0, 2):
        program = gapped_lookup(table, list(range(6)), 6, 1 << halvings, wrap=True)
        for row in (0, 16):
            vm = make_vm(REFERENCE, program, stdin=f"{row:06b}")
            count_steps(vm, 10_000_000)
            assert vm.output == table[row]
    check_held_walks(REFERENCE, flat=False)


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
    assert three_input_corpus_size("brainfuck") == 20865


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


def _swinging_table(n: int) -> str:
    """Every pair swings two levels a chunk; one change keeps inputs essential."""
    from esolangs.generation.two_counters import chunk_inputs

    cells = 1 << (n - 1 - chunk_inputs(n))
    chunks = (1 << n) // (2 * cells)
    pairs = ("00", "10", "11", "01")
    return "".join(
        pairs[(2 * chunk + cell + (chunk == chunks - 1 and cell == 0)) % 4]
        for chunk in range(chunks)
        for cell in range(cells)
    )


@pytest.mark.parametrize("n", [8, 9, 10])
def test_two_counters_answer(n: int) -> None:
    from esolangs.generation.two_counters import two_counter_lookup

    table = _swinging_table(n)
    program = two_counter_lookup(table, n)
    size = 1 << n
    for row in (0, 1, size // 3, size - 2, size - 1):
        vm = make_vm(REFERENCE, program, stdin=f"{row:0{n}b}")
        count_steps(vm, 10_000_000)
        assert vm.output == table[row]


@pytest.mark.medium
def test_later_inputs_move_the_walk_from_fourteen_inputs() -> None:
    table = f"{random.Random(1847).getrandbits(1 << 14):0{1 << 14}b}"
    program = esolangs.generate(REFERENCE, table).source
    assert len(program) == 17868
    for row in (0, 8191, 8192, 16383):
        vm = make_vm(REFERENCE, program, stdin=f"{row:014b}")
        count_steps(vm, 10_000_000)
        assert vm.output == table[row]
