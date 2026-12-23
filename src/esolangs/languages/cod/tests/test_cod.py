"""Tests for COD: the wiki's examples, its open cases and the generator."""

import random

import pytest

from esolangs.exceptions import HaltError, InputExhaustedError, ProgramError
from esolangs.languages.cod.generator import _Block, _draw, _layout, _Tree, cod
from esolangs.languages.cod.interpreter import _Machine, run
from esolangs.languages.cod.tests.cod_model import check, ponds
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import after_step, reject_faults
from tests.support.witness_tables import narrow_automaton

CAT = " ~.~\n~~.~~~~\n~>.+---\n~ ~ ~~~\n~   ~\n~~~~~"
TRUTH = " ~.~\n~~.~~~~\n~>.+---\n~~~<~~~\n  ~_~~~\n  ~+---\n  ~ ~~~\n  ~~~"
ERROR = " ~.~\n ~.~\n~~.~\n~> ~\n~~~~"
LOOP = "~~~~~\n~>  ~\n~ ~ ~\n~   ~\n~~~~~"


def _ticks(code: str, text: str, ticks: int) -> tuple[str, bool]:
    io = ScriptedIO(text)
    machine = _Machine(code, io)
    for _ in range(ticks):
        machine.step()
    return io.getvalue(), machine.halted


def test_truth_machine_zero_prints_once_and_halts() -> None:
    io = ScriptedIO("0")
    run(TRUTH, io)
    assert io.getvalue() == "0"


def test_truth_machine_one_keeps_printing() -> None:
    out, halted = _ticks(TRUTH, "1", 40)
    assert not halted
    assert len(out) > 5
    assert set(out) == {"1"}


def test_cat_echoes_numbers_until_eof() -> None:
    io = ScriptedIO("3 -4 7")
    with pytest.raises(InputExhaustedError):
        run(CAT, io)
    assert io.getvalue() == "3-47"


def test_error_example_reads_three_then_leaves_the_grid() -> None:
    io = ScriptedIO("1 2 3")
    with pytest.raises(HaltError, match="off the grid"):
        run(ERROR, io)
    assert io.position() == len("1 2 3")


@pytest.mark.parametrize("code", ["~~~\n~>~\n~~~", LOOP])
def test_infinite_loops_never_halt(code: str) -> None:
    assert _ticks(code, "", 50) == ("", False)


def test_the_three_at_the_edge_of_a_longer_run_are_the_command() -> None:
    # The cod drops onto the second of four dashes, the first at the edge.
    assert _ticks("~~~~~~\n~~>)~~\n~~----\n~~~~~~", "", 9) == ("1", True)
    # Four dots: the lowest is water, the top three read.
    io = ScriptedIO("1 2 3")
    with pytest.raises(HaltError, match="off the grid"):
        run(" ~.~\n ~.~\n~~.~\n~>.~\n~~~~", io)
    assert io.position() == len("1 2 3")


def test_a_pond_without_cods_halts_at_once() -> None:
    assert _ticks("~~~\n~ ~\n~~~", "", 1) == ("", True)


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("~~~~\n~~ ~\n~> ~\n~~ ~\n~~~~", "ways to turn"),
        ("~~~~~~\n~~~ ~~\n~>   -\n~~~ ~~\n~~~~~~", "2 open sides"),
        # A T beside plain water is the page's "random"; only a read dot is settled.
        ("~~~~~~\n~>   -\n~~~ ~~\n~~~~~~", "1 open sides"),
        ("~~~~~~\n~>+  -\n~~~~~~", "forward branches"),
        ("~~~~~~~\n~~~ ~~~\n~> +  -\n~~~ ~~~\n~~~~~~~", "forward branches"),
        ("~~~~~~~\n~~    ~\n~>+~~ ~\n~~    ~\n~~~~~~~", "meet"),
    ],
)
def test_cases_the_page_leaves_open_raise(code: str, message: str) -> None:
    with pytest.raises(ProgramError, match=message):
        _ticks(code, "", 20)


def test_random_ponds_match_the_reference_model() -> None:
    """Seeded: 287 of these 2,000 caught the 2026-12-19 misreadings."""
    ends = {
        (failure, bool(output))
        for pond in ponds(0, 2000, [CAT, TRUTH, ERROR, LOOP])
        for failure, (_, _, output, *_) in [check(_Machine, *pond)]
    }
    assert ends >= {(None, True), ("input", True), ("halt", True), ("syntax", True)}

    def miscount(machine: _Machine) -> None:
        machine.state = tuple((r, c, d, v + 1) for r, c, d, v in machine.state)

    reject_faults(check, _Machine, after_step(_Machine, miscount), CAT, "3 -4")


def _wrong(program: str, table: str) -> list[int]:
    """Rows ``program`` misses."""
    n = len(table).bit_length() - 1
    wrong = []
    for row in range(len(table)):
        io = ScriptedIO(" ".join(format(row, f"0{n}b")))
        run(program, io)
        if io.getvalue() != table[row]:
            wrong.append(row)
    return wrong


@pytest.mark.parametrize("table", ["01", "0110", "00010111", "1101001101101101"])
def test_generated_tree_answers_every_row(table: str) -> None:
    assert _wrong(cod(table), table) == []


@pytest.mark.parametrize("rise", [0, 1, 4])
@pytest.mark.parametrize(
    ("cut", "deep"), [(0, False), (1, False), (2, False), (2, True), (4, True)]
)
def test_every_cut_answers_every_row(*, cut: int, deep: bool, rise: int) -> None:
    """Random, folded and constant subtables, whether or not the layout wins."""
    dense = format(random.Random(cut).getrandbits(32), "032b")
    for table in ("0110" * 4 + "1" * 8 + "00010001", dense):
        for answers in (True, False):
            drawn = _Tree(table, 5).blocks(cut, deep=deep, answers=answers)
            assert drawn is not None
            assert _wrong(_draw(drawn, rise), table) == []
    # Positive control: one shared label off by one lands on another block.
    if cut == 2 and not deep:
        at = next(i for i, b in enumerate(drawn) if b.east and b.east != b.south)
        drawn[at] = drawn[at]._replace(east=drawn[at].south)
        assert _wrong(_draw(drawn, rise), table)


@pytest.mark.parametrize("profile", ["0110100", "0001111", "0101010", "0010011"])
def test_windowed_codes_answer_every_row(profile: str) -> None:
    """A symmetric table's blocks reuse codes outside each label's stretch."""
    table = "".join(profile[row.bit_count()] for row in range(64))
    drawn = _Tree(table, 6).windowed()
    assert drawn is not None
    assert max(block.code for block in drawn) <= 6 + 3
    for rise in (0, 3):
        assert _wrong(_draw(drawn, rise), table) == []
    # Positive control: a code reused inside a stretch catches the wrong
    # label or leaves one bouncing in a trap; either way a row fails.
    first, second = drawn[1].code, drawn[2].code

    def same(label: int) -> int:
        return first if label == second else label

    broken = [
        block._replace(
            code=same(block.code),
            south=same(block.south),
            east=None if block.east is None else same(block.east),
        )
        for block in drawn
    ]
    program = _draw(broken, 0)
    assert any(
        _ticks(program, " ".join(f"{row:06b}"), 20_000) != (table[row], True)
        for row in range(64)
    )


def test_a_low_label_under_an_upper_block_keeps_its_arm_nonnegative() -> None:
    # A join below minus its label once left the arm one high, and two cods met.
    n = 8
    table = narrow_automaton(n, 4, 1)
    drawn = _Tree(table, n).blocks(4)
    assert drawn is not None
    assert any(b.south + b.rest(b.south) == 0 for b in drawn)
    for rise in (0, 2):
        program = _draw(drawn, rise)
        for row in (0, 68, 100, 137, 255):
            io = ScriptedIO(" ".join(format(row, f"0{n}b")))
            run(program, io)
            assert io.getvalue() == table[row], (rise, row)


def test_constants_are_narrower_than_the_nodes_they_replace() -> None:
    """The area bound charges a constant block as its full subtree."""
    for rise in range(5):
        for height in range(1, 17):
            for code in (3, height + 2, 80):
                constant = _layout(_Block(code, "wire", 2, None, 0, height), rise)
                arms = (2, 2) if height == 1 else (height + 1, None)
                node = _layout(_Block(code, "wire", *arms), rise).width
                # Each node below adds at least its read and an arm.
                assert constant.width <= node + 8 * ((1 << height) - 2)
                # One over shared blocks sends the label of its own.
                for label in (code + 1, code + 20):
                    block = _Block(
                        code,
                        "wire",
                        label,
                        None,
                        reads=height,
                        enter=-5,
                        leave=-5,
                        kills=(),
                        least=code + 1,
                    )
                    arms = (label, label) if height == 1 else (code - 1, None)
                    node = block._replace(south=arms[0], east=arms[1], reads=0)
                    # Below are its two children, with two arms or a tap each.
                    below = (
                        0
                        if height == 1
                        else _layout(
                            block._replace(code=code - 1, east=label, reads=0), rise
                        ).width
                    )
                    assert (
                        _layout(block, rise).width <= _layout(node, rise).width + below
                    )
