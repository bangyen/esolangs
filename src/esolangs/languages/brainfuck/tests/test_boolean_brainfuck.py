"""brainfuck generator tests."""

import random

import pytest

import esolangs
from esolangs.debugger import make_vm
from esolangs.languages.brainfuck.interpreter import run
from scripts.benchmark import WrittenState
from tests.proofs.test_scaling_formulas import check_exhaustive_four_input_size
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    constant_programs,
    measure_run,
    three_input_corpus_size,
)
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
def test_every_lookup_answers_within_its_bounds(n: int) -> None:
    from esolangs.generation.algebraic import affine_form
    from esolangs.generation.projection import essential_inputs, read_at
    from esolangs.generation.raw_index import filled_gaps
    from esolangs.languages.brainfuck.lookup import counted as spell
    from esolangs.languages.brainfuck.lookup import (
        counted_lookup,
        lookups,
        parity_lookup,
    )
    from esolangs.languages.brainfuck.proof_formulas import scaling_terms

    used = set()
    for table in _tables(n):
        kept = essential_inputs(table, n)
        if not kept:
            continue
        programs = [("shipped", esolangs.generate(REFERENCE, table).source)]
        assert len(programs[0][1]) <= scaling_terms(n, "")["F"]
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


@pytest.mark.parametrize("n", range(3, 14))
def test_gapped_lookup_stays_within_its_size_bound(n: int) -> None:
    """A pair costs at most one unit whichever of the four codings wins."""
    from esolangs.languages.brainfuck.lookup import WIDEST, gapped_lookup
    from esolangs.languages.brainfuck.proof_formulas import gapped_bounds

    pairs = 1 << (n - 1)
    rng = random.Random(n)
    for halvings in range(WIDEST.bit_length()):
        if not 1 <= n - 1 - halvings <= 8:
            continue
        bound = gapped_bounds(n, halvings).chars
        for weights in ((1, 1, 1, 1), (1, 0, 1, 0), (0, 1, 0, 1)):
            codes = rng.choices(("00", "01", "11", "10"), weights, k=pairs)
            table = "".join(codes)
            program = gapped_lookup(table, list(range(n)), n, 1 << halvings)
            assert 0.75 * bound <= len(program) <= bound


@pytest.mark.medium
def test_a_wrapped_walk_stays_within_the_step_and_tape_bounds() -> None:
    """Leaving leading rows out walks 255 strides for the row before them."""
    from esolangs.languages.brainfuck.lookup import gapped_lookup
    from esolangs.languages.brainfuck.proof_formulas import gapped_bounds

    table = "00" * 8 + "1000" * 11 + "0111"
    for halvings in (0, 2):
        bound = gapped_bounds(6, halvings)
        program = gapped_lookup(table, list(range(6)), 6, 1 << halvings, wrap=True)
        most = 0
        for row in (0, 16):
            vm = make_vm(REFERENCE, program, stdin=f"{row:06b}")
            commands, written = measure_run(vm, limit=bound.steps)
            assert vm.output == table[row]
            most = max(most, commands)
            assert written.bits <= bound.tape + sum(
                value.bit_length() for value in (bound.pointer, 6, len(program))
            )
        assert most > bound.steps // 3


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
    assert three_input_corpus_size("brainfuck") == 29368


@pytest.mark.slow
def test_exhaustive_four_input_size() -> None:
    check_exhaustive_four_input_size("brainfuck")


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
def test_two_counters_stay_within_their_bounds(n: int) -> None:
    from esolangs.generation.two_counters import two_counter_lookup
    from esolangs.languages.brainfuck.proof_formulas import counter_bounds

    bound = counter_bounds(n)
    table = _swinging_table(n)
    program = two_counter_lookup(table, n)
    assert 0.96 * bound.chars <= len(program) <= bound.chars
    size = 1 << n
    for row in (0, 1, size // 3, size - 2, size - 1):
        vm = make_vm(REFERENCE, program, stdin=f"{row:0{n}b}")
        commands, written = measure_run(vm, limit=bound.steps)
        assert vm.halted
        assert vm.output == table[row]
        assert commands <= bound.steps
        assert written.bits <= bound.tape + sum(
            value.bit_length() for value in (bound.pointer, n, len(program))
        )


@pytest.mark.medium
def test_later_inputs_move_the_walk_from_fourteen_inputs() -> None:
    from esolangs.languages.brainfuck.proof_formulas import step_terms

    table = f"{random.Random(1847).getrandbits(1 << 14):0{1 << 14}b}"
    program = esolangs.generate(REFERENCE, table).source
    assert len(program) == 17868
    for row in (0, 8191, 8192, 16383):
        vm = make_vm(REFERENCE, program, stdin=f"{row:014b}")
        count_steps(vm, step_terms(14, "")["E"])
        assert vm.output == table[row]
