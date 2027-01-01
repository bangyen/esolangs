"""No program is longer for leaving ignored inputs out of its table.

``projection.readings`` has a generator build both ways.  One that projects some
other way is found here by its programs: each is built again with every input
counted as essential, and may not come out shorter.
"""

import random
import sys
from collections.abc import Iterator

import pytest

import esolangs
from esolangs.generation import projection
from esolangs.registry import LANGUAGES
from scripts.source_units import source_units
from tests.support.generator_support import assert_cap_allowed

GENERATORS = sorted(name for name, lang in LANGUAGES.items() if lang.backend)


def _tables() -> Iterator[tuple[int, str]]:
    """Yield tables of 6 and 8 inputs that ignore the first, a middle or the last."""
    for n in (6, 8):
        kept = n - 1
        low = kept // 2
        inner = [f"{random.Random(200).getrandbits(1 << kept):0{1 << kept}b}"]
        rules = (
            [row.bit_count() % 2 == 1 for row in range(1 << kept)],
            [2 * row.bit_count() > kept for row in range(1 << kept)],
            [row >> low < row & (1 << low) - 1 for row in range(1 << kept)],
            [row % 13 == 5 for row in range(1 << kept)],
            [row + 1 == 1 << kept for row in range(1 << kept)],
        )
        inner += ("".join(str(int(one)) for one in rule) for rule in rules)
        for rows in inner:
            for run in (1, 1 << n // 2, 1 << kept):
                parts = (rows[at : at + run] * 2 for at in range(0, len(rows), run))
                yield n, "".join(parts)


def _size(name: str, table: str) -> tuple[int, int] | None:
    """Return the characters, and the cells of the box with a line break one a row."""
    try:
        source = esolangs.generate(name, table).source
    except esolangs.GeneratorCapError:
        assert_cap_allowed(name, len(table).bit_length() - 1)
        return None
    size = source_units(source)
    if not isinstance(source, str):
        return size, size
    lines = source.split("\n")
    return size, (max(map(len, lines)) + 1) * len(lines) - 1


def _everywhere(patch: pytest.MonkeyPatch, real: object, other: object) -> None:
    """Put ``other`` for ``real`` in every module that has it."""
    for name, module in list(sys.modules.items()):
        if name.startswith("esolangs"):
            for label, value in list(vars(module).items()):
                if value is real:
                    patch.setattr(module, label, other)


def _every_input(_: str, n: int) -> list[int]:
    return list(range(n))


def _longer(name: str) -> list[str]:
    """Return the tables whose program the whole table's is shorter than."""
    found = []
    for n, table in _tables():
        shipped = _size(name, table)
        with pytest.MonkeyPatch.context() as patch:
            _everywhere(patch, projection.essential_inputs, _every_input)
            whole = _size(name, table)
        # Generators rank by one measure or the other, so both must agree.
        if shipped and whole and shipped[0] > whole[0] and shipped[1] > whole[1]:
            found.append(f"n={n} {table}: {shipped} > {whole}")
    return found


# Slow: two builds of every table a language, 20.3 s for one on CI (weekly
# 53021055816), over the medium band; the sharded slow job runs it every push.
@pytest.mark.slow
@pytest.mark.parametrize("name", GENERATORS)
def test_leaving_ignored_inputs_out_lengthens_no_program(name: str) -> None:
    assert _longer(name) == []


def test_a_generator_that_only_projects_is_found(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real = projection.readings
    _everywhere(monkeypatch, real, lambda rows, n: real(rows, n)[:1])
    assert any(map(_longer, GENERATORS))
