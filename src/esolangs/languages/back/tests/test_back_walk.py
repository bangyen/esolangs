"""Back's grid walk: every row, ignored inputs, and the machine's size bound."""

import random

import esolangs
from esolangs.generation.grid import grid_area
from esolangs.languages.back.generator import _BACK_INPUT, _render
from esolangs.languages.back.interpreter import _Machine
from esolangs.languages.back.walk import _paired_ends, grid_walks
from esolangs.runtime.io import ScriptedIO

_ANY = 10_000


def _answer(source: str, row: int, n: int) -> str:
    for at in range(n):
        source = source.replace("$", "-+"[row >> (n - 1 - at) & 1], 1)
    machine = _Machine(source.split("\n"), ScriptedIO(""))
    for _ in range(10_000):
        if machine.halted:
            return str(machine.tape[-1])
        machine.step()
    raise AssertionError(source)


def test_every_grid_walk_is_right_on_every_row() -> None:
    rng = random.Random(1224)
    tables = ["01", "10", "0110", "0001"]
    # Ignored inputs at either end and inside, and two numbers' bits in step.
    tables += ["00110011", "00001111", "0101101001011010", "0000010100110111"]
    tables += [
        "".join(rng.choice("01") for _ in range(1 << n))
        for n in (3, 4, 5)
        for _ in "12"
    ]
    for table in tables:
        n = len(table).bit_length() - 1
        walks = [
            _render(walk).source for walk in grid_walks(table, n, _BACK_INPUT, _ANY)
        ]
        assert walks
        for walk in dict.fromkeys(walks):
            for row in range(1 << n):
                assert _answer(walk, row, n) == table[row], (walk, row)


def test_few_states_ship_a_grid_walk() -> None:
    for rule, area in (
        (lambda row: row & row >> 1 > 0, 144),
        (lambda row: (row >> 6) & row & 63 > 0, 207),
    ):
        table = "".join(str(int(rule(row))) for row in range(1 << 12))
        artifact = esolangs.generate("Back", table)
        assert grid_area(artifact.source) == area
        for row in (0, 65, 2080, 4095):
            bits = [row >> (11 - at) & 1 for at in range(12)]
            assert artifact.evaluate(bits).answer == table[row]


def test_a_walk_of_more_states_than_fit_the_area_is_not_drawn() -> None:
    assert [*grid_walks("0110", 2, _BACK_INPUT, _ANY)]
    assert not [*grid_walks("0110", 2, _BACK_INPUT, 3)]


def test_the_first_input_is_paired_with_the_last() -> None:
    """Rules on mirrored inputs, one ignored in the middle or at an end."""
    assert [*_paired_ends([1, 3, 4, 7])] == [[1, 7, 3, 4], [4, 3, 7, 1]]
    assert [*_paired_ends([0, 1, 2])] == [[0, 2, 1], [1, 2, 0]]
    palindrome = "".join(str(int((s := f"{r:012b}") == s[::-1])) for r in range(4096))
    source = str(esolangs.generate("Back", palindrome).source)
    assert grid_area(source) == 220
    for row in (0, 0b101101101101, 0b100000000001, 1, 0b110000000001, 4094):
        assert _answer(source, row, 12) == palindrome[row]
    for kept, n in (((0, 1, 2, 3), 4), ((0, 1, 3, 4), 5), ((1, 2, 3, 4), 6)):
        table = ""
        for row in range(1 << n):
            bits = [row >> (n - 1 - i) & 1 for i in kept]
            table += str(int(bits[0] & bits[3] | bits[1] & bits[2]))
        walks = [
            _render(walk).source for walk in grid_walks(table, n, _BACK_INPUT, _ANY)
        ]
        for walk in dict.fromkeys(walks):
            for row in range(1 << n):
                assert _answer(walk, row, n) == table[row]
