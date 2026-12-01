"""SStack generator tests."""

import random
from collections.abc import Callable
from dataclasses import replace

import pytest

import esolangs
from esolangs import run as execute
from esolangs.debugger import make_vm
from esolangs.languages.sstack import generator as boolean
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime.io import ScriptedIO
from scripts import new_language
from scripts.benchmark import WrittenState
from tests.generators.boolean_runners import _runner
from tests.proofs.test_scaling_formulas import (
    check_exhaustive_four_input_size,
    check_exhaustive_size,
)
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_constant_output,
    assert_shared_program,
    constant_programs,
    measure_run,
)

run_sstack = _runner("sstack")


def test_screen_sharing_potential_is_mostly_below_the_label_reach() -> None:
    """At n=5, 82% of repeats have two rows; labels need two unread inputs.

    The size>=4 repeats save 4.0% of the plain tree.
    """
    from esolangs.languages.sstack.generator import _sstack_tree, sstack
    from tests.generators.sample_tables import five_input_sample

    def by_size(table: str) -> dict[int, int]:
        out: dict[int, int] = {}
        width = len(table)
        while width > 1:
            level = [table[i : i + width] for i in range(0, len(table), width)]
            live = [sub for sub in level if len(set(sub)) > 1]
            out[width] = out.get(width, 0) + len(live) - len(set(live))
            width //= 2
        return out

    sample = five_input_sample()
    totals: dict[int, int] = {}
    for table in sample:
        for size, count in by_size(table).items():
            totals[size] = totals.get(size, 0) + count
    assert (totals[2], totals[4], totals[8]) == (1229, 262, 3)
    assert totals[2] > 4 * (sum(totals.values()) - totals[2])  # over 80%
    plain = sum(len(_sstack_tree(table)[0]) for table in sample)
    shipped = sum(len(sstack(table)) for table in sample)
    assert (plain, shipped) == (89_400, 85_843)
    assert round(100 * (plain - shipped) / plain, 2) == 3.98


@pytest.mark.parametrize(
    ("table", "shared"), [("01101001", (0, 0)), ("00000000", (1, 0))]
)
def test_dispatch_prices_single_reachable_path_classes(table, shared) -> None:
    from esolangs.languages.sstack.generator import _sstack_tree

    program, bound = _sstack_tree(table, shared)
    for row, expected in enumerate(table):
        machine = make_vm("SStack", program, stdin=f"{row:03b}")
        commands = 0
        while not machine.halted and commands <= bound:
            machine.step()
            commands += 1
        assert machine.halted
        assert machine.output == expected
        assert commands <= bound


def test_every_two_input_table_on_every_row() -> None:
    assert_analysis_complement("SStack", "subtree_ids", "10")
    for code in range(16):
        table = f"{code:04b}"
        program = boolean.sstack(table)
        for row in range(4):
            assert run_sstack(program, list(f"{row:02b}")) == table[row], table


def test_a_full_tree_is_21_characters_a_node_and_3_a_leaf() -> None:
    """O(T): 21(T - 1) + 3T + 12 for the prologue, less 18 a ``01`` pair."""
    from esolangs.languages.sstack.generator import _sstack_tree

    for n in (1, 4, 6):
        parity = "".join(str(r.bit_count() % 2) for r in range(1 << n))
        plain, _ = _sstack_tree(parity)
        pairs = sum(parity[i : i + 2] == "01" for i in range(0, 1 << n, 2))
        assert len(plain) == 24 * (1 << n) - 9 - 18 * pairs
        assert len(boolean.sstack(parity)) <= len(plain)


def test_a_constant_subtree_still_reads_its_inputs() -> None:
    """The fold drops branches, never reads: a trailing read sees the next byte."""
    _check_constants()
    program = boolean.sstack("0" * 8 + "01" * 4)
    assert program.count(";d;") == 5  # 3 folded, 2 at nodes whose halves agree
    stdin = esolangs.encode_inputs("SStack", [0, 1, 1, 0]) + "B"
    assert execute("SStack", program + ";e;:e:", stdin=stdin).unwrap().output == "0B"


def test_popping_before_descent_admits_shared_parity_without_nested_test_bytes() -> (
    None
):
    from esolangs.languages.sstack.generator import _sstack_tree

    n = 6
    table = "".join(str(row.bit_count() % 2) for row in range(1 << n))
    program = boolean.sstack(table)
    assert len(program) < len(_sstack_tree(table)[0])
    for row, expected in enumerate(table):
        machine = make_vm("SStack", program, stdin=f"{row:06b}" + "B")
        commands = 0
        while not machine.halted and commands <= 7 * n + 3:
            machine.step()
            commands += 1
            test_stack = machine.snapshot()[1][0]
            assert test_stack is None or test_stack[1] is None
        assert machine.halted
        assert machine.output == expected
        assert commands <= 7 * n + 3
        assert machine.snapshot()[1][0] is None
        assert (
            execute("SStack", program + ";e;:e:", stdin=f"{row:06b}" + "B")
            .unwrap()
            .output
            == expected + "B"
        )


def test_the_program_is_only_sstack_glyphs() -> None:
    for table in ("10", "0110", "0001", "1" * 8):
        assert set(boolean.sstack(table)) <= set('"0123456789/;[]\\+~:abcd'), table


@pytest.mark.medium
def test_shared_residual_executes_within_ledger() -> None:
    from esolangs.languages.sstack.generator import _sstack_tree
    from esolangs.languages.sstack.interpreter import _parse

    a, b = "0001" * 16, "0110" * 16
    table = a + b + b + a
    plain, _ = _sstack_tree(table)
    assert_shared_program(
        "SStack",
        table,
        plain,
        59,
        lambda p: 6 * 8 + 12 + len(_parse(p)).bit_length() + (8).bit_length(),
    )


@pytest.mark.medium
def test_multiple_definitions_preserve_inputs_commands_and_workspace() -> None:
    from esolangs.generation.shared_block import _repeated_blocks
    from esolangs.languages.sstack.generator import _sstack_shared
    from esolangs.languages.sstack.interpreter import _parse

    n = 8
    a, b = "0001" * 16, "0110" * 16
    table = a + b + b + a
    blocks = tuple((depth, row) for depth, row, _ in _repeated_blocks(table))
    assert len(blocks) > 1
    program, limit = _sstack_shared(table, blocks)
    bound = 6 * n + 12 + len(_parse(program)).bit_length() + n.bit_length()
    for row, expected in enumerate(table):
        machine = make_vm("SStack", program, stdin=f"{row:08b}" + "B")
        commands, written = measure_run(machine, limit=limit)
        assert machine.halted
        assert machine.output == expected
        assert commands <= limit
        assert written.bits <= bound
        assert (
            execute("SStack", program + ";e;:e:", stdin=f"{row:08b}" + "B")
            .unwrap()
            .output
            == expected + "B"
        )


@pytest.mark.medium
def test_six_bit_labels_include_the_ascii_constants_and_last_label() -> None:
    from esolangs.generation.shared_block import _repeated_blocks
    from esolangs.languages.sstack.generator import _sstack_shared
    from esolangs.languages.sstack.interpreter import _parse

    n = 11
    rng = random.Random(77319)
    table = "".join(str(rng.randrange(2)) for _ in range(1 << n))
    found = tuple((depth, row) for depth, row, _ in _repeated_blocks(table))
    blocks = found[:63]
    assert len(blocks) == 63
    program, limit = _sstack_shared(table, blocks)
    bound = 6 * n + 12 + len(_parse(program)).bit_length() + n.bit_length()
    seen = set()
    for row in [0, len(table) - 1, *[blocks[i][1] for i in (47, 48, 62)]]:
        machine = make_vm("SStack", program, stdin=f"{row:011b}")
        written = WrittenState(_capture_workspace(machine))
        commands = 0
        while not machine.halted and commands <= limit:
            machine.step()
            state = machine.snapshot()
            written.sample(_capture_workspace(machine))
            commands += 1
            pending = state[1][4]
            if pending is not None:
                seen.add(pending[0])
        assert machine.halted
        assert machine.output == table[row]
        assert commands <= limit
        assert written.bits <= bound
    assert {48, 49, 63} <= seen
    assert _sstack_shared(table, (*blocks, found[63])) is None
    assert _sstack_shared(table, ()) is None


@pytest.mark.parametrize(
    ("table", "blocks", "message"),
    [
        ("01101001", ((-1, 0),), "nondecreasing depths"),
        ("01101001", ((2, 0),), "nondecreasing depths"),
        ("0110100110010110", ((2, 0), (1, 0)), "nondecreasing depths"),
        ("01101001", ((1, -1),), "aligned table spans"),
        ("01101001", ((1, 1),), "aligned table spans"),
        ("01101001", ((1, 8),), "aligned table spans"),
        ("01100110", ((1, 0), (1, 4)), "distinct nonconstant"),
        ("00000000", ((1, 0),), "distinct nonconstant"),
    ],
)
def test_invalid_shared_definitions_abort(table, blocks, message) -> None:
    from esolangs.languages.sstack.generator import _sstack_shared

    with pytest.raises(ValueError, match=message):
        _sstack_shared(table, blocks)


@pytest.mark.medium
def test_multiple_definitions_reduce_cap_program_within_ledger() -> None:
    from esolangs.generation.shared_block import repeated_block
    from esolangs.languages.sstack.generator import _sstack_tree
    from esolangs.languages.sstack.interpreter import _parse

    n = 16
    a, b = "0001" * (1 << (n - 4)), "0110" * (1 << (n - 4))
    table = a + b + b + a
    forms = [_sstack_tree(table), _sstack_tree(table, repeated_block(table))]
    previous = min((p for p, c in forms if c <= 7 * n + 3), key=len)
    ignored = ((1 << (n - 4)) - 1) << 2
    rows = [
        (prefix << (n - 2)) | suffix | padding
        for prefix in range(4)
        for suffix in range(4)
        for padding in (0, ignored)
    ]
    assert_shared_program(
        "SStack",
        table,
        previous,
        7 * n + 3,
        lambda p: 6 * n + 12 + len(_parse(p)).bit_length() + n.bit_length(),
        rows=rows,
    )


def _binary_bank(
    table: str,
    blocks: tuple[tuple[int, int], ...],
    build: Callable[[str], tuple[str, int]],
) -> tuple[str, int]:
    """Exercise one same-level bank without running candidate selection."""
    from esolangs.generation.helpers import subtree_ids
    from esolangs.languages.sstack.generator._binary import (
        _check_bank,
        _inline_metrics,
        _price,
        _render,
    )

    ids = subtree_ids(table)
    if len(blocks) < 2 or len({depth for depth, _ in blocks}) != 1:
        raise ValueError("a binary bank needs multiple definitions at one level")
    depth = blocks[0][0]
    rows = tuple(row for _, row in blocks)
    _check_bank(ids, depth, rows)
    metrics = _inline_metrics(ids)
    return _render(table, ids, metrics, _price(ids, metrics, depth, rows), build)


def _binary_bank_table() -> str:
    sequence = [*range(1, 66), *range(65, 0, -1), *range(1, 64), *range(63, 0, -1)]
    return "".join(f"{code:08b}" for code in sequence) * 32


@pytest.mark.medium
def test_binary_bank_shares_more_than_sixty_three_residuals_within_ledger() -> None:
    from esolangs.generation.shared_block import _repeated_blocks
    from esolangs.languages.sstack.generator import _sstack_tree
    from esolangs.languages.sstack.interpreter import _Machine, _parse

    table = _binary_bank_table()
    blocks = tuple(
        (depth, row) for depth, row, _ in _repeated_blocks(table) if depth == 13
    )
    assert len(blocks) == 64
    program, limit = _binary_bank(table, blocks, _sstack_tree)
    assert limit <= 115
    assert len(boolean.sstack(table)) <= len(program)
    ops = _parse(program)
    workspace = 108 + len(ops).bit_length() + (16).bit_length()
    # Parsing is immutable; every row starts with fresh native state and I/O.
    for _, first in blocks:
        for suffix in range(8):
            for padding in (0, 31 << 11):
                row = (first + suffix) | padding
                machine = _Machine(ops, ScriptedIO(f"{row:016b}" + "B"))
                commands, written = measure_run(machine, limit=limit)
                assert machine.halted
                assert machine.io.getvalue() == table[row]
                assert commands <= limit
                assert written.bits <= workspace
                assert machine.state[1][0] is None
                assert machine.state[1][4] is None
    assert (
        execute("SStack", program + ";e;:e:", stdin="1" * 16 + "B").unwrap().output
        == table[-1] + "B"
    )


@pytest.mark.parametrize(
    "words",
    [
        ("0001", "0110", "0000", "1111"),
        ("0001", "0010", "0110", "0000"),
        ("0001", "0110", "0000", "0000", "1111", "1111", "0001", "0110"),
    ],
)
def test_binary_codes_preserve_completed_outputs_and_fixed_digits(words) -> None:
    from esolangs.languages.sstack.generator import _sstack_tree

    table = "".join(words)
    n = len(table).bit_length() - 1
    first = {word: i for i, word in enumerate(words) if word not in ("0000", "1111")}
    blocks = tuple((n - 2, 4 * i) for i in first.values())
    program, limit = _binary_bank(table, blocks, _sstack_tree)
    for row, expected in enumerate(table):
        machine = make_vm("SStack", program, stdin=f"{row:0{n}b}" + "B")
        commands = 0
        while not machine.halted and commands <= limit:
            machine.step()
            commands += 1
        assert machine.halted
        assert machine.output == expected
        assert commands <= limit
        assert machine.snapshot()[1][4] is None
        assert (
            execute("SStack", program + ";e;:e:", stdin=f"{row:0{n}b}" + "B")
            .unwrap()
            .output
            == expected + "B"
        )


@pytest.mark.parametrize(
    ("table", "blocks", "message"),
    [
        ("01101001", (), "multiple definitions"),
        ("01101001", ((1, 0),), "multiple definitions"),
        ("01101001", ((0, 0), (1, 0)), "one level"),
        ("01101001", ((-1, 0), (-1, 4)), "bit budget"),
        ("01101001", ((2, 0), (2, 4)), "bit budget"),
        ("01101001", ((1, -1), (1, 4)), "aligned"),
        ("01101001", ((1, 1), (1, 4)), "aligned"),
        ("01101001", ((1, 0), (1, 8)), "aligned"),
        ("01100110", ((1, 0), (1, 4)), "distinct nonconstant"),
        ("00000110", ((1, 0), (1, 4)), "distinct nonconstant"),
        ("0001" * 32, tuple((5, 4 * i) for i in range(17)), "bit budget"),
    ],
)
def test_invalid_binary_banks_abort(table, blocks, message) -> None:
    from esolangs.languages.sstack.generator import _sstack_tree

    with pytest.raises(ValueError, match=message):
        _binary_bank(table, blocks, _sstack_tree)


def test_binary_selector_rejects_inadmissible_or_unprofitable_banks() -> None:
    from esolangs.languages.sstack.generator import _sstack_tree
    from esolangs.languages.sstack.generator._binary import best_binary_bank

    assert best_binary_bank("0" * 16, _sstack_tree, 100, 1000) is None
    table = _binary_bank_table()
    assert best_binary_bank(table, _sstack_tree, 0, 10**9) is None
    assert best_binary_bank(table, _sstack_tree, 115, 1) is None
    assert best_binary_bank(table, _sstack_tree, 115, 10**9) is not None


def test_binary_selector_skips_a_bank_whose_word_exceeds_the_workspace_budget() -> None:
    from esolangs.generation.shared_block import _repeated_blocks
    from esolangs.languages.sstack.generator import _sstack_tree
    from esolangs.languages.sstack.generator._binary import best_binary_bank

    sequence = [*range(256), *range(255, -1, -1)]
    table = "".join(f"{code:08b}" for code in sequence)
    assert sum(depth == 9 for depth, _, _ in _repeated_blocks(table)) == 254
    assert best_binary_bank(table, _sstack_tree, 0, 10**9) is None


def test_binary_bank_refuses_a_drifted_inline_builder(monkeypatch) -> None:
    from esolangs.languages.sstack.generator import _sstack_tree

    def drifted(table):
        program, commands = _sstack_tree(table)
        return program, commands + 1

    with pytest.raises(ValueError, match="builder disagrees"):
        _binary_bank("00010110", ((1, 0), (1, 4)), drifted)

    from esolangs.languages.sstack.generator._binary import _price

    def drifted_price(*args):
        plan = _price(*args)
        return replace(plan, metric=replace(plan.metric, chars=plan.metric.chars + 1))

    monkeypatch.setattr(
        "esolangs.languages.sstack.generator._binary._price", drifted_price
    )
    with pytest.raises(ValueError, match="emitted SStack bank disagrees"):
        _binary_bank("00010110", ((1, 0), (1, 4)), _sstack_tree)


def test_check_runs_the_formula_case_bounds_measures() -> None:
    nodes = new_language.quick_tests("SStack")
    # The per-push cases, for resources and for size: n <= 2 and the first
    # arity above it.
    for kind in ("workspace_formulas_hold", "size_formulas_hold"):
        assert [node.rpartition(kind)[2] for node in nodes if kind in node] == [
            "[SStack-1]",
            "[SStack-2]",
            "[SStack-3]",
        ]
    assert new_language.bounds("SStack", range(1, 2))[0][:4] == (1, 9, 23, 19)


def _check_constants() -> None:
    from esolangs.languages.sstack.interpreter import run

    for n, bit, _options, program in constant_programs("SStack", range(1, 13)):
        for row in ("0" * n, "1" * n):
            io = ReadFirstIO(row + "7", expected=n)
            assert_constant_output(run, program, io, bit, n)
            assert io.input_char() == ord("7")


@pytest.mark.parametrize("n", [1, 2, 3])
def test_exhaustive_small_source_size(n: int) -> None:
    check_exhaustive_size("SStack", n)


@pytest.mark.medium
def test_exhaustive_four_input_size() -> None:
    check_exhaustive_four_input_size("SStack")
