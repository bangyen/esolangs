"""Tests for the Flipscript interpreter."""

import random

import pytest

import esolangs
from esolangs import ExecutionLimits, Language
from esolangs.exceptions import (
    ArgumentError,
    HaltError,
    InputExhaustedError,
    ProgramError,
)
from esolangs.generation.machine import machine
from esolangs.languages.flipscript.generator import _rolled, _walk
from esolangs.languages.flipscript.interpreter import _Machine, run
from esolangs.languages.flipscript.tests import flipscript_model as model
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model

_PARITY = (
    "start(0)\nnum INPUT = input\nnum ISEVEN = INPUT%2\nup stop\n"
    'up output("The number is even",new)\nflip(ISEVEN==0)\n'
    'output("The number is odd",new)'
)
_PASSWORD = (
    "start(0)\nstring PASSWORD = input\nnum SECRETCODE = input\nup stop\n"
    'up output("Access Denied!",new)\n'
    'down flip("Password123"$!=PASSWORD||SECRETCODE!=123)\n'
    'output("Secret data!",new)'
)
_JUMP = 'start(0)\nnum JUMP = input\njump JUMP\noutput("1",new)\noutput("2",new)'


def _out(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


def test_the_pages_examples() -> None:
    # Statement examples get a start line; the page shows them bare.
    assert (
        _out('start(0)\noutput("Hello"," World!",new,"6 + 7 is equal to: ",6+7,new)')
        == "Hello World!\n6 + 7 is equal to: 13\n"
    )
    assert _out("start(0)\noutput(8+2*10)") == "100"
    assert _out(_PARITY, "4\n") == "The number is even\n"
    assert _out(_PARITY, "5\n") == "The number is odd\n"
    assert _out(_PASSWORD, "Password123\n123\n") == "Secret data!\n"
    assert _out(_PASSWORD, "Password123\n124\n") == "Access Denied!\n"
    assert _out(_PASSWORD, "password123\n123\n") == "Access Denied!\n"
    comments = (
        "This program was written by Bob the Builder!\nstart(0)\n"
        'num ONE = input\nnum TWO = input\noutput(ONE," + ",TWO," = ",ONE+TWO,new)'
    )
    assert _out(comments, "2\n3\n") == "2 + 3 = 5\n"
    assert [_out(_JUMP, f"{k}\n") for k in (1, 2, 3)] == ["1\n2\n", "2\n", ""]


_ARRAY = (
    "start(0)\nnum I = 0\nup flip(1==1)\ndown num ARRAY(I) = I\n"
    "down num I = I+1\nflip(I<10)"
)


def test_the_array_example_fills_ten_cells() -> None:
    machine = _Machine(_ARRAY, ScriptedIO())
    while not machine.halted:
        machine.step()
    assert machine.env == {
        "I": ("num", 10.0),
        **{f"ARRAY{k}": ("num", float(k)) for k in range(10)},
    }


@pytest.mark.parametrize(
    ("code", "stdin", "expected"),
    [
        # The topmost start wins; start(1) runs up and halts off the top.
        ('output("a")\nstart(1)\nstart(0)\noutput("b")', "", "a"),
        # decay(2): the first two encounters run, a failed guard is no encounter.
        (
            'start(0)\nnum I = 0\nup flip(1==1)\ndown decay(2) output("d")\n'
            "down num I = I+1\nflip(I<4)",
            "",
            "dd",
        ),
        ('start(0)\ndecay(0) output("x")\noutput("y")', "", "y"),
        # Strictly left to right, both for math and for || and &&.
        ("start(0)\nflip(1==1||1==0&&1==0)\noutput(1)", "", "1"),
        ("start(0)\nflip(1==0&&1==0||1==1)\noutput(1)", "", ""),
        ("start(0)\noutput(0-7%3,new,7/2,new,1/4)", "", "-1\n3.5\n0.25"),
        ("start(0)\noutput(0-6%3)", "", "0"),
        # The page's brainfuck interpreter makes a typed number whole this way.
        ("start(0)\nnum X = input\noutput(0-X%1+X)", "3.5", "3"),
        ('start(0)\nstring S = input\noutput(S,"|")', " a b \r\n", " a b |"),
        ("start(0)\nstring S = input\noutput(S)", "A\r\r\n", "A\r"),
        ("start(0)\nnum N = input\noutput(N+1)", " -1.5 \n", "-0.5"),
        ("start(0)\n\n   \nstop\noutput(1)", "", ""),
        ("start(0)\nnum N(1+1) = 5\noutput(N(2))", "", "5"),
        # A guarded line is not checked while its guard fails.
        ("start(0)\nup nonsense here\noutput(1)", "", "1"),
        # Nor is a modified start or a misordered modifier behind one.
        ('down start(0)\nstart(1)\noutput("x")', "", ""),
        ("start(0)\nup down stop\nup decay(1) start(0)\noutput(1)", "", "1"),
    ],
)
def test_rulings(code: str, stdin: str, expected: str) -> None:
    assert _out(code, stdin) == expected


@pytest.mark.parametrize(
    ("code", "stdin", "error"),
    [
        ('output("x")', "", ProgramError),
        ("start(2)", "", ProgramError),
        ("start(0)\nfoo", "", ProgramError),
        ("start(0)\ndown start(0)", "", ProgramError),
        ("start(0)\ndown up stop", "", ProgramError),
        ("start(0)\noutput(1 + 2)", "", ProgramError),
        ("start(0)\n" + "x" * 4001, "", ProgramError),
        ("start(0)\noutput(X)", "", HaltError),
        ('start(0)\nnum X = "a"', "", HaltError),
        ('start(0)\nnum X = 1\nstring X = "a"', "", HaltError),
        ('start(0)\nflip("a"==1)', "", HaltError),
        ("start(0)\noutput(1/0)", "", HaltError),
        ("start(0)\noutput(1%0)", "", HaltError),
        ("start(0)\njump 0", "", HaltError),
        ("start(0)\njump 1.5", "", HaltError),
        ("start(0)\ndecay(1.5) stop", "", HaltError),
        ("start(0)\nnum X = input", "", InputExhaustedError),
        ("start(0)\nnum X = input", "1e3\n", ArgumentError),
    ],
)
def test_errors(code: str, stdin: str, error: type[Exception]) -> None:
    with pytest.raises(error):
        _out(code, stdin)


def test_rejected_assignment_retries_keep_the_first_read() -> None:
    api = Language("Flipscript")
    code = "start(0)\nnum X = 1\nstring X = input"
    stdin = "first\nsecond\n"
    limits = ExecutionLimits(max_steps=10)
    first = api.run(code, stdin=stdin, limits=limits)
    assert first.status == "fault"
    assert first.observation.input_position == len("first\n")

    debugger = api.make_debugger(code, stdin=stdin)
    for resume in (lambda: debugger.run(limits=limits), debugger.step, debugger.step):
        with pytest.raises(HaltError, match="X is already a num"):
            resume()
        assert debugger.observation == first.observation


def test_a_jump_past_the_file_halts() -> None:
    assert _out('start(0)\njump 65536\noutput("x")') == ""


@pytest.mark.parametrize("n", [11, 12])
def test_wide_jumps_fill_every_layer(n: int) -> None:
    from esolangs.generation.helpers import subtree_ids
    from esolangs.languages.flipscript.generator import flipscript
    from esolangs.languages.flipscript.tests.resource_witnesses import _wide_jump_table

    # At 11 inputs the list reuses both children, at 12 it introduces mostly pairs.
    table = _wide_jump_table(n)
    for depth, layer in enumerate(subtree_ids(table)[:-1]):
        rows = 1 << (n - depth)
        assert len(set(layer) - {0, 1}) == min(1 << depth, (1 << rows) - 2)
    program = flipscript(table)
    for row in (table.index("0"), table.index("1"), len(table) // 3, len(table) - 1):
        assert _out(program, "\n".join(f"{row:0{n}b}") + "\n") == table[row]


def test_packed_witness_answers() -> None:
    from esolangs.languages.flipscript.generator import flipscript
    from esolangs.languages.flipscript.tests.resource_witnesses import packed_witness

    for n in range(6, 16):
        table = packed_witness(n)
        program = flipscript(table)
        for row in (0, 47, 48, len(table) - 1):
            assert _out(program, "\n".join(f"{row:0{n}b}") + "\n") == table[row]


def test_even_bank_jumps_at_binary64_boundary(monkeypatch: pytest.MonkeyPatch) -> None:
    from esolangs.languages.flipscript import generator
    from esolangs.languages.flipscript.tests.resource_witnesses import packed_witness

    # A word a line, long division or the clock wins this table; the banks
    # are what is tested.  With every route on they still ship, e.g. on the
    # 12 tables' select at n=11 (notes/size-round-27/flipscript/build/routes_alive.py).
    monkeypatch.setattr(generator, "_arrayed", lambda *_, **__: None)
    monkeypatch.setattr(generator, "_DIVIDED", False)
    monkeypatch.setattr(generator, "_CLOCKED", False)
    flipscript = generator.flipscript
    # Exercise the emitted VM expressions at the far bank without allocating its prefix.
    lines = flipscript(packed_witness(10)).splitlines()
    dispatch = lines.index("jump H+1*2")
    banks = 1 << 53
    for high in (
        0,
        1,
        banks // 2 - 1,
        banks // 2,
        banks // 2 + 1,
        banks - 2,
        banks - 1,
    ):
        for jumps, expected in (
            ([lines[dispatch]], 2 * (high + 1)),
            (
                [lines[dispatch - 1].replace("=2-", f"={banks}-"), "jump J"],
                2 * (banks - high),
            ),
        ):
            vm = _Machine(
                "\n".join(["start(0)", f"num H={high}", *jumps]), ScriptedIO()
            )
            while not vm.halted:
                before = vm.ind
                vm.step()
            assert vm.ind - before == expected


def test_walks_answer_every_row() -> None:
    """Few states or many, any answer at the start."""
    for table in ("01101001", "00010111", "00000000", "11010010"):
        found = machine(table)
        assert found is not None
        stdin = [f"{row >> 2}\n{row >> 1 & 1}\n{row & 1}\n" for row in range(8)]
        assert "".join(_out(_walk(found, 3), bits) for bits in stdin) == table


def test_a_loop_reads_any_number_of_inputs() -> None:
    """Counting ones costs a loop, so 12 inputs take what 4 do."""
    for n in (4, 12):
        table = "".join(str(row.bit_count() % 2) for row in range(1 << n))
        artifact = esolangs.generate("Flipscript", table)
        assert "decay(" in artifact.source
        assert len(artifact.source) == {4: 109, 12: 114}[n]
        for row in range(0, 1 << n, max(1, (1 << n) // 64)):
            bits = [row >> n - 1 - at & 1 for at in range(n)]
            assert artifact.evaluate(bits).answer == table[row], row


@pytest.mark.parametrize(
    ("n", "kept"),
    [(8, (0, 1, 2, 3, 4, 6, 7)), (9, (1, 2, 3, 4, 5, 6, 7)), (9, (1, 2, 3, 5, 6, 7))],
)
def test_one_loop_reads_skip_ignored_inputs(
    n: int, kept: tuple[int, ...], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ignored inputs before, after or inside the one loop: shorter, every row right."""
    from esolangs.languages.flipscript import generator

    # The clock and long division win these tables; the one loop is tested.
    # With every route on it still ships, e.g. on the 12 tables' greater at
    # n=10 (notes/size-round-27/flipscript/build/routes_alive.py).
    monkeypatch.setattr(generator, "_DIVIDED", False)
    monkeypatch.setattr(generator, "_CLOCKED", False)
    rng = random.Random(n + len(kept))
    answers = [rng.choice("01") for _ in range(1 << len(kept))]
    table = "".join(
        answers[int("".join(f"{row:0{n}b}"[at] for at in kept), 2)]
        for row in range(1 << n)
    )
    artifact = esolangs.generate("Flipscript", table)
    monkeypatch.setattr(generator, "_ONE_LOOP", False)
    assert len(artifact.source) < len(generator.flipscript(table))
    for row in range(0, 1 << n, 7):
        evaluation = artifact.evaluate([row >> n - 1 - at & 1 for at in range(n)])
        assert evaluation.answer == table[row], row
        assert evaluation.observation.input_reads == n, row


def test_rolled_runs_match_their_lines() -> None:
    """A loop shorter than its lines runs them as often, one in a longer run."""
    lines = ["num S=0", *["num X=input", "num S=S*2+X"] * 9, "output(S)"]
    looped = _rolled(lines)
    assert len(looped) == 6
    stdin = "1\n0\n1\n1\n0\n0\n1\n0\n1\n"
    for body in (lines, looped):
        code = "\n".join(["start(0)", *body])
        assert _out(code, stdin) == str(0b101100101)
    assert _rolled(["num X=input"] * 2) == ["num X=input"] * 2


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-25) agrees on random, mutated and generated programs."""
    examples = [_PARITY, _PASSWORD, _JUMP, _ARRAY]
    corpus = [*model.programs(188418, 1500, examples), *generated("Flipscript", 1, 60)]
    # Control: a copy whose ``up`` guard runs its line moving down.
    broken = broken_copy(model, "mod_dir, body = -1,", "mod_dir, body = 1,")
    kinds = match_model("Flipscript", model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"] // 4, kinds["cap"], kinds["eof"], kinds["err"] // 10) > 30
    assert kinds["caught"] > 100


def _rows_of(code: str, n: int) -> str:
    """Return the answers of every row, each run asserted to read all n inputs."""
    answers = []
    for row in range(1 << n):
        io = ScriptedIO("".join(f"{row >> n - 1 - at & 1}\n" for at in range(n)))
        run(code, io)
        assert io.progress() == 2 * n, row
        answers.append(io.getvalue())
    return "".join(answers)


@pytest.mark.parametrize("clock", range(6))
def test_each_clock_names_every_row(clock: int, monkeypatch) -> None:
    """Each frozen (q, N) has ord_N(2) = q, and its best program answers every row."""
    from esolangs.languages.flipscript import generator

    q, name = generator._CLOCKS[clock]
    assert [pow(2, k, name) for k in range(1, q + 1)].index(1) == q - 1
    monkeypatch.setattr(generator, "_CLOCKS", ((q, name),))
    rng = random.Random(clock)
    for n in (5, 6):
        table = "".join(rng.choice("01") for _ in range(1 << n))
        code = generator._clocked(table, n)
        if q < 1 << n:
            assert code is not None
            assert _rows_of(code, n) == table


def test_the_clock_reaches_two_to_the_1023_exactly() -> None:
    """At n=10 every row sets D up to 2^1023; fmod of it stays exact."""
    from esolangs.languages.flipscript import generator

    table = format(random.Random(1847).getrandbits(1 << 10), "01024b")
    code = generator._clocked(table, 10)
    assert code is not None
    assert "num D=1\n" in code
    assert _rows_of(code, 10) == table
    assert generator._clocked(table + table, 11) is None


def test_long_division_answers_every_row() -> None:
    """The row divided by M: word R%M, D 2 to the quotient, both widths."""
    from esolangs.languages.flipscript import generator

    rng = random.Random(27)
    for n in (6, 7, 9):
        table = "".join(rng.choice("01") for _ in range(1 << n))
        code = generator._long_division(table, n)
        assert code is not None
        assert _rows_of(code, n) == table
