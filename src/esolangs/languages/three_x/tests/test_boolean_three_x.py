"""three_x generator tests."""

import itertools
from fractions import Fraction

import pytest

import esolangs
from esolangs.languages.three_x import generator as boolean
from esolangs.languages.three_x.generator import (
    _constant,
    _Emitter,
    _gain,
    _Kind,
    _shared_blocks,
    _three_x_emit,
    _three_x_ordered,
    _Top,
)
from esolangs.languages.three_x.tests.formulas import _key
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import state_bits
from tests.proofs.test_scaling_formulas import check_exhaustive_four_input_size
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import assert_constant_output, evaluate_generated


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


class TestThreeX:
    def test_identity_program_structure(self) -> None:
        """The 01 table reads a bit and stores it before printing."""
        assert_analysis_complement("3x", "read_at")
        for table in ("01", "0110"):
            program = boolean.three_x(table)
            assert program.startswith("?")
            assert program.endswith("!")
            assert ("(" in program) == (table == "0110")

    def test_reordering_only_shrinks(self) -> None:
        """No table comes out longer than the identity order's program."""
        for i in range(256):
            table = format(i, "08b")
            identity = _three_x_ordered(table, (0, 1, 2))
            assert len(boolean.three_x(table)) <= len(identity)

    def test_unimproved_tables_keep_their_emission(self) -> None:
        """A table no reorder helps emits exactly what it emitted before."""
        for table in ("01101001", "00000001"):
            assert boolean.three_x(table) == _three_x_ordered(table, (0, 1, 2))

    def test_reads_stay_in_stream_order(self) -> None:
        """Only the store target moves, so the input stream is consumed the same."""
        table = "00010111"
        for perm in ((0, 1, 2), (2, 1, 0), (1, 2, 0)):
            program = _three_x_ordered(table, perm)
            head = program[: program.index("(")] if "(" in program else program
            assert head.count("?") == 3
            # the reads are the first thing the program does
            assert program.startswith("?")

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
        program = boolean.three_x("0001")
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
        program = boolean.three_x("0" * 16 + "1" * 16)
        assert program.count("(") < 40

    def test_deep_names_keep_full_tree_growth_linear(self) -> None:
        """The shortest variable names sit at the most repeated depths."""
        parity7 = "".join(str(i.bit_count() & 1) for i in range(2**7))
        parity8 = "".join(str(i.bit_count() & 1) for i in range(2**8))
        assert len(boolean.three_x(parity8)) < 2 * len(boolean.three_x(parity7))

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
        program = boolean.three_x("0011")
        assert "(" not in program

    def test_repeated_blocks_are_written_once(self) -> None:
        """Three copies of one block cost one block, and the program still runs."""
        from esolangs.languages.three_x.interpreter import run

        a, b = "0010110111010001", "1101001000101110"
        table = a + a + b + a
        program = boolean.three_x(table)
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


def _octet_prices(states: tuple[str, ...]) -> dict[str, int]:
    prices: dict[str, int] = {}
    for mask, state, top in itertools.product(range(256), states, _Top):
        emitter = _Emitter(f"{mask:08b}", [0, 1, 2], ())
        emitter.top = top
        emitter.build(0, 8, 0, (state,))
        cost = 0
        for piece in emitter.pieces:
            if piece.kind is _Kind.TEXT:
                cost += len(piece.text)
            elif piece.kind is _Kind.RESULT:
                cost += 1
            else:
                assert piece.kind is _Kind.BIT
                cost += len(_constant(3 - piece.depth))
        octet = emitter.table
        prices[octet] = max(cost, prices.get(octet, 0))
    return prices


def test_plain_octet_body_ceiling() -> None:
    prices = _octet_prices(("", "0", "1"))
    assert max(prices.values()) == 87
    assert max(_octet_prices(("1",)).values()) == 85
    contenders = [octet for octet, price in prices.items() if price >= 86]
    assert len(contenders) == 2
    finalists = itertools.product(contenders, repeat=4)
    assert max(len(boolean.three_x("".join(parts))) for parts in finalists) == 546


@pytest.mark.slow
def test_six_input_octet_ceiling() -> None:
    first = _octet_prices(("1",))
    rest = _octet_prices(("", "0", "1"))

    def candidates(prefix: str, budget: int):
        if len(prefix) == 64:
            yield prefix
            return
        for octet, cost in (rest if prefix else first).items():
            loss = 87 - cost
            if loss > budget:
                continue
            table = prefix + octet
            # Equal halves fold away at least one whole octet allowance.
            if any(
                len(table) % (2 * width) == 0
                and table[-2 * width : -width] == table[-width:]
                for width in (8, 16, 32)
            ):
                continue
            yield from candidates(table, budget - loss)

    # Beating 972 leaves at most nine characters of the 982 budget unused.
    count = longest = 0
    for table in candidates("", 9):
        count += 1
        longest = max(longest, len(boolean.three_x(table)))
    assert (count, longest) == (136640, 957)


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
    assert len(esolangs.generate("three_x", table).source) == size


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

    shared = boolean.three_x(core)
    monkeypatch.setattr(
        boolean,
        "subtree_ids",
        lambda table: [[0] * (1 << d) for d in range(len(table).bit_length())],
    )
    assert boolean._shared_blocks(core, 5) == ()
    assert len(boolean.three_x(core)) > len(shared)
    assert evaluate_generated("3x", core) == core


@pytest.mark.medium
def test_exhaustive_four_input_size() -> None:
    check_exhaustive_four_input_size("3x")
