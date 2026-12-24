"""The plain generators answer every row."""

import importlib
import itertools
import random

import pytest

from esolangs.registry import LANGUAGES
from scripts import plain_audit

PLAIN = [
    name
    for name, declaration in LANGUAGES.items()
    if (
        plain_audit.ROOT
        / "src/esolangs/languages"
        / declaration.runtime.interpreter
        / "tests/plain.py"
    ).exists()
]


@pytest.mark.parametrize("name", PLAIN)
def test_plain_generators_answer_every_row(name) -> None:
    chosen = importlib.import_module(
        f"esolangs.languages.{LANGUAGES[name].runtime.interpreter}.tests.plain"
    )
    rng = random.Random(name)
    tables = ["".join(bits) for bits in itertools.product("01", repeat=4)]
    tables += ["01", "10", *(f"{rng.getrandbits(1 << n):0{1 << n}b}" for n in (3, 4))]
    for table in tables:
        n = len(table).bit_length() - 1
        for row, right in enumerate(table):
            bits = [int(bit) for bit in f"{row:0{n}b}"]
            got = plain_audit.answer(name, chosen.plain, table, bits)
            assert got == right, (table, row)
