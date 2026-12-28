"""Execution tests for the B-tapemark boolean generator."""

import random
import re
from itertools import product

import pytest

import esolangs
from esolangs.generation.grid import grid_area, grid_width
from esolangs.generation.projection import essential_inputs, input_weights
from esolangs.languages.b_tapemark import generator as tools
from esolangs.languages.b_tapemark import pipe_loop
from esolangs.languages.b_tapemark.builder import Builder
from esolangs.languages.b_tapemark.in_place import _draw, _quads, _shapes, placed
from esolangs.languages.b_tapemark.interpreter import _Machine, run
from esolangs.languages.b_tapemark.pipe_loop import pipe_loops
from esolangs.languages.b_tapemark.walk import walks
from esolangs.runtime.io import ScriptedIO
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.generator_support import assert_constant_roots
from tests.support.witness_tables import witnesses


def execute(program: str, bits: str, swap_marker: str = "new") -> tuple[str, int]:
    """Run ``program`` with one input line per bit."""
    io = ScriptedIO(bits)
    run(program, io, swap_marker=swap_marker)
    return io.getvalue(), io.reads


def test_each_dialect_answers_its_own_programs() -> None:
    """A dialect's generated programs run under that dialect's semantics."""
    # The lookup wins this table; the walk most of three inputs.
    assert_analysis_complement("B-tapemark", "input_weights", "00001010")
    tables = [table for n in (1, 2, 3) for table in witnesses(n)]
    tables += ["01101001", "0110100110010110"]
    for swap_marker in ("new", "old"):
        settings = esolangs.Language("B-tapemark").settings(swap_marker=swap_marker)
        for table in tables:
            n = len(table).bit_length() - 1
            program = str(
                esolangs.generate("B-tapemark", table, settings=settings).source
            )
            for row, expected in enumerate(table):
                answer = execute(program, f"{row:0{n}b}", swap_marker)
                assert answer == (expected, n)


def test_a_default_program_is_not_claimed_under_the_old_dialect() -> None:
    """The readings are not interchangeable: ``0110`` hangs under ``old``."""
    machine = _Machine(tools.b_tapemark("0110"), ScriptedIO("00"), swap_marker="old")
    for _ in range(5000):
        if machine.halted:
            break
        machine.step()
    assert not machine.halted


def test_swap_marker_must_be_a_registered_value() -> None:
    with pytest.raises(esolangs.ArgumentError):
        esolangs.Language("B-tapemark").settings(swap_marker="sideways")
    with pytest.raises(ValueError, match="swap_marker"):
        tools.b_tapemark("01", swap_marker="sideways")


@pytest.mark.medium
@pytest.mark.parametrize(
    "ones", [(0, 15, 31), pytest.param(range(32), marks=pytest.mark.slow)]
)
def test_every_one_hot_table_is_addressed(ones: tuple[int, ...] | range) -> None:
    """One row answering ``1`` pins the arrival on that row alone."""
    for one in ones:
        table = "".join("1" if i == one else "0" for i in range(32))
        program = tools.b_tapemark(table)
        for bits in map("".join, product("01", repeat=5)):
            assert execute(program, bits) == (table[int(bits, 2)], 5)


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_reads_each_input_and_prints_a_literal(n, bit) -> None:
    if n == 1 and bit == "0":
        assert_constant_roots("B-tapemark", run)
    table = bit * (1 << n)
    default = tools.b_tapemark(table)
    assert default == ">" + "-|" * (n - 1) + "-" + bit + "!"
    for options in ({}, {"width": 1}, {"width": 8}, {"width": 40}, {"balance": True}):
        program = esolangs.generate("B-tapemark", table, **options).source
        for row in range(1 << n):
            assert execute(program, f"{row:0{n}b}") == (bit, n)


@pytest.mark.medium
def test_width_is_kept_from_ten_columns() -> None:
    """The lookup takes ten; at one input the walk takes seven."""
    for n in range(1, 7):
        table = f"{random.Random(n).getrandbits(1 << n):0{1 << n}b}"
        natural = tools.b_tapemark(table)
        assert tools.b_tapemark(table, grid_width(natural)) == natural
        for width in (1, 10, 14, 80):
            program = esolangs.generate("B-tapemark", table, width=width).source
            assert grid_width(program) <= max(width, 10)
            assert _evaluate("B-tapemark", program, inputs=n) == table


def test_render_is_the_bounding_box() -> None:
    builder = Builder()
    builder.put(2, 0, "x")
    builder.put(5, 2, "y")
    assert builder.render() == "x\n\n   y"
    with pytest.raises(AssertionError, match="layout collision"):
        builder.put(2, 0, "v")


@pytest.mark.medium
@pytest.mark.parametrize("balance", [False, True])
@pytest.mark.parametrize("dialect", ["new", "old"])
def test_in_place_takes_every_input_subset(dialect: str, *, balance: bool) -> None:
    """Every row with each subset of five inputs ignored."""
    old = dialect == "old"
    n = 5
    rng = random.Random(5)
    for used in range(1, 1 << n):
        table = ""
        while len(essential_inputs(table or "0" * 32, n)) != used.bit_count():
            entries = [rng.choice("01") for _ in range(1 << n)]
            table = "".join(entries[row & used] for row in range(1 << n))
        program = placed(input_weights(table, n), balance=balance, old=old)
        for row, answer in enumerate(table):
            assert execute(program, f"{row:0{n}b}", dialect) == (answer, n)


@pytest.mark.parametrize(
    ("dialect", "n"),
    [
        pytest.param("new", 7, marks=pytest.mark.medium),
        pytest.param("new", 10, marks=pytest.mark.slow),
        pytest.param("old", 7, marks=pytest.mark.medium),
    ],
)
def test_every_box_walks_its_table(dialect: str, n: int) -> None:
    """Each number of columns, folded or not and cut or not, in its priced box."""
    table = f"{random.Random(7).getrandbits(1 << n):0{1 << n}b}"
    weights = tuple(1 << (n - 1 - i) for i in range(n))
    rows = {
        0,
        len(table) - 1,
        *(1 << k for k in range(n)),
        *(len(table) - 1 ^ 1 << k for k in range(n)),
    }
    old = dialect == "old"
    shapes = _shapes(weights, table, old)
    if not old and (quads := _quads(weights, table)):
        shapes += _shapes(weights, quads, old)
    for shape in shapes:
        program = _draw(weights, shape, old)
        assert (grid_width(program), program.count("\n") + 1) == shape[-2:]
        for row in rows:
            assert execute(program, f"{row:0{n}b}", dialect) == (table[row], n)
    areas = [shape.width * shape.height for shape in shapes]
    # The pipe loop races the lookup in the default dialect.
    areas += [] if old else map(grid_area, pipe_loops(table, n))
    chosen = tools.b_tapemark(table, swap_marker=dialect)
    assert grid_area(chosen) == min(areas)


@pytest.mark.medium
def test_every_pipe_loop_answers_in_its_least_box() -> None:
    """Each number of columns and cut runs, no smaller than the box that gates it."""
    n = 6
    table = f"{random.Random(6).getrandbits(1 << n):0{1 << n}b}"
    weights = tuple(1 << (n - 1 - i) for i in range(n))
    rows = {0, len(table) - 1, *(1 << k for k in range(n))}
    for columns in (2, 4, 8, 16):
        for cut in (None, *range(2, n + 2)):
            west = cut is None
            wide, high = pipe_loop._box(weights, columns, cut, west=west)
            program = pipe_loop._layout(table, weights, columns, cut, west=west)
            assert grid_width(program) >= wide
            assert program.count("\n") + 1 >= high
            for row in rows:
                assert execute(program, f"{row:0{n}b}") == (table[row], n)


def test_the_pipe_loop_is_built_only_where_it_can_win() -> None:
    """Skipping layouts whose least box loses changes no program."""
    tables = [f"{random.Random(n).getrandbits(1 << n):0{1 << n}b}" for n in (6, 7)]
    always = pytest.MonkeyPatch()
    for table in tables:
        for options in ({}, {"balance": True}, {"width": 24}):
            gated = tools.b_tapemark(table, **options)
            with always.context() as patch:
                patch.setattr(tools, "_beats", lambda *_, **__: lambda *_: True)
                assert tools.b_tapemark(table, **options) == gated


@pytest.mark.medium
def test_the_old_dialect_keeps_eleven_columns_and_linear_cells() -> None:
    """The tree alone takes 112 to 126 cells a row at these arities."""
    for n, most in ((8, 7.1), (10, 3.6)):
        table = "".join(random.Random(n).choices("01", k=1 << n))
        for width in (None, 1, 20):
            program = tools.b_tapemark(table, width, swap_marker="old")
            if width is None:
                assert grid_area(program) < most * len(table)
            else:
                assert grid_width(program) <= max(width, 11)
            for row in (0, 1, len(table) // 3, len(table) - 1):
                assert execute(program, f"{row:0{n}b}", "old") == (table[row], n)


@pytest.mark.medium
def test_walks_answer_every_kind_of_machine() -> None:
    """Random machines at both widths; the control flips each answer."""
    rng = random.Random(4)
    tried = most = 0
    for _ in range(60):
        n, states = rng.randint(2, 8), rng.randint(2, 8)
        moves = [[rng.randrange(states) for _ in "01"] for _ in range(states)]
        answers, table = rng.choices("01", k=states), ""
        for bits in product((0, 1), repeat=n):
            state = 0
            for bit in bits:
                state = moves[state][bit]
            table += answers[state]
        if len(set(table)) < 2:
            continue
        drawn = walks(table, n, 1 << 40, balance=True)
        assert drawn
        most = max(most, *(program.count("|-") for program in drawn))
        for program in drawn:
            for row in rng.sample(range(1 << n), 4):
                assert execute(program, f"{row:0{n}b}") == (table[row], n), table
        # Each state's answer, the other way round.
        broken = re.sub("![01](?=A)", lambda at: f"!{1 - int(at[0][1])}", drawn[0])
        rows = [execute(broken, f"{row:0{n}b}")[0] for row in range(4)]
        assert rows != list(table[:4])
        tried += 1
    assert most > 10
    assert tried > 30
