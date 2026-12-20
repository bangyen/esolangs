"""brainfuck generator tests."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs.debugger import make_vm
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.proofs.test_scaling_formulas import check_exhaustive_four_input_size
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_saved_rows,
    assert_shared_program,
    constant_programs,
    evaluate_generated,
    measure_run,
    three_input_corpus_size,
)
from tests.support.reference import REFERENCE


@pytest.mark.medium
def test_affine_stream_all_small_coefficients_within_ledger() -> None:
    from esolangs.languages.brainfuck.generator import _affine_stream

    assert_analysis_complement("brainfuck", "affine_form", "0110100110010110")
    _check_constants()
    _check_zero_guards()
    admitted = 0
    for n in range(1, 6):
        for mask in range(1 << n):
            for bias in (0, 1):
                table = "".join(
                    str((row & mask).bit_count() % 2 ^ bias) for row in range(1 << n)
                )
                source = _affine_stream(table)
                if source is None:
                    continue
                admitted += 1
                for row, expected in enumerate(table):
                    vm = make_vm(REFERENCE, source, stdin=f"{row:0{n}b}")
                    commands, written = measure_run(vm, limit=69 * n + 44)
                    assert vm.halted
                    assert vm.output == expected
                    assert commands <= 69 * n + 44
                    assert (
                        written.bits
                        <= 2 * n
                        + 6
                        + (2 * n).bit_length()
                        + n.bit_length()
                        + len(source).bit_length()
                    )
    assert admitted > 0
    assert _affine_stream("0001") is None


@pytest.mark.medium
def test_affine_stream_reduces_cap_parity_within_ledger() -> None:
    from esolangs.languages.brainfuck.generator import _bf_ordered

    n = 16
    table = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    previous = _bf_ordered(table, tuple(range(n)))
    assert_shared_program(
        REFERENCE,
        table,
        previous,
        69 * n + 44,
        lambda p: (
            2 * n + 6 + (2 * n).bit_length() + n.bit_length() + len(p).bit_length()
        ),
        rows=[0, 1, 2, 3, 32767, 32768, 65534, 65535],
    )


@pytest.mark.parametrize("blocks", [((1, 0), (1, 4)), ((2, 0), (1, 0)), ((3, 0),)])
def test_deferred_flags_require_ordered_distinct_levels(blocks) -> None:
    from esolangs.generation.shared_flag import flag_tree_body

    with pytest.raises(ValueError, match="deferred levels"):
        flag_tree_body("01101001", (0, 1, 2), 4, 6, shared_blocks=blocks)


@pytest.mark.medium
def test_multiple_residuals_reduce_guarded_parity_within_ledger() -> None:
    assert_analysis_complement("brainfuck", "flag_tree_body", "0001")
    with pytest.MonkeyPatch.context() as patch:
        _check_shared_body_must_be_strictly_shorter(patch)
    from esolangs.generation.shared_block import repeated_block
    from esolangs.generation.shared_flag import flag_tree_body

    n = 10
    residual = "".join(str(row.bit_count() & 1) for row in range(1 << (n - 4)))
    table = "0" * (15 * len(residual)) + residual
    body, _ = flag_tree_body(
        table, tuple(range(n)), 2 * (n - 1), 2 * n, shared=repeated_block(table)
    )
    previous = ">>".join("," + "-" * 48 for _ in range(n)) + body + "+" * 48 + "."
    # The word lookup now wins this table on wider tape; check the tree.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(
            "esolangs.languages.brainfuck.generator.shorter_lookup",
            lambda _table, _n, incumbent: incumbent,
        )
        assert len(esolangs.generate(REFERENCE, table).source) < len(previous)
        assert_shared_program(
            REFERENCE,
            table,
            previous,
            69 * n + 44,
            lambda p: (
                2 * n + 6 + (2 * n).bit_length() + n.bit_length() + len(p).bit_length()
            ),
            rows=[
                *range(15 * len(residual), len(table)),
                *[prefix * len(residual) + len(residual) - 1 for prefix in range(15)],
            ],
        )


@pytest.mark.medium
@pytest.mark.parametrize("n", [2, 3, 6])
def test_literal_counter_consumes_inputs_within_revised_bounds(n: int) -> None:
    from esolangs.languages.brainfuck.generator import brainfuck

    if n == 2:
        _check_literal_counter_cutoff()

    size = 1 << n
    for exceptional in (0, size // 3, size - 1):
        product = "0" * exceptional + "1" + "0" * (size - exceptional - 1)
        for table in (product, product.translate(str.maketrans("01", "10"))):
            source = brainfuck(table)
            for row, expected in enumerate(table):
                vm = make_vm(REFERENCE, source, stdin=f"{row:0{n}b}")
                commands, written = measure_run(vm, limit=75 * n + 49)
                assert vm.halted
                assert vm.output == expected
                assert vm.snapshot()[-1] == n
                assert commands <= 75 * n + 49
                assert written.bits <= (
                    max(7 * n, 2 * n + 7)
                    + (2 * n).bit_length()
                    + n.bit_length()
                    + len(source).bit_length()
                )


def _check_literal_counter_cutoff() -> None:
    from esolangs.languages.brainfuck import generator

    language = esolangs.Language(REFERENCE)
    witnesses = construction_boundaries(language.name)["literal_counter_arity_cutoff"]
    for witness in witnesses:
        n, table = witness.arity, witness.table()
        with patch.object(
            generator, "_counter_reads", wraps=generator._counter_reads
        ) as counter:
            artifact = language.generate(table)
        assert counter.call_count == 2 * int(n == 2)
        restored = language.from_json(language.to_json(artifact))
        prepared = language.prepare(restored)
        for row, expected in enumerate(table):
            result = prepared.evaluate([int(bit) for bit in f"{row:0{n}b}"])
            assert result.answer == expected
            assert result.observation.input_reads == n


def _check_constants() -> None:
    from esolangs.languages.brainfuck.interpreter import _Machine

    language = esolangs.Language(REFERENCE)
    for witness in construction_boundaries(language.name)[
        "constant_ascii_counter_cutoff"
    ]:
        table = witness.table()
        artifact = language.generate(table)
        assert (">++++++[>++++++++<-]>" in artifact.source) == (witness.arity == 2)
        assert_saved_rows(language, artifact, table, range(len(table)))

    for n, bit, _options, program in constant_programs("brainfuck", range(2, 13)):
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
    assert three_input_corpus_size("brainfuck") == 63555


def _check_zero_guards() -> None:
    from esolangs.languages.brainfuck.interpreter import _Machine

    inverted = False
    for n, used in ((3, (0, 1, 2)), (5, (1, 3)), (7, (0, 4, 6))):
        table = "".join(
            str(int(any((row >> (n - i - 1)) & 1 for i in used)))
            for row in range(1 << n)
        )
        for options in ({}, {"width": 1}, {"balance": True}):
            source = esolangs.generate("brainfuck", table, **options).source
            inverted |= "-[+" in "".join(source.split())
            for row in (0, 1, (1 << n) - 1):
                io = ReadFirstIO(f"{row:0{n}b}Q", expected=0)
                io.expected = n
                machine = _Machine(source, io)
                written = WrittenState(machine.workspace_snapshot())
                commands = 0
                while not machine.halted:
                    command = machine.code[machine.ind]
                    machine.step()
                    written.sample(machine.workspace_snapshot())
                    commands += int(command in "+-<>[],.")
                    assert commands <= 75 * n + 49
                assert io.getvalue() == table[row]
                assert io.reads == n
                assert io.past_end == 0
                assert io.input_char() == ord("Q")
                assert written.bits <= (
                    max(7 * n, 2 * n + 7)
                    + (2 * n).bit_length()
                    + n.bit_length()
                    + len(source).bit_length()
                )
    assert inverted


def _check_shared_body_must_be_strictly_shorter(monkeypatch) -> None:
    import importlib

    from esolangs.generation.helpers import move_text
    from esolangs.generation.shared_flag import shared_flag_tree
    from esolangs.languages.brainfuck.interpreter import _Machine

    module = importlib.import_module("esolangs.languages.brainfuck.generator")
    assert module.shared_flag_tree is shared_flag_tree
    monkeypatch.setattr(
        module,
        "shared_flag_tree",
        lambda _table, _perm, start, result, **_kw: (
            move_text(start, result, ">", "<") + "+",
            abs(result - start) + 1,
        ),
    )
    assert evaluate_generated("brainfuck", "0001") == "1111"
    table, order, tail = "0011", (0, 1), "+" * 48 + "."
    monkeypatch.setattr(module, "shared_flag_tree", lambda *_a, **_k: None)
    plain = module._tree_for(table, order, tail)
    header = ">>".join("," + "-" * 48 for _ in order)
    body = plain[len(header) : -len(tail)] + "><"
    # An admitted alternative may be equivalent while its text is longer.
    monkeypatch.setattr(
        module, "shared_flag_tree", lambda *_a, **kw: (body, kw["command_budget"])
    )
    assert module._tree_for(table, order, tail) == plain
    for source in (plain, header + body + tail):
        for row in range(4):
            io = ScriptedIO(f"{row:02b}")
            machine = _Machine(source, io)
            count_steps(machine, 69 * 2 + 44)
            assert io.getvalue() == table[row]


@pytest.mark.parametrize("position", [0, 3, 5, 6])
def test_pair_lookup_reads_discarded_bytes_in_order(position: int) -> None:
    from esolangs.languages.brainfuck.tests.resource_witnesses import resource_tables

    word = resource_tables(6)[-1]
    stride = 1 << (6 - position)
    table = "".join(
        word[(row // (2 * stride)) * stride + row % stride] for row in range(128)
    )
    language = esolangs.Language(REFERENCE)
    program = language.generate(table)
    assert len(program.source) == len(language.generate(word).source) + 1
    assert_saved_rows(language, program, table, range(len(table)))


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
    from esolangs.languages.brainfuck.lookup import counter_widths

    cells = 1 << counter_widths(n)[2]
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
    from esolangs.languages.brainfuck.lookup import counter_widths
    from esolangs.languages.brainfuck.proof_formulas import counter_bounds

    bound = counter_bounds(n, counter_widths(n))
    table = _swinging_table(n)
    program = two_counter_lookup(table, n, counter_widths)
    assert 0.97 * bound.chars <= len(program) <= bound.chars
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


def test_two_counters_answer_with_ignored_inputs() -> None:
    from esolangs.generation.two_counters import two_counter_lookup
    from esolangs.languages.brainfuck.lookup import counter_widths

    for ignored in [(), (0,), (1,), (9,), (2, 8)]:
        used = [i for i in range(10) if i not in ignored]
        inner = f"{random.Random(5).getrandbits(1 << len(used)):0{1 << len(used)}b}"
        table = "".join(
            inner[int("".join(f"{row:010b}"[i] for i in used), 2)]
            for row in range(1024)
        )
        program = two_counter_lookup(table, 10, counter_widths)
        assert len(esolangs.generate(REFERENCE, table).source) == len(program)
        for row in range(0, 1024, 41):
            vm = make_vm(REFERENCE, program, stdin=f"{row:010b}")
            measure_run(vm, limit=6000)
            assert vm.halted
            assert vm.output == table[row]


@pytest.mark.medium
def test_two_counters_fork_into_chains_from_sixteen_inputs() -> None:
    from esolangs.languages.brainfuck.lookup import counter_widths
    from esolangs.languages.brainfuck.proof_formulas import counter_bounds

    table = f"{random.Random(1847).getrandbits(1 << 16):0{1 << 16}b}"
    program = esolangs.generate(REFERENCE, table).source
    assert len(program) == 70147
    for row in (0, 32767, 32768, 65535):
        vm = make_vm(REFERENCE, program, stdin=f"{row:016b}")
        count_steps(vm, counter_bounds(16, counter_widths(16)).steps)
        assert vm.output == table[row]
