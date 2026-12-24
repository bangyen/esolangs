"""The tape lookup, read back from its pixels."""

import random
from dataclasses import replace
from itertools import pairwise

import pytest

import esolangs
from esolangs.generation.projection import InputProjection
from esolangs.languages.line import generator
from esolangs.languages.line.generator.tape import (
    least_height,
    split_graph,
    split_plans,
    tape_graph,
    tape_plan,
)
from esolangs.languages.line.interpreter.extract import extract_mask
from esolangs.languages.line.interpreter.mask import from_grey
from esolangs.languages.line.interpreter.simulate import (
    IO,
    _drive,
    _Frame,
    _freeze_node,
    _freeze_program,
    compile_program,
)


def _pixels(core: str, n: int, kept: tuple[int, ...], unit: int) -> tuple[_Frame, ...]:
    canvas = tape_plan(core, n, kept, least_height(len(kept), unit), unit)()
    mask = from_grey(canvas.pixels)
    return _freeze_program(compile_program(extract_mask(mask, scale=1, unit=unit)))


def _answer(frames: tuple[_Frame, ...], bits: str) -> str:
    """What one row prints, once every input is read."""
    inputs = iter(map(int, bits))
    out: list[int] = []
    _drive(frames, IO(read=lambda: next(inputs), write=out.append))
    assert next(inputs, None) is None
    return "".join(map(str, out))


def test_pixels_and_graph_answer_past_ignored_inputs(subtests: pytest.Subtests) -> None:
    for kept in [(0, 1), (1, 4), (0, 2, 5), (3, 4, 5), (1, 2, 3, 4)]:
        for unit in [8, 20]:
            with subtests.test(kept=kept, unit=unit):
                rng = random.Random(unit)
                core = format(rng.getrandbits(1 << len(kept)), f"0{1 << len(kept)}b")
                programs = (
                    _pixels(core, 6, kept, unit),
                    _freeze_node(tape_graph(core, 6, kept)),
                )
                for row in range(64):
                    bits = f"{row:06b}"
                    expected = core[int("".join(bits[i] for i in kept), 2)]
                    for frames in programs:
                        assert _answer(frames, bits) == expected, (kept, bits)


def test_a_dense_table_answers_every_row() -> None:
    """The table holds every pair of neighbouring entries."""
    core = format(random.Random(5).getrandbits(256), "0256b")
    entries = [core[at : at + 2] for at in range(0, 256, 2)]
    assert len(set(pairwise(entries))) == 16
    frames = _pixels(core, 8, tuple(range(8)), 8)
    for row in range(256):
        assert _answer(frames, f"{row:08b}") == core[row]
    # Positive control: one entry more in the table's strand, a wrong row.
    table = max(range(len(frames)), key=lambda at: len(frames[at].ops))
    ops = list(frames[table].ops)
    at = next(i for i, (op, _) in enumerate(ops) if op == "+")
    ops[at] = "+", ops[at][1] + 1
    broken = list(frames)
    broken[table] = replace(frames[table], ops=tuple(ops))
    assert any(
        _answer(tuple(broken), f"{row:08b}") != core[row] for row in range(1 << 8)
    )


def test_counted_strides_answer_past_ignored_inputs() -> None:
    """Eight kept inputs of ten: four are counted, and the last names a pair."""
    kept = (0, 1, 2, 4, 5, 6, 7, 8)
    core = format(random.Random(10).getrandbits(256), "0256b")
    plan = tape_plan(core, 10, kept, least_height(8, 20), 20, counted=True)
    mask = from_grey(plan().pixels)
    programs = (
        _freeze_program(compile_program(extract_mask(mask, scale=1, unit=20))),
        _freeze_node(tape_graph(core, 10, kept, counted=True)),
    )
    for row in (0, 3, 64, 127, 511, 512, 900, 960, 1020, 1023):
        bits = f"{row:010b}"
        expected = core[int("".join(bits[i] for i in kept), 2)]
        for frames in programs:
            assert _answer(frames, bits) == expected, bits


def test_a_tally_answers_by_count_past_ignored_inputs(
    subtests: pytest.Subtests,
) -> None:
    """Unit moves reach the one-count; the strand holds an output a count."""
    for kept in [(0, 1), (1, 3, 4), (0, 1, 2, 3, 4, 5, 6, 7, 9)]:
        for unit in [8, 20]:
            with subtests.test(kept=kept, unit=unit):
                n, outputs = 10, "0110100110"[: len(kept) + 1]
                ones = (1,) * len(kept)
                plan = tape_plan(
                    outputs, n, kept, least_height(2, unit), unit, tally=ones
                )
                mask = from_grey(plan().pixels)
                programs = (
                    _freeze_program(
                        compile_program(extract_mask(mask, scale=1, unit=unit))
                    ),
                    _freeze_node(tape_graph(outputs, n, kept, tally=ones)),
                )
                rng = random.Random(unit)
                for row in (0, 1023, *(rng.randrange(1024) for _ in range(40))):
                    bits = f"{row:010b}"
                    expected = outputs[sum(bits[i] == "1" for i in kept)]
                    for frames in programs:
                        assert _answer(frames, bits) == expected, (kept, bits)


def test_a_tally_past_128_sums_holds_an_answer_a_cell(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """7 bits less than 7 others take 255 sums: 18,676,800 pixels as rows."""
    # The walk of the first is 1120 by 302; this pins the tally.
    monkeypatch.setattr(generator, "walk_plans", lambda *_: ())
    less = "".join(str(int(r >> 7 < r & 127)) for r in range(1 << 14))
    # Inputs weighing 1 to 10 past half: least signed weights take 942 sums.
    weighed = "".join(
        str(int(2 * sum(i + 1 for i in range(10) if r >> i & 1) > 55))
        for r in range(1 << 10)
    )
    for table, area in ((less, 805576), (weighed, 298412)):
        artifact = esolangs.generate("Line", table)
        width, height = artifact.source.dimensions
        assert width * height == area
        n = len(table).bit_length() - 1
        for row in random.Random(n).sample(range(1 << n), 30):
            bits = [row >> (n - 1 - i) & 1 for i in range(n)]
            assert artifact.evaluate(bits).answer == table[row], row


@pytest.mark.parametrize("unit", [8, 20])
@pytest.mark.parametrize("seed", range(4))
def test_two_lookups_answer_past_ignored_inputs(seed: int, unit: int) -> None:
    """The second starts from the cell the first marked, whichever sign it takes."""
    rng, n, kept = random.Random(seed), 7, (0, 2, 3, 4, 5)
    first = format(rng.randrange(1, 255), "08b")
    halves = [format(half, "04b") for half in rng.sample(range(1, 15), 2)]
    core = "".join(halves[int(bit)] for bit in first)
    plans = list(split_plans(InputProjection(n, kept, core), unit))
    assert plans
    plan, split = plans[0]
    mask = from_grey(plan().pixels)
    programs = (
        _freeze_program(compile_program(extract_mask(mask, scale=1, unit=unit))),
        _freeze_node(split_graph(split, n, kept)),
    )
    for row in range(1 << n):
        bits = f"{row:07b}"
        expected = core[int("".join(bits[i] for i in kept), 2)]
        for frames in programs:
            assert _answer(frames, bits) == expected, bits


def test_a_table_of_two_halves_ships_two_lookups() -> None:
    """Five inputs xor five others: 6,210 by 300 pixels as one lookup."""
    draw = random.Random(3)
    first, second = ([draw.randrange(2) for _ in range(32)] for _ in range(2))
    table = "".join(str(a ^ b) for a in first for b in second)
    image = esolangs.generate("Line", table).source
    assert image.dimensions == (3864, 122)


@pytest.mark.parametrize(
    ("core", "extra", "unit"),
    [
        # A corner three columns from its neighbour's tip was read as a branch.
        ("1111", 25, 20),
        # Three lines three rows apart carried a probe past the corner.
        (format(random.Random(16).getrandbits(256), "0256b"), 0, 8),
    ],
)
def test_facing_corners_keep_clear(core: str, extra: int, unit: int) -> None:
    n = len(core).bit_length() - 1
    height = least_height(n, unit) + extra
    mask = from_grey(tape_plan(core, n, tuple(range(n)), height, unit)().pixels)
    assert extract_mask(mask, scale=1, unit=unit)


@pytest.mark.parametrize(("balance", "side"), [(False, 2634), (True, 1670)])
def test_random_tables_ship_the_lookup(*, balance: bool, side: int) -> None:
    table = format(random.Random(108).getrandbits(256), "0256b")
    image = esolangs.generate("Line", table, balance=balance).source
    assert max(image.dimensions) == side
