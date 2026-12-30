"""bitdeque generator tests."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run as execute
from esolangs._bindings import TEMPLATE_CHAR, runs
from esolangs.generation.template import layout_tokens
from esolangs.generation.wrap import balance_score
from esolangs.languages.bitdeque.bank import bank
from esolangs.languages.bitdeque.divided import divided
from esolangs.languages.bitdeque.generator import _SETTER, BITDEQUE_PAIR
from esolangs.languages.bitdeque.strip import debruijn, strip
from esolangs.languages.bitdeque.tests import deque_of
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import three_input_corpus_size
from tests.support.witness_tables import witnesses


class TestParameterizedBitdeque:
    """Input-by-substitution boolean generator for the no-input language Bitdeque."""

    def run_bitdeque(self, prog: str) -> str:
        from esolangs.languages.bitdeque.interpreter import run

        io = ScriptedIO()
        run(prog, io)
        return deque_of(io.getvalue())

    def instantiate(self, tpl: str, bits: list[int]) -> str:
        # Deliberately the shipped fill rather than a copy of its rule: an
        # earlier duplicate here kept passing after the load order changed
        # under it, so the suite disagreed with the harness it is meant to
        # mirror.
        """Bind native source with explicitly declared setters."""
        from esolangs.languages.bitdeque.generator import bitdeque_setters

        bindings = esolangs.TemplateBindings(setters=bitdeque_setters(tpl, len(bits)))
        template = esolangs.TemplateArtifact(
            tpl,
            "Bitdeque",
            bindings,
            spans=tuple(runs(tpl, bindings.char, bindings.setters)),
        )
        return esolangs.Language("Bitdeque").instantiate(template, bits).source

    def test_template_is_input_independent(self) -> None:
        """The template has input runs, not hardcoded bits."""
        from esolangs.languages.bitdeque import generator as generators
        from esolangs.languages.bitdeque.generator import BITDEQUE_PAIR

        for n in (2, 5):
            template = generators.bitdeque("0110" * 2 ** (n - 2))
            assert "{X" not in template
            setters = (BITDEQUE_PAIR,) * n
            spans = runs(template, "$", setters)
            assert [end - start for start, end in spans] == [11] * n

    def test_odd_inputs_are_pushed_complemented(self) -> None:
        """The load flips the register per block; the tree's table absorbs it."""
        from esolangs.languages.bitdeque import generator as generators
        from esolangs.languages.bitdeque.interpreter import run

        template = generators.bitdeque("0101")
        load = " ".join(self.instantiate(template, [0, 1]).split()[:4])
        io = ScriptedIO()
        run(load, io)
        assert deque_of(io.getvalue()) == "0 0"  # input 1's one pushed as a zero
        for bits in ([0, 0], [0, 1], [1, 0], [1, 1]):
            assert self.run_bitdeque(self.instantiate(template, bits)) == str(bits[1])

    def test_each_answer_is_pushed_by_one_leaf(self) -> None:
        """Every other leaf is a jump, and the last leaf runs off the end."""
        from esolangs.languages.bitdeque import generator as generators

        assert_analysis_complement("Bitdeque", "decision_layers")
        assert generators.bitdeque("0000").split()[2:] == ["POP", "POP", "POP", "PUSH"]
        assert generators.bitdeque("0001").endswith(" INVERT PUSH INVERT")
        with patch.object(generators, "machine", return_value=None):
            for table in ("0011", "01101001"):
                assert generators.bitdeque(table).split().count("PUSH") == 2


def test_bitdeque_short_load_rejects_changed_prefix() -> None:
    from esolangs.languages.bitdeque.generator import bitdeque, bitdeque_setters

    template = bitdeque("0110", 1)
    pair = bitdeque_setters(template, 2)
    assert pair == (("POP  ", "EJECT"),) * 2
    with pytest.raises(ValueError, match="shorter than"):
        bitdeque_setters(template.replace("GOTO 12", "GOTO 13"), 2)


@pytest.mark.medium
def test_constant_native_and_short_loads_keep_all_slots() -> None:
    from esolangs.languages.bitdeque.generator import bitdeque_setters
    from esolangs.languages.bitdeque.interpreter import _Machine

    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                table = bit * (1 << n)
                template = esolangs.generate("Bitdeque", table, **options)
                short = options == {"width": 1} and n <= 4
                sizes = [len(zero) for zero, _one in template.bindings.setters]
                if options != {"balance": True}:
                    assert sizes == [5 if short else 11] * n
                assert template.source.count(TEMPLATE_CHAR) == sum(sizes)
                assert len(bitdeque_setters(template.source, n)) == n
                if not options:
                    assert len(template.source) == 16 * n + 8 + 7 * int(bit)
                rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
                for row in rows:
                    inputs = list(map(int, format(row, f"0{n}b")))
                    program = esolangs.Language("Bitdeque").instantiate(
                        template, inputs
                    )
                    assert len(program.source) == len(template.source)
                    io = ScriptedIO()
                    machine = _Machine(program.source, io)
                    written = WrittenState(machine.workspace_snapshot())
                    steps = 0
                    while not machine.halted and steps < 500:
                        machine.step()
                        written.sample(machine.workspace_snapshot())
                        steps += 1
                    assert machine.halted
                    assert machine.deq == (int(bit),)
                    assert not io.getvalue()
                    machine.step()
                    written.sample(machine.workspace_snapshot())
                    assert deque_of(io.getvalue()) == bit
                    if not options:
                        assert steps + 1 == 3 * n + 3 + int(bit)
                        cursor = 3 * n + 2 + int(bit)
                        assert written.bits == n + 2 + cursor.bit_length()
    assert three_input_corpus_size("Bitdeque") == 43_367


def test_balanced_rows_hold_equal_commands() -> None:
    """A GOTO target is a row and a column: only the last row may be short.

    The side is the least of any route's, not of the shortest's alone.
    """
    from esolangs.languages.bitdeque.generator import (
        _raced,
        _squarest,
        bitdeque_setters,
    )
    from esolangs.languages.bitdeque.interpreter import _prepare_source

    language = esolangs.Language("Bitdeque")
    split = squarer = 0
    for n in range(1, 7):
        for table in witnesses(n):
            shortest = _squarest(_raced(table, short=False)).source
            grid = language.generate(table, balance=True)
            assert bitdeque_setters(grid.source, n) == grid.bindings.setters
            side, other = (balance_score(x)[0] for x in (grid.source, shortest))
            assert side <= other
            squarer += side < other
            split += sum("\n" in zero for zero, _one in grid.bindings.setters)
            for row in {0, 2**n // 3, 2**n - 1}:
                bits = list(map(int, f"{row:0{n}b}"))
                program = language.instantiate(grid, bits).source
                *rows, last = [len(_prepare_source(x)) for x in program.split("\n")]
                assert len({*rows, max([last, *rows])}) == 1, (table, rows, last)
                assert (
                    deque_of(execute("Bitdeque", program).unwrap().output) == table[row]
                )
    assert split  # a pair met a row end
    assert squarer


def test_width_moves_a_pair_down_whole() -> None:
    """Under a requested width every run fits its line, so a row may be short."""
    source = esolangs.generate("Bitdeque", "0001", width=23).source
    pair = TEMPLATE_CHAR * 11
    assert source.split("\n")[:2] == [pair, pair + "     EJECT"]


@pytest.mark.medium
@pytest.mark.parametrize(
    ("n", "kept", "word"),
    [
        (6, [0, 1, 2, 3, 4, 5], 2),
        (6, [0, 1, 2, 3, 4, 5], 3),
        # Ignored among the rows, the count and the tree, first and last.
        (8, [1, 3, 5, 6], 1),
        (8, [0, 2, 3, 4, 6, 7], 2),
        (8, [1, 2, 3, 4, 5, 6, 7], 3),
    ],
)
def test_a_jump_lands_on_the_number_of_its_word(
    n: int, kept: list[int], word: int
) -> None:
    """The bank alone, at sizes where the tree is shorter and at an ignored input."""
    answers = random.Random(n).getrandbits(1 << len(kept))
    table = "".join(
        str(
            answers >> sum((row >> n - 1 - i & 1) << at for at, i in enumerate(kept))
            & 1
        )
        for row in range(1 << n)
    )
    tokens = bank(table, kept, word, _SETTER)
    assert tokens is not None
    parts = layout_tokens(tokens).source.split("$" * 11)
    assert len(parts) == n + 1
    for row, expected in enumerate(table):
        bits = [BITDEQUE_PAIR[int(bit)] for bit in f"{row:0{n}b}"]
        source = parts[0] + "".join(map(str.__add__, bits, parts[1:]))
        assert deque_of(execute("Bitdeque", source).unwrap().output) == expected
    # The register is unknown where no tree pops it.
    assert bank("01" * 8, [0, 1, 2, 3], 2, _SETTER) is None


@pytest.mark.medium
def test_ten_rows_a_word_divide_the_count() -> None:
    """Every count of the divided inputs, an ignored one among them and in the tree."""
    n, kept = 12, [0, 1, 3, 4, 5, 6, 7, 8, 10, 11]
    answers = random.Random(n).getrandbits(1 << len(kept))
    table = "".join(
        str(
            answers >> sum((row >> n - 1 - i & 1) << at for at, i in enumerate(kept))
            & 1
        )
        for row in range(1 << n)
    )
    tokens = divided(table, kept, _SETTER)
    assert tokens is not None
    parts = layout_tokens(tokens).source.split("$" * 11)
    # The divided inputs take each of their 128 values once, the others drawn apart.
    others = random.Random(n + 1)
    for count in range(128):
        row = others.getrandbits(n)
        for at, i in enumerate(kept[:7]):
            row = row & ~(1 << n - 1 - i) | (count >> 6 - at & 1) << n - 1 - i
        bits = [BITDEQUE_PAIR[int(bit)] for bit in f"{row:0{n}b}"]
        source = parts[0] + "".join(map(str.__add__, bits, parts[1:]))
        assert deque_of(execute("Bitdeque", source).unwrap().output) == table[row]
    assert divided("01" * 256, list(range(9)), _SETTER) is None


@pytest.mark.medium
@pytest.mark.parametrize(
    ("n", "kept"),
    [
        (5, [0, 1, 2, 3, 4]),
        (6, [0, 1, 2, 3, 4, 5]),
        # Ignored among the rows, the count and the tree, first and last.
        (8, [1, 3, 4, 5, 6]),
        (8, [0, 2, 3, 4, 6, 7]),
        (8, [1, 2, 3, 4, 5, 6, 7]),
    ],
)
def test_a_jump_lands_on_the_window_of_its_word(n: int, kept: list[int]) -> None:
    """The strip alone, at sizes where it loses and at an ignored input."""
    answers = random.Random(n + len(kept)).getrandbits(1 << len(kept))
    table = "".join(
        str(
            answers >> sum((row >> n - 1 - i & 1) << at for at, i in enumerate(kept))
            & 1
        )
        for row in range(1 << n)
    )
    tokens = strip(table, kept, _SETTER)
    assert tokens is not None
    parts = layout_tokens(tokens).source.split("$" * 11)
    assert len(parts) == n + 1
    for row, expected in enumerate(table):
        bits = [BITDEQUE_PAIR[int(bit)] for bit in f"{row:0{n}b}"]
        source = parts[0] + "".join(map(str.__add__, bits, parts[1:]))
        assert deque_of(execute("Bitdeque", source).unwrap().output) == expected
    assert strip("01" * 8, [0, 1, 2, 3], _SETTER) is None


def test_the_strip_holds_every_word_once() -> None:
    """Each word of 2 or 4 rows is one window of the strip, of 5 or 19 places."""
    for rows, size in ((2, 5), (4, 19)):
        sequence = debruijn(rows)
        assert len(sequence) == size
        windows = [sequence[at : at + rows] for at in range(size - rows + 1)]
        assert sorted(windows) == [f"{word:0{rows}b}" for word in range(1 << rows)]


def _routes_of_every_kind() -> list[tuple[str, str, tuple[str, str]]]:
    """Return a template of each route and the plain tree, with its setter pair."""
    from esolangs.generation.machine import machine
    from esolangs.languages.bitdeque import generator as generators
    from esolangs.languages.bitdeque.tests.plain import plain
    from esolangs.languages.bitdeque.walk import walk

    draw = random.Random(28)
    six, ten = ("".join(draw.choice("01") for _ in range(1 << n)) for n in (6, 10))
    found = machine("01101001" * 4, 8)
    assert found is not None
    built = [
        ("tree", generators._tree(six)),
        ("both ends", generators._tree(six, reading=generators._ends(6))),
        ("walk", walk(found, 5, _SETTER)),
        ("ten-row words", divided(ten, list(range(10)), _SETTER)),
        *(
            (f"bank {word}", bank(six, list(range(6)), word, _SETTER))
            for word in (2, 3)
        ),
        ("strip", strip(six, list(range(6)), _SETTER)),
    ]
    pairs = [
        (name, layout_tokens(tokens).source, BITDEQUE_PAIR)
        for name, tokens in built
        if tokens
    ]
    assert len(pairs) == len(built)
    short = layout_tokens(generators._tree("0110", short=True)).source
    return [
        *pairs,
        ("short load", short, generators._BITDEQUE_SHORT_PAIR),
        ("plain", plain(six), BITDEQUE_PAIR),
    ]


def test_no_goto_names_a_place_past_the_end() -> None:
    """Every route halts by running off its last command, the halt the page states.

    The page says only "go to the Nth operation", so no program may lean on what a
    jump past the last one does: no ``GOTO`` names one, and none past it is taken.
    """
    from esolangs.languages.bitdeque.interpreter import _Machine

    for name, template, pair in _routes_of_every_kind():
        parts = template.split(TEMPLATE_CHAR * len(pair[0]))
        n = len(parts) - 1
        for row in (0, (1 << n) - 1, 0b1011 % (1 << n)):
            bits = [pair[row >> n - 1 - i & 1] for i in range(n)]
            source = parts[0] + "".join(map(str.__add__, bits, parts[1:]))
            machine = _Machine(source, ScriptedIO())
            size = machine.size
            targets = [int(word[4:]) for word in machine.tokens if word[0] == "G"]
            assert max(targets) <= size, name
            while not machine.halted:
                word = machine.tokens[machine.ind]
                assert not (word[0] == "G" and machine.reg and int(word[4:]) > size)
                machine.step()
            assert machine.ind == size, name
