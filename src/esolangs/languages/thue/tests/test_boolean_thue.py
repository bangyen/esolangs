"""Generated Thue programs answer right in every order of their rewrites."""

import random
import re
from collections.abc import Iterable
from itertools import pairwise, product
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.grid import grid_width
from esolangs.generation.projection import essential_inputs
from esolangs.languages.thue import generator as boolean
from esolangs.languages.thue.generator import thue
from esolangs.languages.thue.interpreter import _advance, _Machine, _matches, _parse
from esolangs.languages.thue.interpreter import run as run_thue
from esolangs.languages.thue.symmetric import symmetric
from esolangs.runtime.io import ScriptedIO
from esolangs.runtime.randomness import Seeded
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_saved_rows,
    constant_programs,
)
from tests.support.witness_tables import dense, parity
from tests.support.witness_tables import row_bits as _bits

type _Rules = tuple[tuple[str, str], ...]


def _random(n: int, seed: int) -> str:
    return f"{random.Random(seed).getrandbits(1 << n):0{1 << n}b}"


def _tables(n: int) -> list[str]:
    return [f"{value:0{1 << n}b}" for value in range(1 << (1 << n))]


def _apart(state: str, rules: _Rules) -> bool:
    """Whether no two rewrites possible in ``state`` share a character, one reads."""
    present = set(state)
    live = tuple(rule for rule in rules if present.issuperset(rule[0]))
    spans = sorted((at, at + len(live[i][0])) for i, at in _matches(state, live))
    if any(start < end for (_, end), (start, _) in pairwise(spans)):
        return False
    return sum(state.count(lhs) for lhs, rhs in live if rhs == ":::") <= 1


def _every_order(program: str, table: str, rows: Iterable[int]) -> None:
    """Every order prints the row's answer once, after the last of its reads."""
    n = len(table).bit_length() - 1
    rules, start = _parse(program)
    for row in rows:
        lines = f"{row:0{n}b}"
        seen = {(start, 0, "")}
        waiting, ends = list(seen), set()
        while waiting:
            state, read, output = waiting.pop()
            if not (matches := _matches(state, rules)):
                ends.add((read, output))
            for match in matches:
                reads = rules[match[0]][1] == ":::"
                after, out = _advance(
                    state, rules, match, lines[read] if reads else None
                )
                assert not out or read + reads == n, (program, row)
                then = after, read + reads, output + (out or "")
                if then not in seen:
                    seen.add(then)
                    waiting.append(then)
        assert ends == {(n, table[row])}, (program, row)


def _every_next(program: str, state: str, read: int, lines: str, seed: int) -> str:
    """Take each rewrite possible in ``state``, finish each seeded; return the answer.

    Every branch must print one answer, the same, after the last of its reads.
    """
    rules, _ = _parse(program)
    rng = random.Random(seed)
    answers = set()
    for first in _matches(state, rules):
        now, done, output, match = state, read, "", first
        for _ in range(64 * len(program) + 64 * len(lines)):
            reads = rules[match[0]][1] == ":::"
            now, out = _advance(now, rules, match, lines[done] if reads else None)
            done += reads
            assert not out or done == len(lines), (program, lines)
            output += out or ""
            if not (matches := _matches(now, rules)):
                break
            match = rng.choice(matches)
        assert not _matches(now, rules), (program, lines)
        answers.add((done, output))
    assert len(answers) <= 1, (program, lines, answers)
    return answers.pop()[1] if answers else ""


def _run_checked(program: str, table: str, rows: Iterable[int], seed: int = 0) -> None:
    """Run each row seeded; rewrites that overlap must agree in every order.

    A program whose rewrites stay apart answers the same in every order
    (docs/proofs/thue-order.md); one whose rewrites overlap anywhere is checked
    directly: every order of every row to four inputs, and past four every
    rewrite possible at every state of the run, each finished seeded.
    """
    n = len(table).bit_length() - 1
    for row in rows:
        lines = f"{row:0{n}b}"
        io = ScriptedIO("\n".join(lines))
        machine = _Machine(program, io, Seeded(row + seed))
        states = []
        for _ in range(8 * len(table) + 8 * n + 10):
            if machine.halted:
                break
            states.append((machine.state, io.reads))
            machine.step()
        assert machine.halted
        assert (io.getvalue(), io.reads) == (table[row], n), (table, row)
        if all(_apart(state, machine.rules) for state, _ in states):
            continue
        if n <= 4:
            _every_order(program, table, (row,))
            continue
        for state, read in states:
            answer = _every_next(program, state, read, lines, seed)
            assert answer == table[row], (program, row, state)


def _may_overlap(program: str, n: int) -> bool:
    """Whether two rewrites may share a character, or two reads wait, in a run.

    A screen: left sides that can overlap in some string, or a state of the
    first-match run of some row with two reading rewrites possible.
    """
    rules, start = _parse(program)
    lefts = [lhs for lhs, _ in rules]
    for i, a in enumerate(lefts):
        for j, b in enumerate(lefts):
            if (i != j and b in a) or any(a.endswith(b[:k]) for k in range(1, len(b))):
                return True
    reading = [lhs for lhs, rhs in rules if rhs == ":::"]
    for row in range(1 << n):
        lines, state, read = f"{row:0{n}b}", start, 0
        while matches := _matches(state, rules):
            if sum(map(state.count, reading)) > 1:
                return True
            reads = rules[matches[0][0]][1] == ":::"
            state, _ = _advance(
                state, rules, matches[0], lines[read] if reads else None
            )
            read += reads
    return False


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "every order of every row of every four-input table whose rewrites may overlap"
)
def test_every_order_on_every_table_to_four_inputs() -> None:
    overlapping = 0
    for table in _tables(4):
        if _may_overlap(program := thue(table), 4):
            _every_order(program, table, range(16))
            overlapping += 1
    assert overlapping


def test_overlapping_rewrites_are_caught() -> None:
    """Controls: rules that race on one digit fail; an eager marker is checked."""
    racing = "S::=:::\n0::=~0\n0::=~1\n1::=~1\n::=\nS"
    _run_checked(racing.replace("0::=~1\n", ""), "01", (0, 1))
    with pytest.raises(AssertionError):
        _run_checked(racing, "01", (0,))
    with pytest.raises(AssertionError):
        _every_next(racing, "0", 1, "0", 0)
    with pytest.raises(AssertionError):
        _run_checked("ab::=b\nba::=~0\n::=\naba", "00", (0,))
    program = boolean._written(boolean._layouts("0110")[0], None)
    _run_checked(program, "0110", range(4))
    eager = program.replace("Ma::=Ia\nMb::=Ib\nI::=:::", "M::=:::")
    assert eager != program
    assert not _may_overlap(program, 2)
    assert _may_overlap(eager, 2)
    with patch(f"{__name__}._every_order") as every_order:
        _run_checked(eager, "0110", range(4))
    assert every_order.call_count == 4


@pytest.mark.medium
@pytest.mark.parametrize("width", [None, 1, 9, 10, 13])
def test_rewrites_stay_apart_on_every_table_to_three_inputs(width: int | None) -> None:
    for n in (1, 2, 3):
        for table in _tables(n):
            _run_checked(thue(table, width), table, range(1 << n))


def _outcomes(program: str, lines: str) -> set[tuple[str, str]]:
    """Return every final state and output, over all orders of rewrites."""
    rules, start = _parse(program)
    seen = {(start, 0, "")}
    waiting, ends = list(seen), set()
    while waiting:
        state, read, output = waiting.pop()
        matches = _matches(state, rules)
        if not matches:
            ends.add((state, output))
        for match in matches:
            reads = rules[match[0]][1] == ":::"
            after, out = _advance(state, rules, match, lines[read] if reads else None)
            then = after, read + reads, output + (out or "")
            if then not in seen:
                seen.add(then)
                waiting.append(then)
    return ends


def test_every_order_gives_the_answer() -> None:
    cases = [(table, n) for n in (1, 2) for table in _tables(n)]
    cases += [(_random(3, seed), 3) for seed in range(4)]
    for table, n in cases:
        for size in (1, 2, 3):
            packed = boolean._packed(boolean._thue_entries(table), size)
            layout = boolean._Layout(
                boolean._RULES + packed.rules, f"L{'M' * n}{packed.state}"
            )
            for row in range(1 << n):
                ends = _outcomes(boolean._written(layout, None), f"{row:0{n}b}")
                assert [output for _, output in ends] == [table[row]]
    # An ignored input's line is read and dropped.
    table = "".join(_random(2, 1)[row >> 1] for row in range(8))
    skipping = boolean._layouts(table)[len(boolean._SIZES)]
    assert "S" in skipping.state
    for row in range(8):
        ends = _outcomes(boolean._written(skipping, None), f"{row:03b}")
        assert [output for _, output in ends] == [table[row]]


def test_symmetric_tables_count_in_any_order() -> None:
    """A count read in any order answers once after the last read; controls fail."""
    for n in range(1, 5):
        for answers in product("01", repeat=n + 1):
            table = "".join(answers[row.bit_count()] for row in range(1 << n))
            if (program := symmetric(table, n)) is not None and len(set(answers)) > 1:
                _every_order(program, table, range(1 << n))
    assert symmetric(_random(4, 1), 4) is None
    majority = "".join("01"[2 * row.bit_count() > 5] for row in range(32))
    program = symmetric(majority, 5)
    assert program is not None
    assert "zzzF" in program
    with pytest.raises(AssertionError):
        _every_order(program.replace("zF", "F", 1), majority, range(32))
    early = re.sub(r"(.)F::=F\nLF::=~(.)", r"\1F::=~\2", program)
    assert early != program
    with pytest.raises(AssertionError):
        _every_order(early, majority, range(32))


def test_left_sides_never_overlap_in_any_string() -> None:
    """The proof's first step, on every kind of table program."""
    for table in (_random(6, 1), _random(9, 1), "0110" * 64, _random(8, 2) * 2):
        for rules, state in boolean._layouts(table):
            lefts = [rule.partition("::=")[0] for rule in rules]
            assert len(set(lefts)) == len(lefts)
            assert not {left[-1] for left in lefts if len(left) > 1} & {
                left[0] for left in lefts
            }
            single = {left for left in lefts if len(left) == 1}
            assert not single & set("".join(left for left in lefts if len(left) > 1))
            assert not set(state) & set(boolean._NAMES)


@pytest.mark.medium
def test_sampled_larger_tables_answer_under_several_seeds() -> None:
    rng = random.Random(4)
    small = _random(7, 7)
    tables = (
        _random(5, 1),
        _random(8, 1),
        _random(10, 1),
        "".join(bit * 2 for bit in small),
        small + "0" * 128,
        "".join("01"[row in (3, 700)] for row in range(1024)),
        parity(8),
        "".join("01"[2 * row.bit_count() > 10] for row in range(1024)),
    )
    for table in tables:
        n = len(table).bit_length() - 1
        programs = {
            thue(table),
            thue(table, 9),
            thue(table, 40),
            boolean.balance_thue(table),
        }
        for program in programs:
            _run_checked(program, table, rng.sample(range(1 << n), 1), seed=n)
            for row in rng.sample(range(1 << n), 4):
                stdin = esolangs.encode_inputs("Thue", _bits(row, n))
                for seed in (0, 1, 2):
                    io = ScriptedIO(stdin)
                    run_thue(program, io, Seeded(seed))
                    assert io.getvalue() == table[row], (n, row, seed)


@pytest.mark.medium
def test_narrow_constants() -> None:
    language = esolangs.Language("Thue")
    boundaries = construction_boundaries(language.name)
    for witness in boundaries["narrow_constant_layout_arity_cutoff"]:
        table = witness.table()
        with patch.object(boolean, "_layouts", wraps=boolean._layouts) as layouts:
            artifact = language.generate(table, width=1)
        assert layouts.call_count == int(witness.arity == 3)
        assert_saved_rows(language, artifact, table, range(len(table)))
    for witness in boundaries["narrow_constant_chunk_cutoff"]:
        table = witness.table()
        with patch.object(
            boolean, "_chunk_marker", wraps=boolean._chunk_marker
        ) as marker:
            artifact = language.generate(table, width=8)
        assert marker.called == (witness.arity == 7)
        assert max(map(len, artifact.source.splitlines())) == 8
        assert_saved_rows(language, artifact, table, (0, len(table) - 1))


def test_widths_are_met_down_to_the_rules() -> None:
    """A rule takes seven columns, and a chunk's names more past 41 characters."""
    for n, floor in ((1, 7), (3, 7), (6, 7), (13, 9)):
        table = parity(n) if n < 6 else dense(n)
        assert grid_width(thue(table, 1)) == floor
        for width in (13, 20, 40, 80):
            assert grid_width(thue(table, width)) <= width
    for table, width, size in (("00", 11, 36), ("00", 9, 36), ("00111011", 10, 103)):
        assert len(thue(table, width)) == size


def test_ignored_inputs_and_repeats_cost_little() -> None:
    small, full = _random(6, 3), _random(8, 3)
    table = "".join(small[row >> 1 & 32 | row >> 1 & 31] for row in range(256))
    for width in (1, 8):
        assert len(thue(table, width)) < 0.7 * len(thue(full, width))
        _run_checked(thue(table, width), table, (0, 5, 118, 255))
    block = _random(10, 7)
    assert len(thue(block * 4)) < 1.1 * len(thue(block))


def _check_constants() -> None:
    for n, bit, options, program in constant_programs("Thue", range(1, 13)):
        if not options:
            assert len(program) == n + 35
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("Thue", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "7\n", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = 0
            while not machine.halted:
                assert len(_matches(machine.state, machine.rules)) == 1
                machine.step()
                written.sample(machine.workspace_snapshot())
                steps += 1
                assert steps < 1000
            assert io.getvalue() == bit
            assert io.past_end == 0
            assert io.input_str() == "7"
            if not options:
                assert steps == 2 * n + 1
                assert written.bits == 8 * (n + 2) + (2 * n).bit_length()

    # Two-character expansion names must not overlap a queue/control marker.
    n = 50
    program = boolean._constant(n, "0", 1)
    assert max(map(len, program.splitlines())) == 8
    io = ScriptedIO("1\n" * n + "7\n")
    machine = _Machine(program, io)
    steps = 0
    while not machine.halted:
        assert len(_matches(machine.state, machine.rules)) == 1
        machine.step()
        steps += 1
        assert steps < 200
    assert io.getvalue() == "0"
    assert io.reads == n
    assert io.input_str() == "7"


def test_walks_answer_every_row() -> None:
    """Walks answer every row, ignored inputs among them."""
    from esolangs.languages.thue.walk import walked

    for rule, size in (
        (lambda row: row & row >> 1 > 0, 103),
        (lambda row: row & 5 == 5, None),
        (lambda row: (row & 0b110110).bit_count() % 3 == 1, None),
    ):
        table = "".join(str(int(rule(row))) for row in range(1 << 12))
        if size is not None:
            assert len(esolangs.generate("Thue", table).source) == size
        for n in (1, 3, 6):
            code = walked(table[: 1 << n], n, essential_inputs(table[: 1 << n], n))
            assert code is not None
            for row in range(1 << n):
                stdin = esolangs.encode_inputs("Thue", _bits(row, n))
                output = esolangs.run("Thue", code, stdin=stdin).unwrap().output
                assert esolangs.read_answer("Thue", output) == table[row], (n, row)
