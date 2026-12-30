"""Tests for the 2D-Reverse interpreter: the page's examples and commands."""

import random
from pathlib import Path

import pytest

import esolangs
from esolangs.exceptions import ProgramError
from esolangs.generation.grid import grid_area
from esolangs.generation.projection import essential_inputs
from esolangs.languages.two_d_reverse.descriptor import TEMPLATE_CHAR
from esolangs.languages.two_d_reverse.generator import _Canvas
from esolangs.languages.two_d_reverse.interpreter import _Machine, run
from esolangs.languages.two_d_reverse.tests import two_d_reverse_model as model
from esolangs.limits import ExecutionLimits
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model

_SWITCH = "  /+X+\\\n $X \\..@\n  \\.../"
_LEFT = "  /.\\\n $\\1\\@\n  \\./"
# The page's loop with its `*` (the body's placeholder) left empty.
_LOOP = "       /.2..\\\n       =    .\n $2s+s=X....x=2@\n       \\..../"


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def _halted(code: str) -> _Machine:
    machine = _Machine(code, ScriptedIO())
    for _ in range(10_000):
        machine.step()
    assert machine.halted
    return machine


def _dumped(m1: str, m2: str, direction: str = "E") -> str:
    """Both memories as printed, each a pointer cell at the origin."""
    return f"Memory 1: [(0,0)={m1}]\nMemory 2: [(0,0)={m2}]\nDirection: {direction}\n"


def test_page_switch_turns_zero_into_one() -> None:
    assert _out(_SWITCH) == _dumped("(1,0)", "(0,0)")


def test_page_switch_turns_one_into_zero() -> None:
    # Start one cell west, through a `+` heading east: (1, 0) on arrival.
    assert _out(_SWITCH.replace(" $X", "$+X")) == _dumped("(0,0)", "(0,0)")


def test_page_move_right_and_left() -> None:
    assert _halted("$1@").state[3] == (1, 0)
    assert _halted(_LEFT).state[3] == (-1, 0)


def test_page_loop_halts() -> None:
    machine = _halted(_LOOP)
    assert machine.state[4] == (2, 0)


@pytest.mark.parametrize(
    ("code", "out"),
    [
        ("$+C@", _dumped("(0,-1)", "(0,0)")),  # east: (1, 0) times -i
        ("$\\\n +\n @", _dumped("(0,-1)", "(0,0)", "S")),  # heading south lowers it
        # (1, 0) ^= 1 after the swap moved it; (0, 0) in memory 1 is zero again.
        (
            "$+s1+=@",
            "Memory 1: [(1,0)=(0,0)]\nMemory 2: [(0,0)=(1,0)]\nDirection: E\n",
        ),
        ("$;+;+@", _dumped("(1,0)", "(0,0)")),  # the first + is jumped over
    ],
)
def test_commands(code: str, out: str) -> None:
    assert _out(code) == out


def test_the_dump_lists_every_cell_north_to_south_and_west_to_east() -> None:
    """Every non-zero cell is printed, not only the ones under the pointers."""
    # Memory 1 gets (1, 0) at the origin and (0, -1) one cell east; pointer 1
    # then walks three cells south, onto a zero cell.
    code = "$+1\\\n   +\n   1\n   1\n   1\n   @"
    assert _out(code) == (
        "Memory 1: (0,0)=(1,0) (1,0)=(0,-1) [(1,-3)=(0,0)]\n"
        "Memory 2: [(0,0)=(0,0)]\n"
        "Direction: S\n"
    )


@pytest.mark.parametrize("code", ["$*@", "@", "$$@", ""])
def test_programs_outside_the_commands_are_rejected(code: str) -> None:
    with pytest.raises(ProgramError):
        run(code, ScriptedIO())


@pytest.mark.parametrize("table", ["10110000", "01001111", "10001000"])
def test_workspace_attained_on_each_layout(table: str) -> None:
    """The lookup's W is exact; at n=3 the race ships sums instead."""
    from esolangs.languages.two_d_reverse.descriptor import PAIR
    from esolangs.languages.two_d_reverse.generator import _lookup, _render
    from scripts.benchmark import WrittenState

    template = _render(_lookup(table, 3, essential_inputs(table, 3)))
    peak = 0
    for row, answer in enumerate(table):
        bits = iter(f"{row:03b}")
        source = "".join(
            PAIR[int(next(bits))] if c == "?" else c for c in template.source
        )
        machine = _Machine(source, ScriptedIO())
        written = WrittenState(machine.workspace_snapshot())
        while not machine.halted:
            machine.step()
            written.sample(machine.workspace_snapshot())
        assert esolangs.read_answer("2D-Reverse", machine.io.getvalue()) == answer
        peak = max(peak, written.bits)


def _routes(table: str, n: int) -> list[_Canvas | None]:
    from esolangs.languages.two_d_reverse import generator as g

    used = essential_inputs(table, n) or [0]
    return [
        g._constant(table, n),
        g._lookup(table, n, used),
        *g._pairings(table, n, used),
        g._diagram(table, n, 1 << 30),
        g._summed(table, n, used),
        *g._quads(table, n, used),
    ]


@pytest.mark.medium
def test_every_route_ends_each_row_in_its_answers_dump() -> None:
    """Every row is right, and a program's final dump takes one value an answer."""
    from esolangs.languages.two_d_reverse.generator import _render

    rng = random.Random(1847)
    for n in range(1, 7):
        for rule in (
            lambda _: rng.random() < 0.5,
            # Only the inputs between the first and the last are read.
            lambda row: (row & (1 << n - 1) - 1) >> 1 & 5 == 1,  # noqa: B023
            lambda row: "11" in f"{row:b}",
            lambda row: row % 3 == 1,
            lambda _: False,
        ):
            table = "".join("01"[rule(row)] for row in range(1 << n))
            for canvas in filter(None, _routes(table, n)):
                rows = str(_render(canvas).source).split("\n")
                assert len(_dumps(rows, table)) == len(set(table))


def test_the_decoders_mark_a_fresh_cell_past_ignored_first_inputs() -> None:
    """An input before the first read stays out of memory 2, the mark's memory.

    Swapped in like the rest, it sat on the cell the decoder marks: 24 of 48
    paired and quad drawings misread (2026-12-30).
    """
    from esolangs.languages.two_d_reverse import generator as g

    rng = random.Random(1847)
    for ignored in (1, 2):
        # Six inputs, the first ``ignored`` changing nothing.
        kept = "".join(rng.choice("01") for _ in range(1 << (6 - ignored)))
        table = kept * (1 << ignored)
        used = list(range(ignored, 6))
        for canvas in (*g._pairings(table, 6, used), *g._quads(table, 6, used)):
            rows = str(g._render(canvas).source).split("\n")
            assert len(_dumps(rows, table)) == len(set(table))


def test_the_controls_fail() -> None:
    """Halting at the loops leaves the table read; swapped setters misread it."""
    from esolangs.languages.two_d_reverse import generator as g

    # Not parity: swapping the setters negates every input, which parity of
    # four inputs does not see.
    table = "0110100110010111"
    used = [0, 1, 2, 3]
    halted = tuple(row.replace("X", "@") for row in g._DECODER)
    canvas = g._paired(table, 4, used, 1, 2, fold=False)
    rows = str(g._render(canvas).source).split("\n")
    assert len(_dumps(rows, table)) == 2
    original, g._DECODER = g._DECODER, (*g._DECODER[:5], *halted[5:])
    try:
        canvas = g._paired(table, 4, used, 1, 2, fold=False)
    finally:
        g._DECODER = original
    halted_rows = str(g._render(canvas).source).split("\n")
    assert len(_dumps(halted_rows, table, check=False)) > 2
    with pytest.raises(AssertionError):
        _dumps(rows, table, pair="+.")


def _dumps(
    rows: list[str], table: str, *, pair: str = ".+", check: bool = True
) -> set[str]:
    """Each row's final dump, its answer asserted if ``check``."""
    outputs = set()
    for row, bit in enumerate(table):
        bits = iter(f"{row:0{len(table).bit_length() - 1}b}")
        program = "\n".join(rows)
        code = "".join(
            pair[int(next(bits))] if ch == TEMPLATE_CHAR else ch for ch in program
        )
        out = _out(code)
        if check:
            assert esolangs.read_answer("2D-Reverse", out) == bit
        outputs.add(out)
    return outputs


def test_any_weights_step_along_the_answers() -> None:
    from esolangs.languages.two_d_reverse.counting import summed_rows

    rng = random.Random(1847)
    for _ in range(60):
        weights = [rng.choice((-5, -2, -1, 0, 1, 1, 2, 3)) for _ in range(5)] + [1]
        answers = rng.choices("01", k=sum(map(abs, weights)) + 1)
        table = ""
        for row in range(1 << 6):
            bits = map(int, f"{row:06b}")
            # A negative weight counts its input's 0.
            table += answers[
                sum(
                    abs(weight) * (bit == (weight > 0))
                    for weight, bit in zip(weights, bits, strict=True)
                )
            ]
        assert len(_dumps(summed_rows(weights, "".join(answers)), table)) == 2


def test_a_signed_sum_picks_the_answer(subtests: pytest.Subtests) -> None:
    for name, cells in [
        ("less", 460),
        ("ones", 108),
        ("ignored", 224),
        ("fifth", 414),
        ("majority", 96),
    ]:
        with subtests.test(name=name, cells=cells):
            answer = {
                "less": lambda row: row >> 3 < row & 7,
                "ones": lambda row: (row >> 3).bit_count() > (row & 7).bit_count(),
                "ignored": lambda row: (
                    (row >> 4).bit_count() > (row & 1) + (row >> 2 & 1)
                ),
                "fifth": lambda row: row % 5 == 0,
                "majority": lambda row: row.bit_count() > 3,
            }[name]
            table = "".join(str(int(answer(row))) for row in range(64))
            artifact = esolangs.generate("2D-Reverse", table)
            assert grid_area(artifact.source) == cells
            for row, bit in enumerate(table):
                bits = [row >> (5 - i) & 1 for i in range(6)]
                assert artifact.evaluate(bits).answer == bit


def test_wide_sums_keep_their_steps_linear() -> None:
    """The answers fold: a ring crosses the grid's width, not the table's."""
    weights = [128, 128, 128, 64, 64, 32, 16, 8, 4, 2, 1, 1]
    rng = random.Random(3)
    answers = [rng.randint(0, 1) for _ in range(sum(weights) + 1)]
    table = "".join(
        str(answers[sum(w for i, w in enumerate(weights) if row >> (11 - i) & 1)])
        for row in range(1 << 12)
    )
    artifact = esolangs.generate("2D-Reverse", table)
    assert "+C+x" in artifact.source
    assert max(map(len, artifact.source.split("\n"))) < 150
    for row in (0, 1, 2047, 2048, 4095):
        bits = [row >> (11 - i) & 1 for i in range(12)]
        # Run back once more: twice the steps.
        limits = ExecutionLimits(max_steps=40 << 12)
        assert artifact.evaluate(bits, limits=limits).answer == table[row]


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-10) agrees on random, mutated and generated programs."""
    page = (Path(__file__).parents[1] / "2d-reverse.txt").read_text()
    examples = [_SWITCH, _LEFT, _LOOP, "$1@", page]
    corpus = [*model.programs(68872, 1500, examples), *generated("2D-Reverse", 1, 60)]
    # Control: a copy whose memory moves north and south are swapped.
    broken = broken_copy(
        model, '"N": (0, 1), "S": (0, -1)', '"N": (0, -1), "S": (0, 1)'
    )
    kinds = match_model("2D-Reverse", model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 10
    assert kinds["caught"] > 80
