"""The generator's frozen pieces answer every row they serve."""

import random

import pytest

from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.brainfuck import generator, scan, tail, wrap
from esolangs.languages.brainfuck.interpreter import run
from esolangs.runtime.io import ScriptedIO


def _answers(code: str, n: int) -> str:
    """Every row's output, each run reading all ``n`` inputs."""
    out = []
    for row in range(1 << n):
        io = ScriptedIO(format(row, f"0{n}b"))
        run(code, io)
        assert io.reads == n, (code, row)
        out.append(io.getvalue())
    return "".join(out)


@pytest.mark.parametrize("gap", [1, 2, 3])
def test_every_wrap_form_adds_its_amount(gap: int) -> None:
    """Each amount's wrap loop adds it to the cell and leaves its helper zero."""
    for amount in range(-128, 128):
        form = wrap.wrap_form(amount, gap)
        io = ScriptedIO("")
        run("+" * 7 + form + "." + ">" * gap + ".", io)
        assert io.getvalue() == chr((7 + amount) % 256) + "\0", (amount, form)
        assert wrap.add(amount, gap) in (form, wrap.counted_add(amount, gap))


def test_every_tail_answers_every_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each tail of the fixed list, forced, with :data:`tail._SHARED`'s loop."""
    rng = random.Random(27)
    tables = ["0110", "1001", "0111", "1000"]
    tables += ["".join(rng.choice("01") for _ in range(1 << n)) for n in (3, 4, 5)]
    found = tail.tails()
    assert len(found) == 14
    for one in found:
        monkeypatch.setattr(generator, "tails", lambda one=one: (one,))
        for table in tables:
            n = len(table).bit_length() - 1
            used = essential_inputs(table, n)
            if len(used) < 2:
                continue
            code = generator._packed(read_at(table, used, n), used, n)
            assert _answers(code, n) == table, (one, table)
            looped = generator._ping_pong(table, read_at(table, used, n), used, n)
            assert looped is None or _answers(looped, n) == table, (one, table)


def test_the_layout_is_the_rule_result() -> None:
    """The move-count arrangement places the cells as stated, every n alike."""
    assert scan.layout() == {
        "t": 1,
        "P": 2,
        "Y": 3,
        "G": 4,
        "Bs": 5,
        "A": 6,
        "B": 7,
        "C": 8,
        "lo": 9,
        "hi": 12,
    }


@pytest.mark.medium  # 1.5 s a table under load
@pytest.mark.parametrize("seed", [0, 1])
def test_the_scan_layout_answers_every_row(seed: int) -> None:
    """The derived cell layout, on every row of two tables at nine inputs."""
    rng = random.Random(seed)
    table = "".join(rng.choice("01") for _ in range(1 << 9))
    code = scan.scan(table, 9)
    assert code is not None
    assert _answers(code, 9) == table


@pytest.mark.medium  # writes a 131,072-row program
def test_the_scan_stops_where_its_index_overflows() -> None:
    """Past sixteen inputs ``hi`` would wrap, so another route answers."""
    rng = random.Random(17)
    table = "".join(rng.choice("01") for _ in range(1 << 17))
    assert scan.scan(table, 17) is None
    code = generator.brainfuck(table)
    for row in [0, (1 << 17) - 1, *rng.sample(range(1 << 17), 4)]:
        io = ScriptedIO(format(row, "017b"))
        run(code, io)
        assert io.reads == 17
        assert io.getvalue() == table[row], row
