"""three_x generator tests."""

import itertools
from fractions import Fraction

import pytest

import esolangs
from esolangs.generation.projection import InputProjection
from esolangs.languages.three_x import generator as boolean
from esolangs.languages.three_x.generator import (
    _constant,
    _gain,
    _shared_blocks,
    _three_x_build,
    _three_x_emit,
    _three_x_ordered,
)
from esolangs.languages.three_x.tests.formulas import _key
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import state_bits
from tests.proofs.test_scaling_formulas import check_exhaustive_four_input_size
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import assert_constant_output, evaluate_generated
from tests.support.witness_tables import dense


def _grammar_level(length: int, memo: dict[int, dict[Fraction, str]]) -> dict:
    """Oracle: constants whose shortest ``3 | C C C x`` program is ``length`` long."""
    if length in memo:
        return memo[length]
    if length == 1:
        memo[1] = {Fraction(3): "3"}
        return memo[1]
    lower = {size: _grammar_level(size, memo) for size in range(1, length)}
    seen = set().union(*lower.values())
    fresh: dict[Fraction, str] = {}
    for first, divisors in lower.items():
        for second, subtracted in lower.items():
            tops = lower.get(length - 1 - first - second)
            if tops is None:
                continue
            for a, code_a in divisors.items():
                if a == 0:
                    continue
                for b, code_b in subtracted.items():
                    for c, code_c in tops.items():
                        value = (c - b) / a
                        if value not in seen and value not in fresh:
                            fresh[value] = code_a + code_b + code_c + "x"
    memo[length] = fresh
    return fresh


def _evaluate(code: str) -> Fraction:
    """Evaluate a ``C ::= 3 | C C C x`` program with exact rationals."""
    stack: list[Fraction] = []
    for char in code:
        if char == "3":
            stack.append(Fraction(3))
        else:
            c, b, a = stack.pop(), stack.pop(), stack.pop()
            stack.append((c - b) / a)
    (value,) = stack
    return value


def _tree(table: str) -> str:
    n = len(table).bit_length() - 1
    essential = boolean.essential_inputs(table, n)
    return _three_x_build(
        boolean.read_at(table, essential, n), tuple(range(n)), essential, n
    )


class TestThreeX:
    def test_stack_lookup_reads_projected_inputs(self) -> None:
        assert_analysis_complement("3x", "read_at")
        for table in ("01", "0110", "0011", "00010111"):
            program = boolean.three_x(table)
            assert program.startswith("3333xv")
            assert program.count("?") == len(table).bit_length() - 1
            assert evaluate_generated("3x", table) == table

    def test_race_keeps_shorter_conjunction_tree(self) -> None:
        table = "0" * 1023 + "1"
        assert boolean.three_x(table) == _tree(table)
        assert len(boolean.three_x(table)) == 472

    def test_every_input_order_computes_the_table(self) -> None:
        """The permuted build computes the original table on the original stream."""

        from esolangs.languages.three_x.interpreter import run

        def permuted(table: str, perm: tuple[int, ...]) -> str:
            out = []
            for row in range(8):
                src = 0
                for k in range(3):
                    src |= ((row >> (2 - k)) & 1) << (2 - perm[k])
                out.append(table[src])
            return "".join(out)

        for table in ("00010111", "01101001", "11110000", "10101010"):
            for perm in itertools.permutations(range(3)):
                program = _three_x_ordered(permuted(table, perm), perm)
                for combo in range(8):
                    bits = [(combo >> (2 - k)) & 1 for k in range(3)]
                    io = ScriptedIO("\n".join(str(b) for b in bits) + "\n")
                    run(program, io)
                    assert io.getvalue().strip() == table[combo], f"{table} {perm}"

    def test_uses_input_variables(self) -> None:
        """Each input bit is read into a distinct variable."""
        program = _tree("0001")
        assert program.count("?") == 2
        assert "333x" in program  # the constant-0 encoding appears
        assert "3333x3x" in program  # the constant-1 encoding appears

    def test_constant_table_has_no_override_blocks(self) -> None:
        """When every row equals the default, no ( ... ) guards are emitted."""
        _check_constants()
        assert "(" not in boolean.three_x("0" * 4)
        assert "(" not in boolean.three_x("1" * 4)
        assert boolean.three_x("0" * (2**7)).count("?") == 7

    def test_shared_tree_prefix_sharing(self) -> None:
        """Differing combos share prefix guards instead of repeating them."""
        # top-half n=5: 16 zero-rows all share MSB=0.  A full tree has
        # 31 guard nodes; independent chains would emit 16 * 5 = 80.
        program = _tree("0" * 16 + "1" * 16)
        assert program.count("(") < 40

    def test_deep_names_keep_full_tree_growth_linear(self) -> None:
        """The shortest variable names sit at the most repeated depths."""
        parity7 = "".join(str(i.bit_count() & 1) for i in range(2**7))
        parity8 = "".join(str(i.bit_count() & 1) for i in range(2**8))
        assert len(_tree(parity8)) < 2 * len(_tree(parity7))

    def test_constants_are_distinct_grammar_programs(self) -> None:
        """Every key is a ``3 | C C C x`` program; no two share a value."""
        values = [_evaluate(_constant(k)) for k in range(3000)]
        assert len(set(values)) == len(values)  # a key has to be distinct

    def test_constant_lengths_are_closed_form(self) -> None:
        """Key ``k`` costs ``4 + 3 * (bit_length(k) - 1)`` characters; key 0 is 3."""
        assert _constant(0) == "3"
        for k in range(1, 3000):
            assert len(_constant(k)) == 4 + 3 * (k.bit_length() - 1)

    def test_constants_match_the_grammar_enumeration_lengths(self) -> None:
        """Against the shortest-first enumeration: equal for 16 keys, 3 longer by 41."""
        memo: dict[int, dict[Fraction, str]] = {}
        oracle: list[str] = []
        length = 0
        while len(oracle) < 41:
            length += 1
            oracle.extend(_grammar_level(length, memo).values())
        mine = [len(_constant(k)) for k in range(41)]
        assert mine[:16] == [len(c) for c in oracle[:16]]
        assert all(m <= len(c) + 3 for m, c in zip(mine, oracle[:41], strict=True))

    def test_constants_run_to_their_value(self) -> None:
        """The interpreter agrees with the exact evaluation for the first 40 keys."""
        from esolangs.languages.three_x.interpreter import run

        for k in range(40):
            io = ScriptedIO("")
            run(_constant(k) + "!", io)
            assert Fraction(io.getvalue().strip()) == _evaluate(_constant(k))

    def test_share_gain_prices_uses_and_rows(self) -> None:
        """One use never pays; more uses of a longer block pay more."""
        assert _gain(64, 1) < 0
        assert _gain(4, 2) < 0 < _gain(16, 8)
        assert _gain(16, 8) < _gain(32, 8)

    def test_bit_copies_replace_a_guarded_pair(self) -> None:
        """A subtree that *is* one of its bits collapses to one write."""
        # The identity on input 1 at n=2: no guard, one copy of the stored bit.
        program = _tree("0011")
        assert "(" not in program

    def test_repeated_blocks_are_written_once(self) -> None:
        """Three copies of one block cost one block, and the program still runs."""
        from esolangs.languages.three_x.interpreter import run

        a, b = "0010110111010001", "1101001000101110"
        table = a + a + b + a
        program = _tree(table)
        plain = _three_x_emit(table, tuple(range(6)), list(range(6)), 6, ())
        assert len(program) < 0.9 * len(plain)
        for combo in range(64):
            io = ScriptedIO("\n".join(str((combo >> (5 - k)) & 1) for k in range(6)))
            run(program, io)
            assert io.getvalue().strip() == table[combo]


def test_three_x_keys_fit_their_bound() -> None:
    """K(i) covers the 41 first keys, every key through n = 20."""
    for i in range(1, 42):
        assert state_bits(_evaluate(_constant(i - 1)), {}) <= _key(i), i


@pytest.mark.parametrize("ignored", [(), (0,), (4,), (7,), (2, 7)])
def test_every_block_count_answers(
    monkeypatch: pytest.MonkeyPatch, ignored: tuple[int, ...]
) -> None:
    """Any split between blocks and entries agrees, and the shipped is shortest."""
    from esolangs.languages.three_x.interpreter import run

    n = 8
    used = [i for i in range(n) if i not in ignored]
    core = dense(len(used))
    table = "".join(
        core[int("".join(f"{row:0{n}b}"[i] for i in used), 2)] for row in range(1 << n)
    )
    projected = InputProjection(n, tuple(used), core).weighted()
    shipped = len(boolean._pair_lookup(projected))
    for looped in range(len(used) - 1):
        monkeypatch.setattr(boolean, "block_inputs", lambda _, h=looped: h)
        program = boolean._pair_lookup(projected)
        assert len(program) >= shipped
        for row in range(0, 1 << n, 5):
            io = ScriptedIO(" ".join(f"{row:0{n}b}"))
            run(program, io)
            assert io.getvalue() == table[row]


def test_each_pair_takes_each_symbol() -> None:
    """Every ranking of the four pairs decodes both bits of each."""
    from esolangs.languages.three_x.interpreter import run

    for order in itertools.permutations(("00", "01", "10", "11")):
        table = order[0] * 5 + order[1] * 4 + order[2] * 4 + order[3] * 3
        program = boolean._pair_lookup(
            InputProjection(5, tuple(range(5)), table).weighted()
        )
        for row, answer in enumerate(table):
            io = ScriptedIO(" ".join(f"{row:05b}"))
            run(program, io)
            assert io.getvalue() == answer


@pytest.mark.parametrize(
    ("table", "size"),
    [
        # The repeated zero blocks are not shared; the repeated mixed one is.
        ("0001100000011000000110000000000000000000000000000000000000000000", 366),
        # The sharing gain charges 7 characters a row.
        ("1101110011011101110011011101110111001101110111011100110011001101", 565),
        # Four-row blocks are candidates for sharing.
        ("1011000000001011111111111011101111111011101100000000101100001011", 497),
    ],
)
def test_block_sharing_sizes(table: str, size: int) -> None:
    assert len(_tree(table)) == size


def _check_constants() -> None:
    from esolangs.languages.three_x.interpreter import run

    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("3x", bit * (1 << n), **options).source
                for row in ("0" * n, "1" * n):
                    io = ReadFirstIO(
                        esolangs.encode_inputs("3x", [int(b) for b in row]) + " 7",
                        expected=n,
                    )
                    assert_constant_output(run, program, io, bit, n)
                    assert io.input_num() == 7


@pytest.mark.medium
def test_initial_shared_block_and_ignored_inputs_execute(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from esolangs.generation.helpers import subtree_ids
    from esolangs.languages.three_x.interpreter import run

    core = "01101001" * 3 + "00000000"
    assert boolean.subtree_ids is subtree_ids
    shares = _shared_blocks(core, 5)
    assert shares == (core[:8],)
    for n, used in ((5, list(range(5))), (6, list(range(5))), (8, list(range(3, 8)))):
        perm = tuple(range(n))
        plain = _three_x_emit(core, perm, used, n, ())
        shared = _three_x_emit(core, perm, used, n, shares)
        assert len(shared) == 310 + n - 5 < len(plain)
        table = "".join(
            core[int("".join(f"{row:0{n}b}"[i] for i in used), 2)]
            for row in range(1 << n)
        )
        for program in (plain, shared, boolean.three_x(table)):
            for row, expected in enumerate(table):
                bits = [int(bit) for bit in f"{row:0{n}b}"]
                io = ReadFirstIO(esolangs.encode_inputs("3x", bits) + "7\n", expected=n)
                run(program, io)
                assert (io.getvalue(), io.reads, io.input_num()) == (expected, n, 7)

    shared = _tree(core)
    monkeypatch.setattr(
        boolean,
        "subtree_ids",
        lambda table: [[0] * (1 << d) for d in range(len(table).bit_length())],
    )
    assert boolean._shared_blocks(core, 5) == ()
    assert len(_tree(core)) > len(shared)
    assert evaluate_generated("3x", core) == core


@pytest.mark.medium
def test_exhaustive_four_input_size() -> None:
    check_exhaustive_four_input_size("3x")
